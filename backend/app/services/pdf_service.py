"""PDF ingestion and text extraction using PyMuPDF.

Extraction is conservative: missing academic metadata is left as ``None`` rather
than invented. A document with no extractable text is marked ``metadata_only``.
"""

from __future__ import annotations

import hashlib
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

import fitz  # PyMuPDF

_AUTHOR_SPLIT = re.compile(r"[;,]")
_PDF_SIGNATURE = b"%PDF-"


class PDFError(Exception):
    """Raised when an uploaded file is not a usable PDF."""


@dataclass
class ExtractedPDF:
    """Normalized result of processing a single PDF."""

    title: str
    authors: list[str]
    year: int | None
    abstract: str | None
    source_url: str | None
    content_status: str
    original_filename: str
    file_sha256: str
    pages: list[dict] = field(default_factory=list)


def _safe_filename(filename: str) -> str:
    """Reduce an uploaded filename to a safe basename without directories."""
    name = filename.replace("\\", "/").split("/")[-1].strip()
    # Strip control characters and keep a conservative character set.
    name = re.sub(r"[\x00-\x1f\x7f]", "", name)
    return name or "document.pdf"


def _extract_authors(raw: str | None) -> list[str]:
    if not raw:
        return []
    return [part.strip() for part in _AUTHOR_SPLIT.split(raw) if part.strip()]


def _extract_year(doc: "fitz.Document") -> int | None:
    """Conservatively read a publication year only when clearly encoded."""
    metadata = doc.metadata or {}
    for key in ("publication_year", "year"):
        value = (metadata.get(key) or "").strip()
        if value.isdigit() and len(value) == 4:
            return int(value)
    return None


def _ocr_page(page: "fitz.Page") -> str:
    """Run local Tesseract OCR when it is installed and OCR is enabled."""
    if os.environ.get("RESEARCHMIND_ENABLE_OCR", "1").strip().lower() in {"0", "false", "no", "off"}:
        return ""
    try:
        import pytesseract
        from PIL import Image
        from io import BytesIO

        pixmap = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
        image = Image.open(BytesIO(pixmap.tobytes("png")))
        return pytesseract.image_to_string(image)
    except Exception:
        return ""


def process_pdf(filename: str, data: bytes, max_size_bytes: int) -> ExtractedPDF:
    """Validate and extract a single PDF.

    Raises:
        PDFError: when the file is empty, too large, misnamed, lacks a PDF
            signature, or cannot be parsed.
    """
    safe_name = _safe_filename(filename)

    if not safe_name.lower().endswith(".pdf"):
        raise PDFError("File is not a .pdf document.")
    if not data:
        raise PDFError("File is empty.")
    if len(data) > max_size_bytes:
        raise PDFError(
            f"File exceeds the maximum upload size of {max_size_bytes // (1024 * 1024)} MB."
        )
    if _PDF_SIGNATURE not in data[:1024]:
        raise PDFError("File is missing a valid PDF signature.")

    try:
        doc = fitz.open(stream=data, filetype="pdf")
    except Exception as exc:  # noqa: BLE001 - any parse failure is a bad PDF
        raise PDFError("File is corrupted or not a readable PDF.") from exc

    try:
        if doc.needs_pass:
            raise PDFError("Password-protected PDFs are not supported.")
        metadata = doc.metadata or {}
        title = (metadata.get("title") or "").strip() or Path(safe_name).stem
        authors = _extract_authors(metadata.get("author"))
        year = _extract_year(doc)
        abstract = (metadata.get("subject") or "").strip() or None
        source_url = (metadata.get("keywords") or "").strip() or None
        if source_url and not re.match(r"^https?://", source_url):
            source_url = None

        pages: list[dict] = []
        has_text = False
        for index, page in enumerate(doc):
            text = page.get_text() or ""
            if len(text.strip()) < 40:
                ocr_text = _ocr_page(page)
                if ocr_text.strip():
                    text = ocr_text
            if text.strip():
                has_text = True
            pages.append({"page_number": index + 1, "text": text})
    finally:
        doc.close()

    return ExtractedPDF(
        title=title,
        authors=authors,
        year=year,
        abstract=abstract,
        source_url=source_url,
        content_status="full_text" if has_text else "metadata_only",
        original_filename=safe_name,
        file_sha256=hashlib.sha256(data).hexdigest(),
        pages=pages,
    )