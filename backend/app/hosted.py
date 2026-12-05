"""Serve the built workspace and the API on a single origin."""

import os
from pathlib import Path

from fastapi import HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .main import app

DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"

if os.environ.get("RESEARCHMIND_PUBLIC_DEMO") == "1":
    @app.middleware("http")
    async def keep_demo_api_read_only(request: Request, call_next):
        if request.url.path.startswith("/api/") and request.method not in {"GET", "HEAD", "OPTIONS"}:
            return JSONResponse({"detail": "The public demo uses sample papers."}, status_code=403)
        return await call_next(request)

app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="workspace-assets")


@app.get("/favicon.svg", include_in_schema=False)
async def favicon():
    return FileResponse(DIST / "favicon.svg")


@app.get("/{path:path}", include_in_schema=False)
async def workspace(path: str):
    # Serve the React router for deep links while preserving API 404 responses.
    if path == "api" or path.startswith("api/"):
        raise HTTPException(status_code=404, detail="Not Found")
    return FileResponse(DIST / "index.html")
