"""AI research analysis orchestration over the existing AI engine.

Reconstructs normalized ``PaperRecord`` dictionaries from SQLite and delegates to
``ai_engine.analyze`` or to local source-excerpt retrieval.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from ai_engine import (  # type: ignore
    InvalidPaperInput,
    ModelUnavailable,
    ProviderResponseError,
    analyze,
    analyze_excerpts,
)

from ..models import Paper

__all__ = [
    "run_analysis",
    "PaperNotFound",
    "MetadataOnlyPaper",
    "InvalidPaperInput",
    "ModelUnavailable",
    "ProviderResponseError",
]


class PaperNotFound(Exception):
    """Raised when one or more requested papers do not exist."""


class MetadataOnlyPaper(Exception):
    """Raised when a requested paper lacks extractable full text."""


def _build_record(paper: Paper) -> dict:
    return {
        "paper_id": paper.id,
        "title": paper.title,
        "authors": list(paper.authors or []),
        "year": paper.year,
        "abstract": paper.abstract,
        "source_url": paper.source_url,
        "content_status": paper.content_status,
        "pages": [
            {"page_number": page.page_number, "text": page.text}
            for page in sorted(paper.pages, key=lambda p: p.page_number)
        ],
    }


def run_analysis(db: Session, paper_ids: list[str], topic: str, *, offline_only: bool = False) -> dict:
    """Validate the request against stored papers and run the AI engine.

    Raises:
        PaperNotFound: if any requested paper ID is unknown.
        MetadataOnlyPaper: if any requested paper has no full text.
        InvalidPaperInput / ModelUnavailable / ProviderResponseError: from engine.
    """
    unique_ids = list(dict.fromkeys(paper_ids))
    papers = {
        paper.id: paper
        for paper in db.query(Paper).filter(Paper.id.in_(unique_ids)).all()
    }

    missing = [paper_id for paper_id in unique_ids if paper_id not in papers]
    if missing:
        raise PaperNotFound(
            "Unknown paper ID(s): " + ", ".join(missing) + "."
        )

    records = []
    for paper_id in unique_ids:
        paper = papers[paper_id]
        has_text = paper.content_status == "full_text" and any(
            page.text.strip() for page in paper.pages
        )
        if not has_text:
            raise MetadataOnlyPaper(
                f"Paper {paper_id} has no extractable full text and cannot be analyzed."
            )
        records.append(_build_record(paper))

    if offline_only:
        return analyze_excerpts(records, topic)
    try:
        return analyze(records, topic)
    except (ModelUnavailable, ProviderResponseError) as exc:
        report = analyze_excerpts(records, topic)
        report["warnings"].insert(0, f"AI synthesis unavailable. {exc}")
        return report
