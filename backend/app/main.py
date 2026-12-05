"""FastAPI application entrypoint for the RESEARCHMIND backend.

Run from the ``backend/`` directory so that ``ai_engine`` imports resolve:

    uvicorn app.main:app --reload
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from .config import get_settings
from .database import init_db
from .routes import analysis, health, papers

logger = logging.getLogger("researchmind")


def _configure_logging() -> None:
    if not logging.getLogger().handlers:
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s %(levelname)s %(name)s %(message)s",
        )


@asynccontextmanager
async def lifespan(app: FastAPI):
    _configure_logging()
    settings = get_settings()
    settings.validate_config()
    init_db()
    logger.info("RESEARCHMIND backend started.")
    yield
    logger.info("RESEARCHMIND backend stopped.")


def create_app() -> FastAPI:
    settings = get_settings()
    application = FastAPI(
        title="RESEARCHMIND API",
        description=(
            "AI Research-Gap Discovery Engine backend. "
            "Upload full-text PDFs, search academic sources, and run "
            "evidence-backed research-gap analysis."
        ),
        version="1.0.0",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(health.router, prefix="/api")
    application.include_router(papers.router, prefix="/api")
    application.include_router(analysis.router, prefix="/api")

    @application.exception_handler(StarletteHTTPException)
    async def _http_exception_handler(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": str(exc.detail)},
            headers=getattr(exc, "headers", None),
        )

    @application.exception_handler(RequestValidationError)
    async def _validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        messages = []
        for error in exc.errors():
            location = ".".join(str(part) for part in error.get("loc", ()) if part != "body")
            message = error.get("msg", "Invalid input.")
            messages.append(f"{location}: {message}" if location else message)
        detail = "; ".join(messages) or "Invalid request."
        return JSONResponse(status_code=422, content={"detail": detail})

    @application.exception_handler(Exception)
    async def _unhandled_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        logger.exception("Unhandled error while processing %s", request.url.path)
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error."},
        )

    return application


app = create_app()