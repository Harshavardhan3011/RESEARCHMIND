"""Adapter for a server-configured Chat Completions endpoint."""

import json
import os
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
    def __init__(self):
        self.api_key = os.environ.get("RESEARCHMIND_LLM_API_KEY", "").strip()
        self.model = os.environ.get("RESEARCHMIND_LLM_MODEL", "").strip()
        url = os.environ.get(
            "RESEARCHMIND_LLM_BASE_URL", "https://api.openai.com/v1",
        ).strip().rstrip("/")
        if not self.api_key or not self.model:
            raise ModelUnavailable(
                "Set RESEARCHMIND_LLM_API_KEY and RESEARCHMIND_LLM_MODEL on the server."
            )
        try:
            parsed = urlsplit(url)
        except ValueError as exc:
            raise ModelUnavailable("RESEARCHMIND_LLM_BASE_URL must be an HTTPS API base URL.") from exc
        if (
            parsed.scheme != "https" or not parsed.hostname or parsed.username
            or parsed.query or parsed.fragment
        ):
            raise ModelUnavailable("RESEARCHMIND_LLM_BASE_URL must be an HTTPS API base URL.")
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
            with self._opener.open(request, timeout=45) as response:
                payload = json.load(response)
        except HTTPError as exc:
            with exc:
                message = _rate_limit_message(exc) if exc.code == 429 else f"The LLM provider returned HTTP {exc.code}."
            raise ModelUnavailable(message) from None
        except (URLError, OSError) as exc:
            raise ModelUnavailable("The LLM provider could not be reached or timed out.") from exc
        except ValueError as exc:
            raise ProviderResponseError("The LLM provider returned malformed JSON.") from exc

        try:
            choice = payload["choices"][0]
            if choice.get("finish_reason") != "stop" or choice["message"].get("refusal"):
                raise ProviderResponseError("The LLM provider did not complete generation.")
            result = json.loads(choice["message"]["content"])
        except (AttributeError, KeyError, IndexError, TypeError, ValueError) as exc:
            raise ProviderResponseError("The LLM provider returned malformed structured JSON.") from exc
        if not isinstance(result, dict):
            raise ProviderResponseError("The LLM provider must return a JSON object.")
        return result
