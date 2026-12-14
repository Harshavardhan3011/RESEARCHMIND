"""Google Gemini's officially supported OpenAI-compatible Chat Completions API."""

import os

from ..provider import ChatProvider
from .base import AnalysisProvider


class GeminiProvider(ChatProvider, AnalysisProvider):
    def __init__(self, timeout=45):
        super().__init__(
            provider="gemini",
            api_key=os.environ.get("GEMINI_API_KEY", ""),
            model=os.environ.get("GEMINI_MODEL", "gemini-4-hydrogen"),
            base_url=os.environ.get(
                "GEMINI_BASE_URL",
                "https://generativelanguage.googleapis.com/v1beta/openai/",
            ),
            timeout=timeout,
        )
        self.name = "gemini"
        self.external = True
