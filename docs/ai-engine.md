# AI analysis engine

The engine accepts normalized full-text records through `analyze(papers, topic)`
and returns the [Analysis contract](../contracts/README.md). It preserves the
shared retrieval, citation-validation, and report pipeline across providers.

## Provider routing

In `auto` mode, each analysis stage tries providers in configured order:

1. OpenAI, using the existing `RESEARCHMIND_LLM_*` credentials.
2. Google Gemini, using the separate `GEMINI_*` credentials.
3. A local NLP pipeline when an approved MiniLM model is installed.
4. The deterministic NLP engine, which requires no API key, model download, or
   network connection.

Provider failover happens separately for paper extraction, research-gap
generation, and evidence review. A provider that fails a stage is skipped for
the remainder of that analysis. Completed, validated stages are retained rather
than repeated. Structured JSON or evidence-validation failures get one bounded
correction request before moving to the next provider. Transient errors use
bounded exponential backoff; permanent authentication and quota errors are not
repeated. Provider cooldowns are process-local. Logs include provider, stage,
failure category, validation result, and elapsed time, but never credentials or
paper text.

The Gemini adapter uses Google's official [OpenAI-compatible Chat Completions
endpoint](https://ai.google.dev/gemini-api/docs/openai) and JSON response mode.
Google's current [model list](https://ai.google.dev/gemini-api/docs/models)
includes `gemini-4-hydrogen`, and its compatibility guide demonstrates structured
chat output. Model and endpoint remain configurable. The Gemini key is never
copied into OpenAI configuration.

If the evidence-review stage cannot be completed, unsupported candidates are
withheld. Citation quotes must match both the retrieved passage and original
PDF page (whitespace normalized). Deterministic review accepts only conservative
gaps backed by explicit limitation evidence in each cited paper.

## Retrieval and evidence

1. Split each PDF page into 350-word chunks with up to 60 words of overlap,
   retaining paper IDs and original PDF page numbers.
2. When local MiniLM weights are available, embed passages and rank with cosine
   similarity, BM25, and reciprocal-rank fusion. Otherwise, rank locally with
   BM25; inference never downloads weights unless explicitly enabled.
3. Extract summaries, objectives, methodology, datasets, algorithms, performance
   metrics, findings, limitations, and future work from retrieved passages.
4. Validate every claim's page-level quote against the source paper. Invalid
   claims are retried through the next provider and are not returned as facts.
5. Compare multiple papers, validate gap citations, and review whether evidence
   supports each gap's scope. Gaps identify whether they are author-stated or
   inferred hypotheses scoped to the selected papers.

The deterministic engine uses extractive sentences and explicit pattern-based
field classification. It proposes a gap only when each selected paper provides
an explicit limitation passage; otherwise it returns no gap and a warning.
This intentionally favors missing a possible gap over inventing one.

## Configuration

Use Python 3.11 and run commands from the repository root in an active virtual
environment.

```sh
python -m pip install -r backend/requirements.txt
python -m pytest backend/tests -q
```

Set these variables on the backend only. `backend/.env.example` contains safe
placeholders.

| Variable | Default | Purpose |
| --- | --- | --- |
| `RESEARCHMIND_LLM_API_KEY` | empty | OpenAI credential |
| `RESEARCHMIND_LLM_MODEL` | empty | OpenAI-compatible chat model |
| `RESEARCHMIND_LLM_BASE_URL` | `https://api.openai.com/v1` | OpenAI endpoint |
| `GEMINI_API_KEY` | empty | Gemini credential, independent of OpenAI |
| `GEMINI_MODEL` | `gemini-4-hydrogen` | Gemini model |
| `GEMINI_BASE_URL` | `https://generativelanguage.googleapis.com/v1beta/openai/` | Gemini compatibility endpoint |
| `RESEARCHMIND_ANALYSIS_MODE` | `auto` | `auto` or `offline` |
| `RESEARCHMIND_ALLOW_EXTERNAL_LLM` | `true` | Allow OpenAI/Gemini calls |
| `RESEARCHMIND_PROVIDER_ORDER` | `openai,gemini,local,deterministic` | Per-stage priority |
| `RESEARCHMIND_ENABLE_LOCAL_MODELS` | `true` | Allow local MiniLM-assisted retrieval |
| `RESEARCHMIND_ENABLE_DETERMINISTIC` | `true` | Enable the guaranteed fallback |
| `RESEARCHMIND_ALLOW_MODEL_DOWNLOAD` | `false` | Allow downloads during inference |
| `RESEARCHMIND_PROVIDER_RETRIES` | `1` | Retries for transient provider errors (0–3) |
| `RESEARCHMIND_PROVIDER_BACKOFF_SECONDS` | `0.25` | Exponential retry base |
| `RESEARCHMIND_PROVIDER_COOLDOWN_SECONDS` | `60` | Provider cooldown after failures |
| `RESEARCHMIND_ANALYSIS_TIMEOUT_SECONDS` | `300` | Overall provider-call deadline |
| `RESEARCHMIND_EMBEDDING_MODEL_PATH` | empty | Path to predownloaded MiniLM weights |

Use request mode `offline` to guarantee zero external LLM requests. The local
model remains optional. To download approved MiniLM weights ahead of deployment:

```sh
python backend/scripts/setup_local_models.py --target backend/models/all-MiniLM-L6-v2
```

Set `RESEARCHMIND_EMBEDDING_MODEL_PATH` to that directory. After setup, model
inference uses local weights; no production analysis downloads are needed.

```python
import json
from pathlib import Path

from backend.ai_engine import analyze

fixture = json.loads(Path("contracts/fixtures.json").read_text(encoding="utf-8"))
analysis = analyze(fixture["paper_records"], fixture["analysis_request"]["topic"])
print(json.dumps(analysis, indent=2))
```

Responses include `providers_used` for truthful attribution. More than one
provider contributing to a report should be presented as hybrid analysis.
Unsupported claims and citations are omitted; deterministic mode returns
structured summaries and evidence-backed gaps when the text supports them.
