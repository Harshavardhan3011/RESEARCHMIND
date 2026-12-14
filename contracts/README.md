# RESEARCHMIND API contract

All routes use the `/api` prefix. The examples in [fixtures.json](fixtures.json) use invented papers for development. The [JSON Schema](schemas.json) defines the shared record and response shapes in `$defs`.

| Method and path | Input | Success body |
| --- | --- | --- |
| `GET /api/health` | | `{"status":"ok"}` |
| `GET /api/papers/search` | `q` and optional `limit` (default 10) | `{"papers": PaperMetadata[]}` |
| `POST /api/papers/upload` | Multipart field `files`, repeated for multiple PDFs | `{"papers": PaperMetadata[], "errors": []}` |
| `GET /api/papers` | | `{"papers": PaperMetadata[]}` |
| `GET /api/papers/{id}` | Saved paper ID | `PaperMetadata` |
| `POST /api/analysis/run` | `{"paper_ids":["P001","P002"],"topic":"crop disease"}` | `Analysis` |

Only saved papers with extractable full text can be analyzed. Search results are metadata-only. The internal `PaperRecord` includes `pages`, while public `PaperMetadata` omits them. The comparison table uses the analysis summary fields for each selected paper.

Gap suggestions are research hypotheses within the analyzed set. Evidence page numbers are one-based PDF pages. Verbatim quotes can differ from extracted text only in whitespace. Empty arrays and warnings represent unavailable information.

Set `AnalysisRequest.mode` to `offline` to disable external providers and use local or deterministic analysis. The default `auto` tries configured providers in order, then local ML and deterministic analysis. `providers_used` reports the providers that contributed; multiple providers are shown as hybrid analysis. Summaries may include objectives, algorithms, performance metrics, future work, and page-level evidence. Each research-gap hypothesis identifies whether its basis is author-stated or inferred. An offline response has `mode: "offline"` and includes evidence page numbers.

Errors use HTTP 400, 404, 422, or 503 and an object with a human-readable string `detail`.
