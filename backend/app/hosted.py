"""Serve the built workspace and the API on a single origin."""

from base64 import b64encode
from hmac import compare_digest
import os
from pathlib import Path

from fastapi import HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .main import app

DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"

PUBLIC_DEMO = os.environ.get("RESEARCHMIND_PUBLIC_DEMO") == "1"
SITE_PASSWORD = os.environ.get("RESEARCHMIND_SITE_PASSWORD", "")
RENDER_HOSTED = bool(os.environ.get("RENDER_EXTERNAL_URL"))
BASIC_CHALLENGE = 'Basic realm="RESEARCHMIND", charset="UTF-8"'

if PUBLIC_DEMO:
    @app.middleware("http")
    async def keep_demo_api_read_only(request: Request, call_next):
        if request.url.path.startswith("/api/") and request.method not in {"GET", "HEAD", "OPTIONS"}:
            return JSONResponse({"detail": "The public demo uses sample papers."}, status_code=403)
        return await call_next(request)

elif SITE_PASSWORD or RENDER_HOSTED:
    expected_token = b64encode(f"researchmind:{SITE_PASSWORD}".encode("utf-8"))

    @app.middleware("http")
    async def require_workspace_password(request: Request, call_next):
        headers = {"Cache-Control": "private, no-store"}
        if request.url.path == "/api/health" and request.method in {"GET", "HEAD"}:
            return await call_next(request)
        if len(SITE_PASSWORD) < 16:
            return JSONResponse(
                {"detail": "Workspace access is being configured."}, status_code=503, headers=headers
            )

        scheme, _, token = request.headers.get("authorization", "").partition(" ")
        if scheme.lower() != "basic" or not compare_digest(token.encode("utf-8"), expected_token):
            headers["WWW-Authenticate"] = BASIC_CHALLENGE
            return JSONResponse({"detail": "Sign in to RESEARCHMIND."}, status_code=401, headers=headers)

        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            origin = request.headers.get("origin")
            scheme = "https" if RENDER_HOSTED else request.url.scheme
            expected_origin = f"{scheme}://{request.url.netloc}"
            if (
                (origin is not None and origin != expected_origin)
                or request.headers.get("sec-fetch-site") in {"cross-site", "same-site"}
            ):
                return JSONResponse(
                    {"detail": "Open RESEARCHMIND directly to make this request."},
                    status_code=403,
                    headers=headers,
                )

        response = await call_next(request)
        response.headers.update(headers)
        return response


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
