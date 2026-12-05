"""Tests for the AI analysis endpoint and engine integration."""

from __future__ import annotations

import json
from pathlib import Path

import jsonschema
import pytest

from conftest import make_pdf  # noqa: F401  (kept for parity / future use)

CONTRACTS = Path(__file__).resolve().parents[2] / "contracts"
SCHEMAS = json.loads((CONTRACTS / "schemas.json").read_text(encoding="utf-8"))
FIXTURES = json.loads((CONTRACTS / "fixtures.json").read_text(encoding="utf-8"))


def validate(instance, def_name: str) -> None:
    schema = dict(SCHEMAS)
    schema["$ref"] = f"#/$defs/{def_name}"
    jsonschema.Draft202012Validator(schema).validate(instance)


def add_paper(session, paper_id: str, pages, status: str = "full_text"):
    from app.models import Paper, PaperPage

    paper = Paper(
        id=paper_id,
        title=f"Title {paper_id}",
        authors=[],
        year=None,
        abstract=None,
        source_url=None,
        content_status=status,
        original_filename=f"{paper_id}.pdf",
        file_sha256=paper_id,
    )
    paper.pages = [PaperPage(page_number=number, text=text) for number, text in pages]
    session.add(paper)
    session.commit()
    return paper_id


def single_response(paper_id: str) -> dict:
    return {
        "paper_ids": [paper_id],
        "summaries": [
            {
                "paper_id": paper_id,
                "summary": "A concise summary.",
                "methodology": ["CNN"],
                "datasets": ["Greenhouse images"],
                "findings": [],
                "limitations": ["No outdoor data"],
            }
        ],
        "gaps": [],
        "warnings": ["Select at least two full-text papers to generate comparison gaps."],
    }


def test_single_paper_analysis(env, monkeypatch):
    session = env.Session()
    add_paper(session, "P001", [(1, "A convolutional network classified leaves.")])
    session.close()

    captured = {}

    def fake_analyze(records, topic):
        captured["records"] = records
        captured["topic"] = topic
        return single_response("P001")

    monkeypatch.setattr("app.services.analysis_service.analyze", fake_analyze)

    response = env.client.post(
        "/api/analysis/run", json={"paper_ids": ["P001"], "topic": "crop disease"}
    )
    assert response.status_code == 200
    body = response.json()
    validate(body, "Analysis")
    assert captured["topic"] == "crop disease"
    # Normalized record passed to the engine, with page numbers preserved.
    record = captured["records"][0]
    assert record["paper_id"] == "P001"
    assert record["content_status"] == "full_text"
    assert record["pages"][0]["page_number"] == 1


def test_multi_paper_analysis_matches_fixture(env, monkeypatch):
    session = env.Session()
    for record in FIXTURES["paper_records"]:
        add_paper(
            session,
            record["paper_id"],
            [(p["page_number"], p["text"]) for p in record["pages"]],
        )
    session.close()

    monkeypatch.setattr(
        "app.services.analysis_service.analyze", lambda records, topic: FIXTURES["analysis"]
    )

    response = env.client.post(
        "/api/analysis/run",
        json={"paper_ids": ["P001", "P002"], "topic": "crop disease"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body == FIXTURES["analysis"]
    validate(body, "Analysis")
    # Evidence and warnings preserved.
    assert body["gaps"][0]["evidence"][0]["page"] == 2
    assert body["warnings"] == []


def test_blank_topic_rejected(env):
    response = env.client.post(
        "/api/analysis/run", json={"paper_ids": ["P001"], "topic": "   "}
    )
    assert response.status_code == 422
    assert "detail" in response.json()


def test_empty_paper_ids_rejected(env):
    response = env.client.post(
        "/api/analysis/run", json={"paper_ids": [], "topic": "crop"}
    )
    assert response.status_code == 422


def test_duplicate_paper_ids_rejected(env):
    response = env.client.post(
        "/api/analysis/run", json={"paper_ids": ["P001", "P001"], "topic": "crop"}
    )
    assert response.status_code == 422


def test_unknown_paper_returns_404(env, monkeypatch):
    session = env.Session()
    add_paper(session, "P001", [(1, "Some full text.")])
    session.close()
    monkeypatch.setattr(
        "app.services.analysis_service.analyze", lambda records, topic: single_response("P001")
    )
    response = env.client.post(
        "/api/analysis/run", json={"paper_ids": ["P001", "P999"], "topic": "crop"}
    )
    assert response.status_code == 404


def test_metadata_only_paper_rejected(env, monkeypatch):
    session = env.Session()
    add_paper(session, "P001", [], status="metadata_only")
    session.close()
    called = {"n": 0}

    def fake_analyze(records, topic):
        called["n"] += 1
        return single_response("P001")

    monkeypatch.setattr("app.services.analysis_service.analyze", fake_analyze)
    response = env.client.post(
        "/api/analysis/run", json={"paper_ids": ["P001"], "topic": "crop"}
    )
    assert response.status_code == 422
    assert called["n"] == 0  # engine never invoked


def test_full_text_without_pages_rejected(env, monkeypatch):
    session = env.Session()
    add_paper(session, "P001", [], status="full_text")
    session.close()
    monkeypatch.setattr(
        "app.services.analysis_service.analyze", lambda records, topic: single_response("P001")
    )
    response = env.client.post(
        "/api/analysis/run", json={"paper_ids": ["P001"], "topic": "crop"}
    )
    assert response.status_code == 422


def test_invalid_paper_input_maps_to_422(env, monkeypatch):
    from ai_engine import InvalidPaperInput

    session = env.Session()
    add_paper(session, "P001", [(1, "Full text available.")])
    session.close()

    def boom(records, topic):
        raise InvalidPaperInput("bad input")

    monkeypatch.setattr("app.services.analysis_service.analyze", boom)
    response = env.client.post(
        "/api/analysis/run", json={"paper_ids": ["P001"], "topic": "crop"}
    )
    assert response.status_code == 422
    assert "detail" in response.json()


@pytest.mark.parametrize(
    "exc_name",
    ["ModelUnavailable", "ProviderResponseError"],
)
def test_provider_failures_map_to_503(env, monkeypatch, exc_name):
    import ai_engine

    session = env.Session()
    add_paper(session, "P001", [(1, "Full text available.")])
    session.close()

    exc_cls = getattr(ai_engine, exc_name)

    def boom(records, topic):
        raise exc_cls("provider down")

    monkeypatch.setattr("app.services.analysis_service.analyze", boom)
    response = env.client.post(
        "/api/analysis/run", json={"paper_ids": ["P001"], "topic": "crop"}
    )
    assert response.status_code == 503
    body = response.json()
    assert "detail" in body
    # No fabricated analysis returned.
    assert "summaries" not in body