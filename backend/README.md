# RESEARCHMIND — Backend

Backend for **RESEARCHMIND**, an AI Research-Gap Discovery Engine. It ingests
full-text research PDFs, extracts and persists page text, searches academic
sources, and runs the existing evidence-grounded AI engine to produce structured
summaries and research-gap hypotheses with verbatim citations.

- **Developer:** Kishan
- **Responsibility:** Backend Development, Database Management and API Integration
- **Branch:** `feature/backend` → integrates into `develop`

The backend is modular, independently runnable, and ready for integration with the
existing React frontend and the existing AI engine. It does not modify the AI
engine, shared contracts, research-source module, or frontend.

---

## 1. Technology stack

| Concern | Choice |
| --- | --- |
| Language | Python 3.11+ |
| Web framework | FastAPI + Uvicorn |
| ORM / DB | SQLAlchemy 2.0 + SQLite |
| Validation | Pydantic v2 + pydantic-settings |
| PDF extraction | PyMuPDF (`fitz`) |
| Uploads | python-multipart |
| HTTP client | HTTPX |
| Testing | Pytest + HTTPX TestClient + jsonschema |
| AI engine | existing `backend/ai_engine` (MiniLM, BM25, RRF, LLM) |

---

## 2. Folder structure

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py            # FastAPI app, CORS, exception handlers, lifespan
│   ├── config.py          # env-driven settings + validation
│   ├── database.py        # engine, SessionLocal, Base, get_db, init_db
│   ├── models/            # SQLAlchemy models
│   │   ├── paper.py
│   │   └── page.py
│   ├── schemas/           # Pydantic request/response models
│   │   ├── paper.py
│   │   ├── upload.py
│   │   └── analysis.py
│   ├── routes/            # API endpoints
│   │   ├── health.py
│   │   ├── papers.py
│   │   └── analysis.py
│   └── services/          # business logic
│       ├── pdf_service.py
│       ├── paper_service.py
│       ├── search_service.py
│       ├── analysis_service.py
│       └── storage_service.py
├── tests/
│   ├── conftest.py
│   ├── test_papers.py
│   └── test_analysis.py
├── ai_engine/             # existing AI engine (do not modify)
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## 3. Prerequisites

- Python 3.11 or newer
- pip
- (Optional) OpenAI and/or Gemini credentials for provider-routed live analysis
- (Optional) Pre-downloaded MiniLM weights via `RESEARCHMIND_EMBEDDING_MODEL_PATH`

---

## 4. Local setup

Run all commands from the `backend/` directory so `ai_engine` imports resolve.

```bash
cd backend

# Create and activate a virtual environment
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

# Install dependencies (includes the AI engine requirements)
pip install -r requirements.txt

# Configure the environment
cp .env.example .env
# Then edit .env to configure the optional provider keys and routing policy
```

### Run the server

```bash
uvicorn app.main:app --reload --env-file .env
```

- App: <http://127.0.0.1:8000>
- Swagger UI: <http://127.0.0.1:8000/docs>
- OpenAPI JSON: <http://127.0.0.1:8000/openapi.json>

Tables are created automatically on startup; no manual schema step is required.

### Run tests

```bash
# Backend tests + existing AI engine tests (single command)
python -m pytest tests -v

# The AI engine tests can also be run on their own from the repository root:
python -m unittest discover -s backend/tests -p "test_ai_engine*.py" -v
```

Inference does not download MiniLM weights by default. Install weights with the
setup script and set `RESEARCHMIND_EMBEDDING_MODEL_PATH` to use local embeddings.
Tests mock the external providers and search adapter; two real-retrieval tests
are skipped unless `RESEARCHMIND_REAL_RETRIEVAL=1`.

---

## 5. Configuration

All settings come from environment variables (or `.env`). Credentials stay on the
server and are never returned to the frontend.

| Variable | Default | Purpose |
| --- | --- | --- |
| `RESEARCHMIND_LLM_API_KEY` | _(empty)_ | OpenAI API key |
| `RESEARCHMIND_LLM_MODEL` | _(empty)_ | OpenAI chat model id |
| `RESEARCHMIND_LLM_BASE_URL` | `https://api.openai.com/v1` | OpenAI-compatible HTTPS base URL |
| `GEMINI_API_KEY` | _(empty)_ | Google Gemini API key |
| `GEMINI_MODEL` | `gemini-4-hydrogen` | Gemini chat model id |
| `GEMINI_BASE_URL` | `https://generativelanguage.googleapis.com/v1beta/openai/` | Gemini OpenAI-compatible endpoint |
| `RESEARCHMIND_ANALYSIS_MODE` | `auto` | `auto` provider failover or `offline` local-only analysis |
| `RESEARCHMIND_ALLOW_EXTERNAL_LLM` | `true` | Allow OpenAI/Gemini calls |
| `RESEARCHMIND_PROVIDER_ORDER` | `openai,gemini,local,deterministic` | Provider priority |
| `RESEARCHMIND_ENABLE_LOCAL_MODELS` | `true` | Allow installed local embedding models |
| `RESEARCHMIND_ENABLE_DETERMINISTIC` | `true` | Enable the guaranteed no-network fallback |
| `RESEARCHMIND_ALLOW_MODEL_DOWNLOAD` | `false` | Explicit opt-in to download weights during inference |
| `RESEARCHMIND_PROVIDER_RETRIES` | `1` | Maximum retry count for transient provider errors |
| `RESEARCHMIND_ANALYSIS_TIMEOUT_SECONDS` | `300` | Overall analysis provider-call budget |
| `RESEARCHMIND_EMBEDDING_MODEL_PATH` | _(empty)_ | Local MiniLM weights path |
| `DATABASE_URL` | `sqlite:///./researchmind.db` | SQLAlchemy database URL |
| `CORS_ORIGINS` | `http://localhost:5173` | Comma-separated explicit origins |
| `MAX_UPLOAD_SIZE_MB` | `20` | Per-file upload limit |

Configuration is validated at startup (non-empty DB URL, positive upload limit,
no wildcard CORS). Missing provider credentials do not block startup; analysis
continues through the configured order and reaches deterministic NLP by default.
Set `mode: "offline"` in an analysis request to guarantee that external providers
are not called.

---

## 6. Database design

Persistent SQLite via SQLAlchemy. Two related tables:

**`papers`**
- `id` (PK, unique paper id), `title`, `authors` (JSON list), `year` (nullable),
  `abstract` (nullable), `source_url` (nullable), `content_status`
  (`full_text` | `metadata_only`), `original_filename`,
  `file_sha256` (unique, duplicate detection), `created_at`, `updated_at`.

**`paper_pages`**
- `id` (PK), `paper_id` (FK → `papers.id`, cascade delete), `page_number`
  (one-based), `text`. Unique constraint on `(paper_id, page_number)`.

Indexes on `file_sha256` and `paper_id`. Sessions are transactional with rollback
on failure. Records persist across restarts. Extracted page text is never exposed
through public metadata endpoints.

---

## 7. PDF upload workflow

1. Validate the `.pdf` extension, non-empty content, size limit, and `%PDF-`
   signature (content, not just MIME type).
2. Open with PyMuPDF; reject corrupted or password-protected files.
3. Extract available metadata conservatively (missing year/abstract/source URL are
   `null`; title falls back to the filename stem). Nothing is invented.
4. Extract text page by page, preserving one-based page numbers.
5. Compute the SHA-256 hash and detect duplicates.
6. Persist metadata and pages in a transaction.
7. Return per-file successes and errors (partial success).

A document with no extractable text is stored as `metadata_only`. Temporary files
are never written to disk; uploads are processed in memory.

---

## 8. Academic search integration

`GET /api/papers/search` calls the research-data adapter
`research_sources.search_papers(query, limit)` through [OpenAlex](https://help.openalex.org/api/authentication/)
and [arXiv](https://info.arxiv.org/help/api/user-manual.html). Set
`RESEARCHMIND_SEARCH_SOURCE` to `openalex` or `arxiv` to select one source.
The default `auto` uses OpenAlex first and fills remaining slots from arXiv.
Results are deduplicated by DOI or normalized title and marked `metadata_only`.
An optional server-side `OPENALEX_API_KEY` increases the OpenAlex request allowance.
When every selected source fails, the API returns HTTP 503.
For arXiv queries use one server worker unless all workers share a rate limiter.

---

## 9. AI engine integration

`POST /api/analysis/run` rebuilds normalized `PaperRecord` dictionaries from
SQLite (preserving page numbers) and calls the shared provider-routed analysis
engine. It tries OpenAI, Gemini, available local models, and deterministic NLP
per stage, so later-stage failures do not repeat completed and validated work.
Engine output includes provider attribution and verified evidence. The route is
synchronous so model/provider calls run in FastAPI's threadpool. Error mapping:

| Condition | HTTP |
| --- | --- |
| Missing paper | 404 |
| Metadata-only / no full text | 422 |
| `InvalidPaperInput` | 422 |
| `ModelUnavailable` / `ProviderResponseError` | 503 |

Invalid inputs remain HTTP 422. Provider errors are logged without credentials or
document contents; deterministic analysis is the default final fallback.

---

## 10. API endpoints

All routes are prefixed with `/api`. Errors use `{"detail": "..."}`.

### `GET /api/health`
```json
{ "status": "ok" }
```

### `GET /api/papers/search?q=machine%20learning&limit=10`
```json
{ "papers": [ { "paper_id": "P003", "title": "...", "authors": [], "year": null,
  "abstract": null, "source_url": null, "content_status": "metadata_only" } ] }
```

### `POST /api/papers/upload` (multipart field `files`, repeated)
```json
{ "papers": [ /* PaperMetadata */ ], "errors": [ { "filename": "bad.pdf",
  "detail": "File is corrupted or not a readable PDF." } ] }
```

### `GET /api/papers`
```json
{ "papers": [ /* PaperMetadata */ ] }
```

### `GET /api/papers/{id}`
Returns one `PaperMetadata`, or 404.

### `POST /api/analysis/run`
Request:
```json
{ "paper_ids": ["P001", "P002"], "topic": "crop disease" }
```
Response:
```json
{
  "paper_ids": ["P001", "P002"],
  "summaries": [
    { "paper_id": "P001", "summary": "...", "methodology": [], "datasets": [],
      "findings": [], "limitations": [] }
  ],
  "gaps": [
    { "type": "dataset", "description": "...", "recommendation": "...",
      "evidence": [ { "paper_id": "P001", "page": 2, "quote": "..." } ] }
  ],
  "warnings": []
}
```

---

## 11. Example cURL requests

```bash
# Health
curl http://127.0.0.1:8000/api/health

# Search
curl "http://127.0.0.1:8000/api/papers/search?q=crop%20disease&limit=10"

# Upload one or more PDFs
curl -X POST http://127.0.0.1:8000/api/papers/upload \
  -F "files=@paper1.pdf" -F "files=@paper2.pdf"

# List saved papers
curl http://127.0.0.1:8000/api/papers

# Get one paper
curl http://127.0.0.1:8000/api/papers/<paper_id>

# Run analysis
curl -X POST http://127.0.0.1:8000/api/analysis/run \
  -H "Content-Type: application/json" \
  -d '{"paper_ids":["<id1>","<id2>"],"topic":"crop disease"}'
```

---

## 12. Error handling & security

Centralized handlers normalize HTTP, validation, and unexpected errors to
`{"detail": "..."}`. Messages never expose API keys, DB credentials, filesystem
paths, stack traces, or provider internals. Failed operations never return 200.
Uploads are size-limited, content-validated, and processed without temp files or
path traversal risk.

---

## 13. CORS & frontend integration

CORS is configured from `CORS_ORIGINS` (default `http://localhost:5173` for Vite).
Credentials are allowed only with explicit origins (no wildcard). The React app
should point `VITE_API_BASE_URL` at `http://localhost:8000` (see the frontend
`.env.example`). All six endpoints are reachable from the frontend; JSON and
multipart requests both work.

---

## 14. Testing

`tests/` uses isolated temporary SQLite databases (never the production DB) and
mocks the LLM and search adapter at the integration boundary. Tests cover health,
upload success/failure/partial success, duplicates, metadata-only handling, page
number preservation, persistence, retrieval/404, search validation and 503,
analysis validation and error mapping, and validate responses against
`contracts/schemas.json`. The existing AI engine tests are preserved and run
alongside.

---

## 15. Common installation errors

- **`ModuleNotFoundError: ai_engine`** — run commands from `backend/`.
- **`ModuleNotFoundError: fitz`** — install `PyMuPDF` (`pip install -r requirements.txt`).
- **LLM 503 at analysis** — set `RESEARCHMIND_LLM_API_KEY` and `RESEARCHMIND_LLM_MODEL`.
- **CORS errors in the browser** — ensure the frontend origin is in `CORS_ORIGINS`.
- **First analysis is slow** — MiniLM weights download on first use; set
  `RESEARCHMIND_EMBEDDING_MODEL_PATH` to a local copy to avoid the download.

---

## 16. Production deployment considerations

- Run behind a production ASGI server (e.g. `uvicorn` / `gunicorn` with workers).
- Provide secrets via the environment/secret manager, never in Git.
- Use a persistent volume for the SQLite file, or migrate `DATABASE_URL` to a
  server database (the configuration is DB-agnostic).
- Restrict CORS to the deployed frontend origin(s).
- Set `RESEARCHMIND_EMBEDDING_MODEL_PATH` to pre-downloaded weights.
- Add rate limiting and request size limits at the reverse proxy.
