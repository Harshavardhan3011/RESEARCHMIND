"""Tests for health, search, upload, list and retrieval endpoints."""

from __future__ import annotations

import json
import sys
import types
from pathlib import Path

import jsonschema
import httpx
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from conftest import make_image_only_pdf, make_pdf

CONTRACTS = Path(__file__).resolve().parents[2] / "contracts"
SCHEMAS = json.loads((CONTRACTS / "schemas.json").read_text(encoding="utf-8"))
FIXTURES = json.loads((CONTRACTS / "fixtures.json").read_text(encoding="utf-8"))

MAX = 20 * 1024 * 1024


def validate(instance, def_name: str) -> None:
    schema = dict(SCHEMAS)
    schema["$ref"] = f"#/$defs/{def_name}"
    jsonschema.Draft202012Validator(schema).validate(instance)


def upload(client, files):
    return client.post(
        "/api/papers/upload",
        files=[("files", (name, data, "application/pdf")) for name, data in files],
    )


def test_health(env):
    response = env.client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_empty_listing(env):
    response = env.client.get("/api/papers")
    assert response.status_code == 200
    assert response.json() == {"papers": []}


def test_successful_upload(env):
    response = upload(env.client, [("crop.pdf", make_pdf(["Leaf symptoms were classified."]))])
    assert response.status_code == 200
    body = response.json()
    assert len(body["papers"]) == 1 and body["errors"] == []
    paper = body["papers"][0]
    assert paper["content_status"] == "full_text"
    assert "pages" not in paper
    validate(paper, "PaperMetadata")


def test_multiple_uploads(env):
    response = upload(
        env.client,
        [("a.pdf", make_pdf(["First paper text."])), ("b.pdf", make_pdf(["Second paper text."]))],
    )
    body = response.json()
    assert len(body["papers"]) == 2 and body["errors"] == []


def test_invalid_extension(env):
    response = upload(env.client, [("notes.txt", b"hello")])
    body = response.json()
    assert body["papers"] == []
    assert len(body["errors"]) == 1 and body["errors"][0]["filename"] == "notes.txt"


def test_invalid_pdf_content(env):
    response = upload(env.client, [("fake.pdf", b"this is not a pdf")])
    body = response.json()
    assert body["papers"] == [] and len(body["errors"]) == 1


def test_corrupted_pdf(env):
    response = upload(env.client, [("broken.pdf", b"%PDF-1.4\nnot really a pdf")])
    body = response.json()
    assert body["papers"] == [] and len(body["errors"]) == 1
    assert "corrupt" in body["errors"][0]["detail"].lower()


def test_empty_pdf_is_metadata_only(env):
    response = upload(env.client, [("empty.pdf", make_pdf([]))])
    body = response.json()
    assert len(body["papers"]) == 1 and body["errors"] == []
    assert body["papers"][0]["content_status"] == "metadata_only"


def test_image_only_pdf_is_metadata_only(env):
    response = upload(env.client, [("scan.pdf", make_image_only_pdf())])
    body = response.json()
    assert len(body["papers"]) == 1
    assert body["papers"][0]["content_status"] == "metadata_only"


def test_duplicate_upload_detected(env):
    data = make_pdf(["Duplicate detection text."])
    first = upload(env.client, [("dup.pdf", data)]).json()
    assert len(first["papers"]) == 1
    second = upload(env.client, [("dup.pdf", data)]).json()
    assert second["papers"] == []
    assert len(second["errors"]) == 1
    assert "duplicate" in second["errors"][0]["detail"].lower()
    # Only one paper stored.
    assert len(env.client.get("/api/papers").json()["papers"]) == 1


def test_partial_batch_success(env):
    response = upload(
        env.client,
        [("good.pdf", make_pdf(["Valid content here."])), ("bad.pdf", b"nope")],
    )
    body = response.json()
    assert len(body["papers"]) == 1 and len(body["errors"]) == 1


def test_pages_and_text_preserved(env):
    upload(env.client, [("two.pdf", make_pdf(["Page one text.", "Page two text."]))])
    paper_id = env.client.get("/api/papers").json()["papers"][0]["paper_id"]

    from app.models import Paper

    session = env.Session()
    paper = session.query(Paper).filter(Paper.id == paper_id).first()
    assert [page.page_number for page in paper.pages] == [1, 2]
    assert paper.pages[0].text.strip() == "Page one text."
    assert paper.pages[1].text.strip() == "Page two text."
    session.close()


def test_metadata_extraction_and_nulls(env):
    response = upload(env.client, [("My Paper.pdf", make_pdf(["Some extracted text."]))])
    paper = response.json()["papers"][0]
    assert paper["title"] == "My Paper"  # filename stem fallback
    assert paper["authors"] == []
    assert paper["year"] is None
    assert paper["abstract"] is None
    assert paper["source_url"] is None


def test_persistence_across_restarts(tmp_path):
    from app.models import Paper
    from app.services import pdf_service, storage_service

    db_path = tmp_path / "persist.db"
    url = f"sqlite:///{db_path}"

    engine1 = create_engine(url, connect_args={"check_same_thread": False})
    from app.database import Base

    Base.metadata.create_all(engine1)
    session1 = sessionmaker(bind=engine1)()
    extracted = pdf_service.process_pdf("p.pdf", make_pdf(["Persisted text."]), MAX)
    paper, created = storage_service.save_extracted(session1, extracted)
    assert created is True
    paper_id = paper.id
    session1.close()
    engine1.dispose()

    engine2 = create_engine(url, connect_args={"check_same_thread": False})
    session2 = sessionmaker(bind=engine2)()
    reloaded = session2.query(Paper).filter(Paper.id == paper_id).first()
    assert reloaded is not None
    assert reloaded.content_status == "full_text"
    assert len(reloaded.pages) == 1
    session2.close()
    engine2.dispose()


def test_retrieval_and_missing(env):
    upload(env.client, [("find.pdf", make_pdf(["Findable text."]))])
    paper_id = env.client.get("/api/papers").json()["papers"][0]["paper_id"]

    response = env.client.get(f"/api/papers/{paper_id}")
    assert response.status_code == 200
    body = response.json()
    assert "pages" not in body
    assert "Findable text." not in response.text  # internal page text not exposed
    validate(body, "PaperMetadata")

    missing = env.client.get("/api/papers/does-not-exist")
    assert missing.status_code == 404
    assert "detail" in missing.json()


def test_search_parameter_validation(env):
    assert env.client.get("/api/papers/search").status_code == 422
    assert env.client.get("/api/papers/search?q=crop&limit=0").status_code == 422
    assert env.client.get("/api/papers/search?q=%20").status_code == 422


def test_search_unavailable(env, monkeypatch):
    def rate_limited(url, **kwargs):
        return httpx.Response(429, request=httpx.Request("GET", url), json={"error": "rate limit"})

    monkeypatch.setenv("RESEARCHMIND_SEARCH_SOURCE", "openalex")
    monkeypatch.setattr("research_sources.openalex.httpx.get", rate_limited)
    response = env.client.get("/api/papers/search?q=crop")
    assert response.status_code == 503
    assert "detail" in response.json()


def test_search_maps_openalex_metadata(env, monkeypatch):
    requested = {}

    def openalex_response(url, **kwargs):
        requested.update(kwargs)
        works = [{
            "id": "https://openalex.org/W123",
            "title": "Crop study",
            "authorships": [{"author": {"display_name": "A. Scientist"}}],
            "publication_year": 2024,
            "abstract_inverted_index": {"growth": [1], "Crop": [0], "improved.": [2]},
            "primary_location": {"landing_page_url": "https://example.org/study"},
        }]
        return httpx.Response(200, request=httpx.Request("GET", url), json={"results": works})

    monkeypatch.setenv("RESEARCHMIND_SEARCH_SOURCE", "openalex")
    monkeypatch.setenv("OPENALEX_API_KEY", "unit-test-key")
    monkeypatch.setattr("research_sources.openalex.httpx.get", openalex_response)
    response = env.client.get("/api/papers/search?q=crop&limit=2")
    assert response.status_code == 200
    paper, = response.json()["papers"]
    assert paper == {
        "paper_id": "openalex-W123", "title": "Crop study", "authors": ["A. Scientist"],
        "year": 2024, "abstract": "Crop growth improved.",
        "source_url": "https://example.org/study", "content_status": "metadata_only",
    }
    assert requested["params"]["search"] == "crop"
    assert requested["params"]["per-page"] == 2
    assert "api_key" not in requested["params"]
    assert requested["headers"]["Authorization"] == "Bearer unit-test-key"
    validate(paper, "PaperMetadata")


def test_search_result_normalization(env):
    fake = types.ModuleType("research_sources")
    fake.search_papers = lambda query, limit: [
        {
            "paper_id": "P100",
            "title": "A search result",
            "authors": ["Alice", "Bob"],
            "year": 2021,
            "source_url": "https://example.org/p/1",
        }
    ]
    sys.modules["research_sources"] = fake
    try:
        response = env.client.get("/api/papers/search?q=crop&limit=5")
        assert response.status_code == 200
        papers = response.json()["papers"]
        assert len(papers) == 1
        assert papers[0]["content_status"] == "metadata_only"
        assert papers[0]["year"] == 2021
        validate(papers[0], "PaperMetadata")
    finally:
        sys.modules.pop("research_sources", None)
