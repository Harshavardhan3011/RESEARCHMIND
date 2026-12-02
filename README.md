<h1 align="center">RESEARCHMIND</h1>
<p align="center"><strong>Discover Research. Connect Evidence. Uncover Opportunities.</strong></p>
<p align="center">🔬 AI Research-Gap Discovery Engine · Academic Mini Project</p>

<p align="center">
  <img alt="Status: Active development" src="https://img.shields.io/badge/status-active%20development-8250df">
  <img alt="Python 3.11" src="https://img.shields.io/badge/Python-3.11-3776AB?logo=python&amp;logoColor=white">
  <img alt="React" src="https://img.shields.io/badge/React-frontend-087EA4?logo=react&amp;logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-planned%20backend-007D71?logo=fastapi&amp;logoColor=white">
  <img alt="SQLite" src="https://img.shields.io/badge/SQLite-planned%20database-003B57?logo=sqlite&amp;logoColor=white">
</p>

## Overview

RESEARCHMIND is an AI-powered research-gap discovery engine for students, researchers, and academic professionals. It helps them discover, analyze, and compare scientific papers, then explore research opportunities grounded in evidence from the selected literature.

The project combines academic paper discovery, structured information extraction, semantic search, hybrid retrieval, and retrieval-augmented generation (RAG). A language model extracts study details and proposes candidate gaps. Citation checks trace supporting quotes to the cited PDF pages, and a separate review assesses whether the passages support each proposed gap.

## Problem and approach

Literature reviews take time, especially when the number of papers grows. Methods, datasets, findings, and limitations can be difficult to compare across studies. Identifying open questions and checking AI-generated claims both require careful reading of the original evidence.

RESEARCHMIND brings academic search, PDF analysis, structured comparison, and evidence review into one workspace. Researchers can use it to organize the literature, surface disagreements or limitations, and decide which opportunities merit further investigation. Scientific judgment and the final interpretation remain with the researcher.

## Core capabilities under development

| Area | Planned experience |
| --- | --- |
| **Discover and collect** | Find academic papers, follow source links, upload multiple research PDFs, and select saved full-text papers in an interactive workspace. |
| **Extract and summarize** | Produce AI-assisted paper summaries and extract methods, datasets, findings, and limitations. |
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

The target architecture routes discovery, paper management, and analysis through a shared API. The engine receives selected full-text records and returns summaries, gap hypotheses, citations, and warnings.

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
        Retrieve --> Extract["LLM-based information extraction"]
        Extract --> Compare["Cross-paper analysis"]
        Compare --> Generate["Research-gap generation"]
        Generate --> Verify["Evidence and citation verification"]
    end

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
| **Primary academic sources** | OpenAlex and arXiv, planned for the initial integration |
| **Optional academic sources** | Semantic Scholar and Crossref, candidates for future integration |
| **Development and testing** | Git, GitHub, Python `unittest`, Vitest, and planned Pytest coverage for backend services |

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

The tree shows the target layout. The annotations record what’s currently present in the remote branches.

```text
RESEARCHMIND/
├── frontend/                 # On feature/frontend
├── backend/
│   ├── app/                  # Planned FastAPI application
│   ├── ai_engine/            # On develop
│   ├── research_sources/     # Planned academic source adapters
│   └── tests/                # AI engine tests on develop
├── contracts/                # Shared API schemas and fixtures on develop
├── research/                 # Planned research and evaluation materials
│   ├── dataset/
│   ├── ground_truth/
│   ├── evaluation/
│   └── documentation/
├── docs/                     # AI engine guide on develop
└── README.md                 # This overview on main
```

See the [AI engine guide](https://github.com/Harshavardhan3011/RESEARCHMIND/blob/develop/docs/ai-engine.md), [shared API contract](https://github.com/Harshavardhan3011/RESEARCHMIND/blob/develop/contracts/README.md), and [frontend guide](https://github.com/Harshavardhan3011/RESEARCHMIND/blob/feature/frontend/frontend/README.md) for the current development interfaces.

## Team

| Member | Responsibilities |
| --- | --- |
| **Harsha Vardhan** | Project leadership, AI/ML development, and system integration |
| **Kishan** | Backend development, database, and API integration |
| **Prakrathi** | Frontend development and UI/UX design |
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

## Evaluation plan

Evaluation will use an annotated paper set and a separate test set. The team will record the source evidence, judged cases, and runtime conditions used for each measure.

| Metric | Planned measurement |
| --- | --- |
| **Extraction precision and recall** | Compare extracted methods, datasets, findings, and limitations with manually annotated references. |
| **Citation accuracy** | Check paper IDs, PDF pages, quote text, and whether the passage supports the claim. |
| **Research-gap relevance** | Have reviewers assess topic fit, evidence support, and usefulness as a research direction. |
| **Retrieval precision** | Measure the proportion of relevant passages among the top retrieved passages for each annotated query. |
| **Unsupported claim rate** | Count claims lacking adequate evidence as a share of the reviewed claims. |
| **Metadata accuracy** | Check titles, authors, years, and source identifiers against reference records. |
| **Response time** | Measure elapsed time for search and analysis on representative requests and document the test conditions. |

## Roadmap

- [x] Project planning and architecture.
- [x] Shared API contracts and fixtures on `develop`.
- [x] Core AI engine implementation and fixture tests on `develop`.
- [ ] Backend development.
- [ ] Frontend development and live API validation. The main screens and fixture workflow are on `feature/frontend`.
- [ ] Academic research-source integration.
- [ ] Research dataset preparation.
- [ ] AI evaluation on annotated papers, including live-provider validation.
- [ ] System integration.
- [ ] End-to-end testing against the live backend.
- [ ] Final documentation.
- [ ] Deployment.

## Future scope

- Help researchers with citation-aware knowledge graphs, an AI research assistant and chat, and automated literature reviews.
- Improve discovery and reporting with advanced paper ranking, expanded academic database integration, and citation exports.
- Support personalized workspaces and collaborative research environments.

## Development status

**RESEARCHMIND is in active development.** After project completion, this overview will expand to include application screenshots, a live deployment URL, complete installation instructions, API documentation, measured evaluation results, a demonstration video, and the final project report.
