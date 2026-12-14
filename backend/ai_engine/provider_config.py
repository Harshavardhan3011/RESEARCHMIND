"""Environment-backed configuration for analysis provider routing."""

from __future__ import annotations

from dataclasses import dataclass
import os


_PROVIDERS = ("openai", "gemini", "local", "deterministic")


def _boolean(name, default):
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _bounded_int(name, default, minimum, maximum):
    try:
        value = int(os.environ.get(name, default))
    except (TypeError, ValueError):
        value = default
    return min(maximum, max(minimum, value))


def _bounded_float(name, default, minimum, maximum):
    try:
        value = float(os.environ.get(name, default))
    except (TypeError, ValueError):
        value = default
    return min(maximum, max(minimum, value))


@dataclass(frozen=True)
class ProviderConfig:
    analysis_mode: str
    allow_external_llm: bool
    provider_order: tuple[str, ...]
    enable_local_models: bool
    enable_deterministic: bool
    allow_model_download: bool
    retries: int
    backoff_seconds: float
    cooldown_seconds: int
    analysis_timeout_seconds: int

    @classmethod
    def from_env(cls):
        mode = os.environ.get("RESEARCHMIND_ANALYSIS_MODE", "auto").strip().lower()
        if mode not in {"auto", "offline"}:
            mode = "auto"
        requested = os.environ.get(
            "RESEARCHMIND_PROVIDER_ORDER", "openai,gemini,local,deterministic"
        )
        order = tuple(dict.fromkeys(
            name.strip().lower() for name in requested.split(",")
            if name.strip().lower() in _PROVIDERS
        ))
        if not order:
            order = _PROVIDERS
        return cls(
            analysis_mode=mode,
            allow_external_llm=_boolean("RESEARCHMIND_ALLOW_EXTERNAL_LLM", True),
            provider_order=order,
            enable_local_models=_boolean("RESEARCHMIND_ENABLE_LOCAL_MODELS", True),
            enable_deterministic=_boolean("RESEARCHMIND_ENABLE_DETERMINISTIC", True),
            allow_model_download=_boolean("RESEARCHMIND_ALLOW_MODEL_DOWNLOAD", False),
            retries=_bounded_int("RESEARCHMIND_PROVIDER_RETRIES", 1, 0, 3),
            backoff_seconds=_bounded_float("RESEARCHMIND_PROVIDER_BACKOFF_SECONDS", 0.25, 0, 5),
            cooldown_seconds=_bounded_int("RESEARCHMIND_PROVIDER_COOLDOWN_SECONDS", 60, 1, 600),
            analysis_timeout_seconds=_bounded_int("RESEARCHMIND_ANALYSIS_TIMEOUT_SECONDS", 300, 10, 1800),
        )
