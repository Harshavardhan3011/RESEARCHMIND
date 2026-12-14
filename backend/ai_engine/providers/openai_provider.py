"""OpenAI Chat Completions provider."""

import os

from ..provider import ChatProvider
from .base import AnalysisProvider


class OpenAIProvider(ChatProvider, AnalysisProvider):
    def __init__(self, timeout=45):
        super().__init__(
            provider="openai",
            api_key=os.environ.get("RESEARCHMIND_LLM_API_KEY", ""),
            model=os.environ.get("RESEARCHMIND_LLM_MODEL", ""),
            base_url=os.environ.get("RESEARCHMIND_LLM_BASE_URL", "https://api.openai.com/v1"),
            timeout=timeout,
        )
        self.name = "openai"
        self.external = True
