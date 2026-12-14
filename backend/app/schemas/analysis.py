"""Analysis request/response schemas mirroring contracts/schemas.json."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AnalysisRequest(BaseModel):
    """Request body for POST /api/analysis/run."""

    model_config = ConfigDict(extra="forbid")

    paper_ids: list[str] = Field(min_length=1)
    topic: str
    mode: Literal["auto", "offline"] = "auto"

    @field_validator("paper_ids")
    @classmethod
    def _validate_paper_ids(cls, value: list[str]) -> list[str]:
        if any(not paper_id.strip() for paper_id in value):
            raise ValueError("Paper IDs must be nonblank strings.")
        if len(set(value)) != len(value):
            raise ValueError("Paper IDs must be unique.")
        return value

    @field_validator("topic")
    @classmethod
    def _validate_topic(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Topic must be a nonblank string.")
        return value


class Evidence(BaseModel):
    """A verbatim source citation with a one-based page number."""

    model_config = ConfigDict(extra="forbid")

    paper_id: str
    page: int = Field(ge=1)
    quote: str = Field(min_length=1)


class Summary(BaseModel):
    """Structured single-paper summary."""

    model_config = ConfigDict(extra="forbid")

    paper_id: str
    summary: str
    methodology: list[str]
    datasets: list[str]
    findings: list[str]
    limitations: list[str]
    objectives: list[str] = Field(default_factory=list)
    algorithms: list[str] = Field(default_factory=list)
    performance_metrics: list[str] = Field(default_factory=list)
    future_work: list[str] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)


class Gap(BaseModel):
    """A research-gap hypothesis with supporting evidence."""

    model_config = ConfigDict(extra="forbid")

    type: Literal["methodology", "dataset", "performance", "implementation"]
    description: str = Field(min_length=1)
    recommendation: str = Field(min_length=1)
    evidence: list[Evidence] = Field(min_length=1)
    basis: Literal["stated", "inferred"] = "inferred"


class Analysis(BaseModel):
    """Structured analysis response."""

    model_config = ConfigDict(extra="forbid")

    paper_ids: list[str]
    summaries: list[Summary]
    gaps: list[Gap]
    warnings: list[str]
    mode: Literal["offline"] | None = None
    evidence_excerpts: list[Evidence] = Field(default_factory=list)
    providers_used: list[Literal["openai", "gemini", "local", "deterministic"]] = Field(default_factory=list)
