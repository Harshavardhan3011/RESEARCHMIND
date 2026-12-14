<h1 align="center">RESEARCHMIND</h1>
<p align="center"><strong>Discover Research. Connect Evidence. Uncover Opportunities.</strong></p>
<p align="center">🔬 AI Research-Gap Discovery Engine · Academic Mini Project</p>

<p align="center">
  <img alt="Status: Integrated release" src="https://img.shields.io/badge/status-integrated%20release-8250df">
  <img alt="Python 3.11" src="https://img.shields.io/badge/Python-3.11-3776AB?logo=python&amp;logoColor=white">
  <img alt="React" src="https://img.shields.io/badge/React-frontend-087EA4?logo=react&amp;logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-backend-007D71?logo=fastapi&amp;logoColor=white">
  <img alt="SQLite" src="https://img.shields.io/badge/SQLite-database-003B57?logo=sqlite&amp;logoColor=white">
</p>

## Overview

RESEARCHMIND is an AI-powered research-gap discovery engine for students, researchers, and academic professionals. It helps them discover, analyze, and compare scientific papers, then explore research opportunities grounded in evidence from the selected literature.

The project combines academic paper discovery, structured information extraction, semantic search, hybrid retrieval, and retrieval-augmented generation (RAG). Analysis tries OpenAI, Google Gemini, available local models, and deterministic NLP in order. Citation checks trace supporting quotes to the cited PDF pages, and a separate review assesses whether the passages support each proposed gap. The application remains useful without external API keys.

## Problem and approach

Literature reviews take time, especially when the number of papers grows. Methods, datasets, findings, and limitations can be difficult to compare across studies. Identifying open questions and checking AI-generated claims both require careful reading of the original evidence.

RESEARCHMIND brings academic search, PDF analysis, structured comparison, and evidence review into one workspace. Researchers can use it to organize the literature, surface disagreements or limitations, and decide which opportunities merit further investigation. Scientific judgment and the final interpretation remain with the researcher.

## Core capabilities

| Area | Workspace behavior |
| --- | --- |
| **Discover and collect** | Find academic papers, follow source links, upload multiple research PDFs, and select saved full-text papers in an interactive workspace. |
| **Extract and summarize** | Extract objectives, methods, algorithms, datasets, results, metrics, findings, limitations, and future work with page-level evidence. |
| **Compare studies** | Review extracted fields side by side in a cross-paper comparison matrix. |
| **Identify and verify gaps** | Surface evidence-backed research-gap hypotheses with page-level citations and recommended research directions. |
| **Report findings** | Print a research intelligence report with summaries, recommendations, source evidence, and analysis warnings. |

## Research-gap categories

| Category | What it captures |
| --- | --- |
| **Methodology** | Underexplored methods, missing baselines, inconsistent protocols, or weaknesses in experimental design. |
| **Dataset** | Gaps in coverage, diversity, representativeness, annotation, or availability of evaluation data. |
| **Performance** | Unresolved differences in accuracy, robustness, generalization, or efficiency under relevant conditions. |
| **Implementation** | Open questions about reproducibility, deployment, scalability, or practical adoption. |

Each gap is a **hypothesis scoped to the selected literature**. Establishing global novelty requires a broader search and domain review.

## System architecture

The app routes discovery, paper management, and analysis through a shared API. The engine receives selected full-text records and returns summaries, gap hypotheses, citations, and warnings.

```mermaid
flowchart TB
    Researcher["Researcher"] --> Frontend["Research workspace · React"]
    Frontend -->|"Search, upload, analyze"| API["FastAPI backend"]
    API --> Discovery["Academic research-source integration"]
    API --> PDF["PDF processing and text extraction"]
    PDF --> Papers["Paper management · SQLite"]
    API --> Papers
    API -->|"Selected full-text records"| Chunk

    subgraph Engine["AI research analysis engine"]
        direction TB
        Chunk["Text chunking"] --> Embed["Semantic embeddings"]
        Embed --> Retrieve["Hybrid retrieval · Dense and BM25"]
        Retrieve --> Extract["Provider-routed extraction"]
        Extract --> Compare["Cross-paper analysis"]
        Compare --> Generate["Research-gap generation"]
        Generate --> Verify["Evidence and citation verification"]
    end

    Retrieve -->|"Provider unavailable"| Local["Local ML / deterministic NLP"]
    Local --> Extract

    Verify -->|"Structured analysis"| API
    API -->|"Summaries, gaps, citations, warnings"| Frontend
```

## Technology stack

| Layer | Technologies and techniques |
| --- | --- |
| **Frontend** | React, Vite, TypeScript, Tailwind CSS, shadcn/ui-style components, React Router, TanStack Query, Zustand, Axios |
| **Backend** | Python 3.11, FastAPI, SQLAlchemy, Pydantic, PyMuPDF |
| **Database** | SQLite |
| **AI and retrieval** | Natural language processing (NLP), Sentence Transformers, NumPy, semantic embeddings, BM25, hybrid retrieval, RAG, configurable large language models |
| **Primary academic sources** | OpenAlex discovery with an arXiv fallback |
| **Optional academic sources** | Semantic Scholar and Crossref, candidates for future integration |
| **Development and testing** | Git, GitHub, Python `unittest`, Vitest, and Pytest coverage for backend services |

## Research workflow

Discovery returns metadata such as titles, authors, and source links. Analysis requires a saved paper with extractable full text. A single eligible paper can be summarized. Comparison and gap discovery require at least two.

```mermaid
flowchart TB
    Topic["Define a research topic"] --> Search["Discover academic papers"]
    Search --> Metadata["Review metadata and open sources"]
    Metadata --> Upload["Upload research PDFs"]
    Topic -->|"Already have PDFs"| Upload
    Upload --> Extract["Extract text and preserve page numbers"]
    Extract --> Select["Select saved papers with full text"]
    Select --> Analyze["Run AI analysis"]
    Analyze -->|"Two or more papers"| Compare["Compare study findings"]
    Compare --> Gap["Identify candidate research gaps"]
    Gap --> Verify["Verify quotes and supporting evidence"]
    Verify --> Report["Research intelligence report"]
    Analyze -->|"One paper"| Report
```

## Repository structure

The integrated application and research assets are organized as follows.

```text
RESEARCHMIND/
├── frontend/                 # React research workspace
├── backend/
│   ├── app/                  # FastAPI application
│   ├── ai_engine/            # Analysis engine and retrieval
│   ├── research_sources/     # Academic source adapters
│   └── tests/                # Backend tests
├── contracts/                # Shared API schemas and fixtures
├── research/                 # Research and evaluation materials
│   ├── dataset/
│   ├── ground_truth/
│   ├── evaluation/
│   └── documentation/
├── docs/                     # AI engine guide
└── README.md                 # Project overview
```

See the [AI engine guide](docs/ai-engine.md), [shared API contract](contracts/README.md), and [frontend guide](frontend/README.md).

## Team

| Member | Responsibilities |
| --- | --- |
| **Harsha Vardhan** | Project leadership, AI/ML development, system integration, frontend development, and UI/UX design |
| **Kishan** | Backend development, database, and API integration |
| **Spoorthi** | Research data integration, AI evaluation, quality assurance, and documentation |

## Development branches

| Branch | Purpose |
| --- | --- |
| [`main`](https://github.com/Harshavardhan3011/RESEARCHMIND/tree/main) | Stable project branch |
| [`develop`](https://github.com/Harshavardhan3011/RESEARCHMIND/tree/develop) | Integration branch |
| [`feature/ai-engine`](https://github.com/Harshavardhan3011/RESEARCHMIND/tree/feature/ai-engine) | AI/ML development |
| [`feature/backend`](https://github.com/Harshavardhan3011/RESEARCHMIND/tree/feature/backend) | Backend development |
| [`feature/frontend`](https://github.com/Harshavardhan3011/RESEARCHMIND/tree/feature/frontend) | Frontend development |
| [`feature/research-data`](https://github.com/Harshavardhan3011/RESEARCHMIND/tree/feature/research-data) | Research-source integration and evaluation |

## Evaluation

See the [research and QA report](research/documentation/research-report.md) for measured retrieval results and the [demo slides](research/documentation/researchmind-demo.pptx) for the walkthrough. The remaining live-provider evaluation uses the measures below.

| Metric | Planned measurement |
| --- | --- |
| **Extraction precision and recall** | Compare extracted methods, datasets, findings, and limitations with manually annotated references. |
| **Citation accuracy** | Check paper IDs, PDF pages, quote text, and whether the passage supports the claim. |
| **Research-gap relevance** | Have reviewers assess topic fit, evidence support, and usefulness as a research direction. |
| **Retrieval precision** | Track page and exact-quote hit rates in the top retrieved passages for annotated questions. |
| **Unsupported claim rate** | Count claims lacking adequate evidence as a share of the reviewed claims. |
| **Metadata accuracy** | Check titles, authors, years, and source identifiers against reference records. |
| **Response time** | Measure elapsed time for search and analysis on representative requests and document the test conditions. |

## Release status

- Integrated the AI engine, backend, frontend, and annotated research corpus.
- Verified the browser workspace against the real local API using mocked LLM responses.
- Verified live OpenAlex discovery and the arXiv fallback. arXiv timed out on earlier attempts and returned ten usable records on the successful retry.
- The fixture demo covers the interface. Live LLM answer and gap quality require a configured provider and a separate evaluation.

## Future scope

- Help researchers with citation-aware knowledge graphs, an AI research assistant and chat, and automated literature reviews.
- Improve discovery and reporting with advanced paper ranking, expanded academic database integration, and citation exports.
- Support personalized workspaces and collaborative research environments.

## Run the integrated app locally

1. Follow the [backend setup](backend/README.md#4-local-setup) and start the API from `backend/` on port 8000. OpenAI and Gemini keys are optional; automatic provider failover uses whichever are configured and falls back to local or deterministic analysis.
2. Follow the [frontend setup](frontend/README.md#local-development) and open `http://localhost:5173`. The default frontend connects to the running API.
3. Search OpenAlex and arXiv, upload full-text PDFs, select the saved papers, and start analysis. Search results contain discovery metadata. Upload PDFs to make their full text eligible for analysis.

## Hosted demo

The Docker image serves the React workspace and FastAPI on the same origin. The public
demo uses the existing labeled sample studies and comparison fixtures. Its API serves
health and academic metadata search, with upload and analysis writes disabled.

Build that variant with `--build-arg RESEARCHMIND_PUBLIC_DEMO=1`.
The default Docker build supports the normal upload and analysis workflow. On Render,
set `RESEARCHMIND_SITE_PASSWORD` in the service's Environment settings to a unique
password of at least 16 characters. Open the HTTPS URL and sign in with username
`researchmind`. Until a password is configured, the hosted workspace and all of its
data routes are closed, while `/api/health` stays available for service checks.
The public fixture demo continues to work without a password.

Keep the API key in the service's server-side environment and set `DATABASE_URL` to
persistent storage if the paper library needs to survive restarts. The protected
submission workspace uses one password and one shared library for its reviewers.
