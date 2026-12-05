"""Search OpenAlex and map public work metadata to the shared paper shape."""

import os
import re
from urllib.parse import urlsplit

import httpx

OPENALEX_WORKS = "https://api.openalex.org/works"
FIELDS = "id,title,authorships,publication_year,abstract_inverted_index,doi,primary_location"
WORK_ID = re.compile(r"https://openalex\.org/(W\d+)")


def _abstract(index):
    if not isinstance(index, dict):
        return None
    words = {}
    for word, positions in index.items():
        if isinstance(positions, list):
            for position in positions:
                if type(position) is int and position >= 0:
                    words[position] = word
    return " ".join(words[position] for position in sorted(words)) or None


def _public_url(*candidates):
    for candidate in candidates:
        if isinstance(candidate, str):
            try:
                url = urlsplit(candidate)
                if url.scheme in {"http", "https"} and url.hostname and not url.username:
                    return candidate
            except ValueError:
                continue
    return None


def _paper(work):
    if not isinstance(work, dict):
        return None
    work_url = work.get("id")
    identifier = WORK_ID.fullmatch(work_url) if isinstance(work_url, str) else None
    title = work.get("title")
    if not identifier or not isinstance(title, str) or not title.strip():
        return None
    authors = []
    for entry in work.get("authorships") or ():
        author = entry.get("author") if isinstance(entry, dict) else None
        name = author.get("display_name") if isinstance(author, dict) else None
        if isinstance(name, str) and name.strip():
            authors.append(name.strip())
    location = work.get("primary_location")
    landing_page = location.get("landing_page_url") if isinstance(location, dict) else None
    return {
        "paper_id": "openalex-" + identifier[1],
        "title": title.strip(),
        "authors": authors,
        "year": work.get("publication_year"),
        "abstract": _abstract(work.get("abstract_inverted_index")),
        "doi": work.get("doi"),
        "source_url": _public_url(landing_page, work.get("doi"), work_url),
        "content_status": "metadata_only",
    }


def search_papers(query, limit):
    api_key = os.environ.get("OPENALEX_API_KEY", "").strip()
    headers = {"Accept": "application/json", "User-Agent": "RESEARCHMIND/1.0"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    response = httpx.get(
        OPENALEX_WORKS,
        params={"search": query, "per-page": limit, "select": FIELDS},
        headers=headers,
        timeout=8.0,
    )
    response.raise_for_status()
    body = response.json()
    if not isinstance(body, dict) or not isinstance(body.get("results"), list):
        raise ValueError("OpenAlex returned malformed search results.")
    return [paper for work in body["results"] if (paper := _paper(work)) is not None][:limit]
