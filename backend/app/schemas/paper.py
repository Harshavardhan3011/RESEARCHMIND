"""Paper request/response schemas.

These mirror the shared contract in contracts/schemas.json. ``PaperMetadata`` is
the public shape (no page text); ``PaperRecord`` is the internal shape that
carries extracted pages for the AI engine.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class PageRecord(BaseModel):
    """A single extracted PDF page (internal only)."""

    model_config = ConfigDict(extra="forbid")

    page_number: int = Field(ge=1)
    text: str


class PaperMetadata(BaseModel):
    """Public paper metadata. Never includes extracted page text."""

    model_config = ConfigDict(extra="forbid")

    paper_id: str = Field(min_length=1)
    title: str
    authors: list[str]
    year: int | None
    abstract: str | None
    source_url: str | None
    content_status: Literal["full_text", "metadata_only"]


class PaperRecord(PaperMetadata):
    """Internal paper record including normalized page text."""

    pages: list[PageRecord]