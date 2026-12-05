from unittest.mock import Mock

import httpx
import pytest

import research_sources
from research_sources import arxiv, openalex

FEED = b"""<feed xmlns="http://www.w3.org/2005/Atom"
                xmlns:arxiv="http://arxiv.org/schemas/atom">
  <entry><id>http://arxiv.org/abs/1911.10317v1</id>
    <title>PlantDoc: A Dataset for Visual Plant Disease Detection</title>
    <author><name>Author Example</name></author>
    <published>2019-11-23T00:00:00Z</published>
    <summary>Search metadata only.</summary><arxiv:doi>10.1234/plantdoc</arxiv:doi>
  </entry>
</feed>"""


def test_arxiv_api_parses_and_preserves_version(monkeypatch):
    response = httpx.Response(200, request=httpx.Request("GET", arxiv.ENDPOINT), content=FEED)
    request = Mock(return_value=response)
    monkeypatch.setattr(arxiv.httpx, "get", request)
    monkeypatch.setattr(arxiv, "NEXT_REQUEST", 0)
    wait = Mock()
    monkeypatch.setattr(arxiv, "sleep", wait)
    clock = Mock(return_value=100)
    monkeypatch.setattr(arxiv, "monotonic", clock)
    paper, = arxiv.search_papers("crop disease", 1)
    arxiv.search_papers("crop disease", 1)
    assert wait.call_args_list[1].args == (3,)
    assert request.call_args.kwargs["params"]["search_query"] == 'all:"crop" AND all:"disease"'
    assert paper == {
        "paper_id": "arxiv-1911.10317",
        "title": "PlantDoc: A Dataset for Visual Plant Disease Detection",
        "authors": ["Author Example"],
        "year": 2019,
        "abstract": "Search metadata only.",
        "doi": "10.1234/plantdoc",
        "source_url": "https://arxiv.org/abs/1911.10317v1",
        "content_status": "metadata_only",
    }


def test_arxiv_error_feed_is_not_an_empty_result():
    bad_feed = b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Error</title></entry></feed>'
    with pytest.raises(ValueError, match="error feed"):
        arxiv._parse_feed(bad_feed)


def test_search_supplements_and_deduplicates(monkeypatch):
    monkeypatch.delenv("RESEARCHMIND_SEARCH_SOURCE", raising=False)
    primary = {"title": "A crop study", "doi": "https://doi.org/10.1234/test"}
    extra = {"title": "Studies of rice"}
    monkeypatch.setattr(openalex, "search_papers", Mock(return_value=[primary]))
    secondary = Mock(return_value=[
        {"title": "Different title same DOI", "doi": "10.1234/TEST"},
        {"title": "A crop study!"},
        extra,
    ])
    monkeypatch.setattr(arxiv, "search_papers", secondary)
    assert research_sources.search_papers("crop", 2) == [primary, extra]
    secondary.assert_called_once_with("crop", 2)


def test_search_falls_back_and_surfaces_total_failure(monkeypatch):
    monkeypatch.delenv("RESEARCHMIND_SEARCH_SOURCE", raising=False)
    fail = Mock(side_effect=httpx.ConnectError("unavailable"))
    monkeypatch.setattr(openalex, "search_papers", fail)
    secondary = Mock(return_value=[{"title": "arXiv paper"}])
    monkeypatch.setattr(arxiv, "search_papers", secondary)
    assert research_sources.search_papers("crop", 1) == [{"title": "arXiv paper"}]
    secondary.side_effect = httpx.ConnectError("unavailable")
    with pytest.raises(RuntimeError, match="No academic search provider"):
        research_sources.search_papers("crop", 1)
