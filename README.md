# RESEARCHMIND

RESEARCHMIND analyzes selected full-text research papers, compares methods, datasets, findings and limitations, and proposes research-gap hypotheses with source quotes and PDF page numbers.

The [shared API contract and example records](contracts/README.md) define the interfaces for the backend and frontend. The [AI engine guide](docs/ai-engine.md) covers local setup, testing, and the Python entry point.

The [research data and QA pack](research/README.md) includes the source corpus, reference annotations, measured retrieval outcomes, and demo presentation.

## Run the integrated app locally

1. Follow the [backend setup](backend/README.md#4-local-setup) and start the API from `backend/` on port 8000. Add a server-side LLM key and model in the ignored `.env` file to enable live analysis.
2. Follow the [frontend setup](frontend/README.md#local-development) and open `http://localhost:5173`. The default frontend connects to the running API.
3. Search OpenAlex and arXiv, upload full-text PDFs, select the saved papers, and start analysis. Search results contain discovery metadata. Upload PDFs to make their full text eligible for analysis.

## Hosted demo

The Docker image serves the React workspace and FastAPI on the same origin. The public
demo uses the existing labeled sample studies and comparison fixtures. Its API serves
health and academic metadata search, with upload and analysis writes disabled.

Build that variant with `--build-arg VITE_API_MODE=mock --build-arg RESEARCHMIND_PUBLIC_DEMO=1`.
The default Docker build supports the normal upload and analysis workflow. Run it in a
trusted workspace with the server-side LLM settings from the backend guide and set
`DATABASE_URL` to persistent storage if the paper library needs to survive restarts.
The current workspace has a shared library and does not provide account isolation.
