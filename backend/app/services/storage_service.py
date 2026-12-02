"""Persistence for extracted papers with file-hash duplicate detection."""

from __future__ import annotations

import uuid

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ..models import Paper, PaperPage
from .pdf_service import ExtractedPDF


class StorageError(Exception):
    """Raised when a paper cannot be persisted."""


def find_by_hash(db: Session, file_sha256: str) -> Paper | None:
    """Return an existing paper with the same file hash, if any."""
    return db.query(Paper).filter(Paper.file_sha256 == file_sha256).first()


def save_extracted(db: Session, extracted: ExtractedPDF) -> tuple[Paper, bool]:
    """Persist a paper and its pages.

    Returns ``(paper, created)`` where ``created`` is ``False`` when a duplicate
    file hash already exists. Rolls back on any database failure.
    """
    existing = find_by_hash(db, extracted.file_sha256)
    if existing is not None:
        return existing, False

    paper = Paper(
        id=uuid.uuid4().hex,
        title=extracted.title,
        authors=extracted.authors,
        year=extracted.year,
        abstract=extracted.abstract,
        source_url=extracted.source_url,
        content_status=extracted.content_status,
        original_filename=extracted.original_filename,
        file_sha256=extracted.file_sha256,
    )
    paper.pages = [
        PaperPage(page_number=page["page_number"], text=page["text"])
        for page in extracted.pages
    ]

    try:
        db.add(paper)
        db.commit()
        db.refresh(paper)
    except SQLAlchemyError as exc:
        db.rollback()
        raise StorageError("Could not save the paper to the database.") from exc

    return paper, True