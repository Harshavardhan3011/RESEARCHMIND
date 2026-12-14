class AnalysisError(Exception):
    """Base exception for analysis that cannot be completed."""


class InvalidPaperInput(AnalysisError, ValueError):
    """The caller supplied an invalid analysis request."""


class ModelUnavailable(AnalysisError):
    """The embedding model or generation provider could not be used."""

    def __init__(self, message, *, category="unavailable", retryable=True):
        super().__init__(message)
        self.category = category
        self.retryable = retryable


class ProviderResponseError(AnalysisError):
    """The generation provider did not return the expected JSON structure."""

    def __init__(self, message, *, response_text=None):
        super().__init__(message)
        self.response_text = response_text
