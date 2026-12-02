"""Paper search, upload, list and retrieval endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy.orm import Session

from ..database import get_db
from ..schemas import PaperMetadata, UploadError, UploadResponse
from ..services import paper_service, pdf_service, search_service, storage_service
from ..config import get_settings

router = APIRouter(tags=["papers"])


@router.get("/papers/search")
def search(
    q: str = Query(..., min_length=1, description="Search query"),
    limit: int = Query(10, ge=1, le=50, description="Maximum results"),
) -> dict[str, list[PaperMetadata]]:
    """Search academic sources and return metadata-only records."""
    query = q.strip()
    if not query:
        raise HTTPException(status_code=422, detail="Search query must be nonblank.")
    try:
        results = search_service.search_papers(query, limit)
    except search_service.SearchUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {"papers": results}


@router.post("/papers/upload", response_model=UploadResponse)
def upload(
    files: list[UploadFile] = File(..., description="One or more PDF files"),
    db: Session = Depends(get_db),
) -> UploadResponse:
    """Validate, extract and persist multiple PDFs with partial success."""
    settings = get_settings()
    papers: list[PaperMetadata] = []
    errors: list[UploadError] = []

    for upload_file in files:
        filename = upload_file.filename or "document.pdf"
        try:
            data = upload_file.file.read()
            extracted = pdf_service.process_pdf(
                filename, data, settings.max_upload_size_bytes
            )
        except pdf_service.PDFError as exc:
            errors.append(UploadError(filename=filename, detail=str(exc)))
            continue
        except Exception:  # noqa: BLE001 - never leak internal errors
            errors.append(
                UploadError(filename=filename, detail="Could not process the file.")
            )
            continue
        finally:
            upload_file.file.close()

        try:
            paper, created = storage_service.save_extracted(db, extracted)
        except storage_service.StorageError as exc:
            errors.append(UploadError(filename=filename, detail=str(exc)))
            continue

        if not created:
            errors.append(
                UploadError(
                    filename=filename,
                    detail="Duplicate file: this PDF has already been uploaded.",
                )
            )
            continue

        papers.append(paper_service.to_metadata(paper))

    return UploadResponse(papers=papers, errors=errors)


@router.get("/papers")
def list_saved(db: Session = Depends(get_db)) -> dict[str, list[PaperMetadata]]:
    """List saved paper metadata. Never exposes internal page text."""
    return {"papers": paper_service.list_papers(db)}


@router.get("/papers/{paper_id}", response_model=PaperMetadata)
def get_one(paper_id: str, db: Session = Depends(get_db)) -> PaperMetadata:
    """Retrieve a single paper's metadata by ID (404 when missing)."""
    paper = paper_service.get_paper(db, paper_id)
    if paper is None:
        raise HTTPException(status_code=404, detail=f"Paper {paper_id} was not found.")
    return paper_service.to_metadata(paper)