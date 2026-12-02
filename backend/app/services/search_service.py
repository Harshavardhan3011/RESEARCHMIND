"""Academic paper search via the shared research-source adapter.

The adapter (``research_sources.search_papers(query, limit)``) is supplied by the
research-data developer. Until it is available, search returns HTTP 503 rather
than fabricated results. Returned metadata is normalized to ``PaperMetadata`` and
is always ``metadata_only`` (discovery metadata, not extracted full text).
"""

from __future__ import annotations

from collections.abc import Mapping

from ..schemas import PaperMetadata


class SearchUnavailable(Exception):
    """Raised when the academic search adapter cannot serve a request."""


def _load_adapter():
    try:
        from research_sources import search_papers as adapter  # type: ignore
    except Exception as exc:  # noqa: BLE001 - any import failure means unavailable
        raise SearchUnavailable(
            "Academic search is not available yet. The research-source adapter "
            "has not been integrated."
        ) from exc
    if not callable(adapter):
        raise SearchUnavailable("Academic search adapter is not callable.")
    return adapter


def _normalize(result: Mapping, index: int) -> PaperMetadata:
    paper_id = str(result.get("paper_id") or result.get("id") or f"search-{index}")
    authors = result.get("authors") or []
    if isinstance(authors, str):
        authors = [authors]
    year = result.get("year")
    if year is not None:
        try:
            year = int(year)
        except (TypeError, ValueError):
            year = None
    return PaperMetadata(
        paper_id=paper_id,
        title=str(result.get("title") or ""),
        authors=[str(author) for author in authors],
        year=year,
        abstract=result.get("abstract"),
        source_url=result.get("source_url"),
        content_status="metadata_only",
    )


def search_papers(query: str, limit: int) -> list[PaperMetadata]:
    """Search academic sources and return normalized metadata records.

    Raises:
        SearchUnavailable: when the adapter is missing or fails.
    """
    adapter = _load_adapter()
    try:
        results = adapter(query, limit)
    except Exception as exc:  # noqa: BLE001 - normalize any provider failure
        raise SearchUnavailable("Academic search provider is unavailable.") from exc

    if results is None:
        return []
    if not isinstance(results, (list, tuple)):
        raise SearchUnavailable("Academic search provider returned malformed data.")

    normalized: list[PaperMetadata] = []
    for index, result in enumerate(results):
        if not isinstance(result, Mapping):
            raise SearchUnavailable("Academic search provider returned malformed data.")
        normalized.append(_normalize(result, index))
    return normalized