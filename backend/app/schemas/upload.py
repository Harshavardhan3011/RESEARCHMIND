"""Upload response schemas."""

from pydantic import BaseModel, ConfigDict, Field

from .paper import PaperMetadata


class UploadError(BaseModel):
    """A per-file upload error with a human-readable reason."""

    model_config = ConfigDict(extra="forbid")

    filename: str
    detail: str = Field(min_length=1)


class UploadResponse(BaseModel):
    """Response for POST /api/papers/upload."""

    model_config = ConfigDict(extra="forbid")

    papers: list[PaperMetadata]
    errors: list[UploadError]