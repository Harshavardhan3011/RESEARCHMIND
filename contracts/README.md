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

Set `AnalysisRequest.mode` to `offline` to use keyword-ranked PDF excerpts without an AI provider. The default `auto` uses AI synthesis when available and returns an evidence report if synthesis fails. An evidence report has `mode: "offline"`, includes `evidence_excerpts` with source page numbers, and contains no generated gaps.

Errors use HTTP 400, 404, 422, or 503 and an object with a human-readable string `detail`.
