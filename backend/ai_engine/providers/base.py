"""Common synchronous structured-generation provider interface."""

from abc import ABC, abstractmethod


class AnalysisProvider(ABC):
    name = "provider"
    external = False

    @abstractmethod
    def generate(self, instructions, data):
        """Return one structured JSON object or raise an analysis error."""
