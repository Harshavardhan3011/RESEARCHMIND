"""Academic metadata providers used by the paper search API."""

import logging
import os
import re
import unicodedata
from xml.etree.ElementTree import ParseError

import httpx

from . import arxiv, openalex

LOGGER = logging.getLogger(__name__)
PROVIDERS = {"openalex": openalex, "arxiv": arxiv}


def _keys(paper):
    doi = paper.get("doi")
    if isinstance(doi, str) and doi.strip():
        yield "doi:" + re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", doi.strip().casefold())
    title = unicodedata.normalize("NFKC", paper["title"]).casefold()
    yield "title:" + " ".join(re.findall(r"[^\W_]+", title))


def search_papers(query, limit):
    """Prefer OpenAlex, filling remaining results from arXiv when available."""
    mode = os.environ.get("RESEARCHMIND_SEARCH_SOURCE", "auto").strip().lower()
    if mode != "auto" and mode not in PROVIDERS:
        raise ValueError("RESEARCHMIND_SEARCH_SOURCE must be auto, openalex or arxiv.")

    combined, seen = [], set()
    available = False
    for name in PROVIDERS if mode == "auto" else (mode,):
        try:
            papers = PROVIDERS[name].search_papers(query, limit)
            available = True
        except (httpx.HTTPError, ValueError, RuntimeError, ParseError) as exc:
            LOGGER.warning("Paper search provider %s failed (%s)", name, type(exc).__name__)
            continue
        for paper in papers:
            keys = set(_keys(paper))
            if not keys.intersection(seen):
                combined.append(paper)
            seen.update(keys)
            if len(combined) == limit:
                return combined
    if not available:
        raise RuntimeError("No academic search provider is available.")
    return combined

__all__ = ["search_papers"]
