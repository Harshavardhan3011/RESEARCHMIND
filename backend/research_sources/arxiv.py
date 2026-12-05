"""arXiv legacy API adapter for discovery metadata."""

import re
from threading import Lock
from time import monotonic, sleep
from xml.etree import ElementTree

import httpx

ENDPOINT = "https://export.arxiv.org/api/query"
NS = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}
LOCK = Lock()
NEXT_REQUEST = 0.0
IDENTIFIER = re.compile(r"https?://arxiv\.org/abs/((?:[a-z.\-]+/)?\d+(?:\.\d+)?)(v\d+)?")


def _text(entry, xpath):
    return " ".join(entry.findtext(xpath, "", NS).split())


def _parse_feed(data):
    root = ElementTree.fromstring(data)
    if root.tag != f"{{{NS['atom']}}}feed":
        raise ValueError("arXiv returned an invalid Atom feed.")
    papers = []
    for entry in root.findall("atom:entry", NS):
        identifier = IDENTIFIER.fullmatch(_text(entry, "atom:id"))
        title = _text(entry, "atom:title")
        if title == "Error" and not identifier:
            raise ValueError("arXiv returned an error feed.")
        if not identifier or not title:
            continue
        year = _text(entry, "atom:published")[:4]
        authors = [_text(author, "atom:name") for author in entry.findall("atom:author", NS)]
        papers.append({
            "paper_id": "arxiv-" + identifier[1],
            "title": title,
            "authors": [author for author in authors if author],
            "year": int(year) if year.isdecimal() else None,
            "abstract": _text(entry, "atom:summary") or None,
            "doi": _text(entry, "arxiv:doi") or None,
            "source_url": "https://arxiv.org/abs/" + identifier[1] + (identifier[2] or ""),
            "content_status": "metadata_only",
        })
    return papers


def search_papers(query, limit):
    terms = re.findall(r"[^\W_]+", query)
    if not terms:
        return []
    global NEXT_REQUEST
    if not LOCK.acquire(timeout=3.1):
        raise RuntimeError("arXiv search is busy.")
    try:
        sleep(max(0, NEXT_REQUEST - monotonic()))
        NEXT_REQUEST = monotonic() + 3
        response = httpx.get(
            ENDPOINT,
            params={
                "search_query": " AND ".join(f'all:"{term}"' for term in terms),
                "start": 0, "max_results": limit, "sortBy": "relevance",
            },
            headers={"Accept": "application/atom+xml", "User-Agent": "RESEARCHMIND/1.0"},
            timeout=8.0,
        )
        response.raise_for_status()
    finally:
        LOCK.release()
    return _parse_feed(response.content)[:limit]
