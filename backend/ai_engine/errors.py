class AnalysisError(Exception):
    """Base exception for analysis that cannot be completed."""


class InvalidPaperInput(AnalysisError, ValueError):
    """The caller supplied an invalid analysis request."""


class ModelUnavailable(AnalysisError):
    """The embedding model or generation provider could not be used."""


class ProviderResponseError(AnalysisError):
    """The generation provider did not return the expected JSON structure."""
