"""Paper query helpers and public serialization."""

from __future__ import annotations

from sqlalchemy.orm import Session

from ..models import Paper
from ..schemas import PaperMetadata, PaperRecord, PageRecord


def to_metadata(paper: Paper) -> PaperMetadata:
    """Serialize a paper to public metadata (never includes page text)."""
    return PaperMetadata(
        paper_id=paper.id,
        title=paper.title,
        authors=list(paper.authors or []),
        year=paper.year,
        abstract=paper.abstract,
        source_url=paper.source_url,
        content_status=paper.content_status,
    )


def list_papers(db: Session) -> list[PaperMetadata]:
    """Return metadata for all stored papers, newest first."""
    papers = db.query(Paper).order_by(Paper.created_at.desc(), Paper.id).all()
    return [to_metadata(paper) for paper in papers]


def get_paper(db: Session, paper_id: str) -> Paper | None:
    """Return a single paper by ID, or ``None``."""
    return db.query(Paper).filter(Paper.id == paper_id).first()


def to_record(paper: Paper) -> PaperRecord:
    """Serialize a paper to the internal record including page text."""
    return PaperRecord(
        paper_id=paper.id,
        title=paper.title,
        authors=list(paper.authors or []),
        year=paper.year,
        abstract=paper.abstract,
        source_url=paper.source_url,
        content_status=paper.content_status,
        pages=[
            PageRecord(page_number=page.page_number, text=page.text)
            for page in sorted(paper.pages, key=lambda p: p.page_number)
        ],
    )