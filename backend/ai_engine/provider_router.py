"""Ordered per-stage provider failover with bounded retries and safe telemetry."""

import json
import logging
import threading
import time

from .errors import ModelUnavailable, ProviderResponseError
from .provider_config import ProviderConfig
from .providers.deterministic_provider import DeterministicProvider
from .providers.gemini_provider import GeminiProvider
from .providers.local_provider import LocalProvider
from .providers.openai_provider import OpenAIProvider


_LOGGER = logging.getLogger("researchmind.providers")
_COOLDOWNS = {}
_COOLDOWN_LOCK = threading.Lock()


class ProviderRouter:
    def __init__(self, *, offline_only=False, config=None, provider_instances=None):
        self.config = config or ProviderConfig.from_env()
        self.offline_only = offline_only or self.config.analysis_mode == "offline"
        self.started_at = time.monotonic()
        self.deadline = self.started_at + self.config.analysis_timeout_seconds
        self.used = []
        self.failed = set()
        self._instances = dict(provider_instances or {})
        self.order = list(self.config.provider_order)
        if self.config.enable_deterministic and "deterministic" not in self.order:
            self.order.append("deterministic")
        if self.offline_only:
            self.order = [name for name in self.order if name in {"local", "deterministic"}]
        _LOGGER.info("[ResearchMind] Analysis started")

    def disable(self, name):
        self.failed.add(name)

    def _provider(self, name):
        if name in self._instances:
            return self._instances[name]
        if name in self.failed:
            raise ModelUnavailable("Provider already failed in this analysis.", retryable=False)
        if name in {"openai", "gemini"}:
            if self.offline_only or not self.config.allow_external_llm:
                raise ModelUnavailable("External LLM providers are disabled.", category="disabled", retryable=False)
            provider = OpenAIProvider if name == "openai" else GeminiProvider
            result = provider(timeout=self._request_timeout())
        elif name == "local":
            if not self.config.enable_local_models:
                raise ModelUnavailable("Local models are disabled.", category="disabled", retryable=False)
            result = LocalProvider()
        elif name == "deterministic":
            if not self.config.enable_deterministic:
                raise ModelUnavailable("Deterministic analysis is disabled.", category="disabled", retryable=False)
            result = DeterministicProvider()
        else:
            raise ModelUnavailable("Unknown analysis provider.", category="configuration", retryable=False)
        self._instances[name] = result
        return result

    def _request_timeout(self):
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            return 1
        return max(1, min(45, int(remaining)))

    def _cooldown_remaining(self, name):
        now = time.monotonic()
        with _COOLDOWN_LOCK:
            entry = _COOLDOWNS.get(name)
            if entry is None:
                return 0
            until, category = entry
            if until <= now:
                _COOLDOWNS.pop(name, None)
                return 0
            return until - now, category

    def _mark_failed(self, name, error):
        self.failed.add(name)
        if error.category not in {"missing_credentials", "disabled", "local_model_missing"}:
            with _COOLDOWN_LOCK:
                _COOLDOWNS[name] = (
                    time.monotonic() + self.config.cooldown_seconds,
                    error.category,
                )
        _LOGGER.warning("[%s] Request failed: %s", name, error.category)
        _LOGGER.info("[ProviderRouter] Switching from %s after %s", name, error.category)

    def _invoke(self, provider, stage, instructions, data, validator):
        correction_used = False
        retries = 0
        current_instructions, current_data = instructions, data
        while True:
            try:
                remaining = self.deadline - time.monotonic()
                if provider.name in {"openai", "gemini"} and remaining <= 0:
                    raise ModelUnavailable(
                        "Analysis provider time budget exhausted.",
                        category="timeout",
                        retryable=False,
                    )
                if hasattr(provider, "timeout"):
                    provider.timeout = self._request_timeout()
                _LOGGER.info("[%s] %s started", provider.name, stage)
                started = time.monotonic()
                raw = provider.generate(current_instructions, current_data)
                validated = validator(raw)
                elapsed = time.monotonic() - started
                _LOGGER.info("[%s] %s completed in %.2fs; response validated", provider.name, stage, elapsed)
                if provider.name not in self.used:
                    self.used.append(provider.name)
                return validated
            except ProviderResponseError as exc:
                if provider.name in {"openai", "gemini"} and not correction_used:
                    correction_used = True
                    prior = exc.response_text
                    if prior is None:
                        try:
                            prior = json.dumps(raw, ensure_ascii=False)[:8000]
                        except (TypeError, ValueError, UnboundLocalError):
                            prior = ""
                    current_instructions = (
                        instructions + "\n\nYour previous response failed validation. Correct it and return "
                        "only one valid JSON object matching the requested structure. Do not invent evidence."
                    )
                    current_data = {
                        "request": data,
                        "invalid_response": prior,
                        "validation_error": str(exc),
                    }
                    _LOGGER.warning("[%s] Structured response failed validation; requesting one correction", provider.name)
                    continue
                raise
            except ModelUnavailable as exc:
                if exc.retryable and retries < self.config.retries:
                    delay = self.config.backoff_seconds * (2 ** retries)
                    retries += 1
                    if time.monotonic() + delay < self.deadline:
                        time.sleep(delay)
                        continue
                raise

    def generate(self, stage, instructions, data, validator):
        """Return the first response validated for this stage."""
        for name in self.order:
            if name in self.failed:
                continue
            cooldown = self._cooldown_remaining(name)
            if cooldown:
                _LOGGER.info("[ProviderRouter] Skipping %s during %s cooldown", name, cooldown[1])
                continue
            try:
                provider = self._provider(name)
            except ModelUnavailable as exc:
                if exc.category not in {"missing_credentials", "disabled", "local_model_missing"}:
                    self._mark_failed(name, exc)
                else:
                    _LOGGER.info("[%s] Unavailable: %s", name, exc.category)
                continue
            try:
                result = self._invoke(provider, stage, instructions, data, validator)
                _LOGGER.info("[ProviderRouter] Selected %s for %s", name, stage)
                return result
            except (ModelUnavailable, ProviderResponseError) as exc:
                self._mark_failed(name, exc if isinstance(exc, ModelUnavailable) else ModelUnavailable(
                    str(exc), category="invalid_response", retryable=False
                ))
        raise ModelUnavailable(
            "All configured analysis providers were unavailable or returned invalid results.",
            category="all_providers_failed",
            retryable=False,
        )


def create_provider_router(*, offline_only=False):
    return ProviderRouter(offline_only=offline_only)
