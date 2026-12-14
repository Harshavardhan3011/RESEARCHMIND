"""Adapter for a server-configured Chat Completions endpoint."""

import json
import os
from io import BytesIO
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .errors import ModelUnavailable, ProviderResponseError

_QUOTA_MESSAGES = {
    "credit_balance_exhausted": "The AI provider has no API credits left. Check its API billing balance.",
    "organization_usage_limit_exceeded": "The AI provider organization reached its API usage limit.",
    "organization_spend_limit_exceeded": "The AI provider organization reached its API spending limit.",
    "project_spend_limit_exceeded": "The AI provider project reached its API spending limit.",
    "api_key_spend_limit_exceeded": "The configured API key reached its spending limit.",
    "insufficient_quota": "The AI provider reported insufficient API quota. Check the API credit balance and spending limits.",
}


def _rate_limit_message(response):
    try:
        payload = json.loads(response.read(8192))
        error = payload.get("error") if isinstance(payload, dict) else None
    except (OSError, ValueError):
        error = None
    if isinstance(error, dict):
        code = error.get("code")
        kind = error.get("type")
        if isinstance(code, str) and code in _QUOTA_MESSAGES:
            return _QUOTA_MESSAGES[code]
        if kind == "insufficient_quota":
            return _QUOTA_MESSAGES["insufficient_quota"]
        if code == "rate_limit_exceeded" or kind == "rate_limit_exceeded":
            return "The AI provider is temporarily rate-limited. Wait briefly and retry once."
    return "The AI provider rejected the request with HTTP 429. Check the provider's API balance and limits before retrying."


class _RejectRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class ChatProvider:
    def __init__(self, *, provider="openai", api_key=None, model=None, base_url=None, timeout=45):
        self.provider = provider
        self.api_key = (api_key if api_key is not None else os.environ.get(
            "RESEARCHMIND_LLM_API_KEY", ""
        )).strip()
        self.model = (model if model is not None else os.environ.get(
            "RESEARCHMIND_LLM_MODEL", ""
        )).strip()
        url = (base_url if base_url is not None else os.environ.get(
            "RESEARCHMIND_LLM_BASE_URL", "https://api.openai.com/v1",
        )).strip().rstrip("/")
        self.timeout = timeout
        if not self.api_key or not self.model:
            raise ModelUnavailable("Provider credentials or model are not configured.", category="missing_credentials", retryable=False)
        try:
            parsed = urlsplit(url)
        except ValueError as exc:
            raise ModelUnavailable("Provider base URL must be an HTTPS API base URL.", category="configuration", retryable=False) from exc
        if (
            parsed.scheme != "https" or not parsed.hostname or parsed.username
            or parsed.query or parsed.fragment
        ):
            raise ModelUnavailable("Provider base URL must be an HTTPS API base URL.", category="configuration", retryable=False)
        self.endpoint = f"{url}/chat/completions"
        self._opener = build_opener(_RejectRedirects())

    def generate(self, instructions, data):
        body = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": instructions},
                {"role": "user", "content": json.dumps(data, ensure_ascii=False)},
            ],
            "response_format": {"type": "json_object"},
        }
        request = Request(
            self.endpoint,
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
        )
        try:
            with self._opener.open(request, timeout=self.timeout) as response:
                payload = json.load(response)
        except HTTPError as exc:
            with exc:
                body = exc.read(8192)
            if exc.code == 429:
                try:
                    error = json.loads(body).get("error", {})
                except (AttributeError, TypeError, ValueError):
                    error = {}
                code = error.get("code") if isinstance(error, dict) else None
                quota = code in _QUOTA_MESSAGES or (
                    isinstance(error, dict) and error.get("type") == "insufficient_quota"
                )
                raise ModelUnavailable(
                    _rate_limit_message(BytesIO(body)),
                    category="quota" if quota else "rate_limit",
                    retryable=not quota,
                ) from None
            categories = {
                408: ("timeout", True, "Provider request timed out."),
                401: ("authentication", False, "Provider authentication failed."),
                403: ("permission", False, "Provider access was denied."),
                404: ("model_unavailable", False, "Provider model or endpoint is unavailable."),
            }
            if exc.code in categories:
                category, retryable, message = categories[exc.code]
                raise ModelUnavailable(message, category=category, retryable=retryable) from None
            if 500 <= exc.code < 600:
                raise ModelUnavailable(
                    f"Provider returned HTTP {exc.code}.",
                    category="server_error",
                    retryable=True,
                ) from None
            raise ModelUnavailable(
                f"Provider rejected the request with HTTP {exc.code}.",
                category="provider_error",
                retryable=False,
            ) from None
        except (URLError, OSError) as exc:
            raise ModelUnavailable(
                "Provider could not be reached or timed out.",
                category="network",
                retryable=True,
            ) from exc
        except ValueError as exc:
            raise ProviderResponseError("The LLM provider returned malformed JSON.") from exc

        try:
            choice = payload["choices"][0]
            content = choice["message"].get("content")
            if choice.get("finish_reason") != "stop" or choice["message"].get("refusal"):
                raise ProviderResponseError("The LLM provider did not complete generation.")
            if not isinstance(content, str) or not content.strip():
                raise ProviderResponseError("The provider returned an empty response.")
            result = json.loads(content)
        except ProviderResponseError:
            raise
        except (AttributeError, KeyError, IndexError, TypeError, ValueError) as exc:
            raw_content = None
            if "content" in locals() and isinstance(content, str):
                raw_content = content[:8000]
            raise ProviderResponseError(
                "The provider returned malformed structured JSON.",
                response_text=raw_content,
            ) from exc
        if not isinstance(result, dict):
            raise ProviderResponseError(
                "The provider must return a JSON object.",
                response_text=content[:8000],
            )
        return result
