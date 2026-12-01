# AI analysis engine

The engine accepts normalized full-text records through `analyze(papers, topic)` and returns the [Analysis contract](../contracts/README.md). The comparison fields come from each paper's summary.

1. Split each PDF page into 350-word chunks with up to 60 words of overlap. Keep paper IDs and original PDF page numbers.
2. Embed passages with [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2). Pool token windows for long passages and rank them with normalized NumPy cosine similarity using the topic, methods and data, findings, and limitations.
3. Ask the configured LLM to extract structured summaries from each paper's top passages and compare those summaries to propose hypotheses for the selected set.
4. Check citations against both the supplied passage and the original PDF page, with whitespace normalized. Discard an entire gap when any of its citations fails validation. A matched quote establishes that the words appear on the page. Human review can assess whether it supports the interpretation.

## Local setup

Use Python 3.11 and run these commands from the repository root in an active virtual environment.

```sh
python -m pip install -r backend/ai_engine/requirements.txt
python -m unittest discover -s backend/tests -p "test_ai_engine*.py" -v
```

The first real retrieval downloads the MiniLM weights. Set `RESEARCHMIND_EMBEDDING_MODEL_PATH` to a local model directory to use predownloaded weights. Run the real retrieval test with `RESEARCHMIND_REAL_RETRIEVAL=1`. The LLM is mocked in the fixture tests.

Set these server-side environment variables for live analysis.

| Variable | Value |
| --- | --- |
| `RESEARCHMIND_LLM_API_KEY` | API key for the configured provider |
| `RESEARCHMIND_LLM_MODEL` | Model identifier with Chat Completions JSON object support |
| `RESEARCHMIND_LLM_BASE_URL` | OpenAI-compatible HTTPS API base URL. Defaults to `https://api.openai.com/v1`. |

The configured provider receives retrieved text excerpts and the topic. Keep credentials out of Git and browser code.

```python
import json
from pathlib import Path

from backend.ai_engine import analyze

fixture = json.loads(Path("contracts/fixtures.json").read_text(encoding="utf-8"))
analysis = analyze(fixture["paper_records"], fixture["analysis_request"]["topic"])
print(json.dumps(analysis, indent=2))
```

When running FastAPI from `backend/`, import `analyze` and its exception classes from `ai_engine`. Since model inference and provider calls are synchronous, call the function in a synchronous route or FastAPI's thread pool. Integrate `backend/ai_engine/requirements.txt` with the backend requirements when wiring the route. Suggested API mappings are 422 for `InvalidPaperInput` and 503 for `ModelUnavailable` or `ProviderResponseError`.

A single paper returns a summary and a warning that comparison needs at least two. Unsupported claims are omitted. A provider failure raises an error for the caller to present.
