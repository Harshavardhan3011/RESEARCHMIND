"""Shared pytest fixtures for the backend test-suite.

Tests run against an isolated in-memory SQLite database and never touch the
production database. The LLM provider and academic search adapter are mocked at
the integration boundary in the individual test modules.
"""

from __future__ import annotations

import os
import sys
import tempfile
from types import SimpleNamespace

# Make the repository root importable so the existing AI-engine tests (which use
# ``backend.ai_engine`` imports) run alongside the backend tests in one command.
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

# Point the module-level engine at a throwaway file DB before importing the app.
# (The per-test engine below is what the routes actually use.)
os.environ.setdefault(
    "DATABASE_URL", f"sqlite:///{os.path.join(tempfile.mkdtemp(), 'test_init.db')}"
)
os.environ.setdefault("MAX_UPLOAD_SIZE_MB", "20")

import fitz  # PyMuPDF
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


def make_pdf(pages: list[str]) -> bytes:
    """Build a PDF whose pages contain the given text (empty string = no text).

    A PDF with no pages cannot be saved by PyMuPDF, so an empty request produces
    a single blank (textless) page, which is treated as metadata-only.
    """
    doc = fitz.open()
    for text in pages or [""]:
        page = doc.new_page()
        if text:
            page.insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


def make_image_only_pdf() -> bytes:
    """Build a PDF with a drawn shape but no extractable text."""
    doc = fitz.open()
    page = doc.new_page()
    page.draw_rect(fitz.Rect(72, 72, 172, 172), color=(0, 0, 1), fill=(0, 0, 1))
    data = doc.tobytes()
    doc.close()
    return data


@pytest.fixture
def env():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(
        bind=engine, autoflush=False, autocommit=False, future=True
    )

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    try:
        yield SimpleNamespace(client=client, Session=TestingSession, engine=engine)
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(engine)
        engine.dispose()