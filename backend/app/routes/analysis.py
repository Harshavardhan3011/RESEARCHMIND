"""AI research analysis endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ai_engine import (  # type: ignore
    InvalidPaperInput,
    ModelUnavailable,
    ProviderResponseError,
)

from ..database import get_db
from ..schemas import Analysis, AnalysisRequest
from ..services import analysis_service

router = APIRouter(tags=["analysis"])


@router.post("/analysis/run", response_model=Analysis, response_model_exclude_unset=True)
def run(
    payload: AnalysisRequest, db: Session = Depends(get_db)
) -> Analysis:
    """Validate the request and run the AI engine over stored full-text papers."""
    try:
        result = analysis_service.run_analysis(db, payload.paper_ids, payload.topic, offline_only=payload.mode == "offline")
    except analysis_service.PaperNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except analysis_service.MetadataOnlyPaper as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except InvalidPaperInput as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except (ModelUnavailable, ProviderResponseError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return Analysis.model_validate(result)
