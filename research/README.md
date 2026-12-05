# Research data and quality assurance

The benchmark covers image-based crop disease recognition. It includes ten version-pinned public papers, five with page-level reference annotations. The manifest keeps author names, source URLs, page counts, and SHA-256 checksums. Source PDFs stay outside Git.

| File | Purpose |
| --- | --- |
| [Corpus catalog](dataset/catalog.json) | Ten public preprints with provenance and pinned PDFs |
| [Reference annotations](ground_truth/annotations.json) | Questions, expected answers, and short cited excerpts |
| [Retrieval evaluation](evaluation/run.py) | Verify source PDFs and run the actual hybrid retriever |
| [Measured results](evaluation/retrieval-results.json) | Split metrics and per-question retrieval outcomes |
| [Research and QA report](documentation/research-report.md) | Literature synthesis, methods, results, and limitations |
| [Project demo presentation](documentation/researchmind-demo.pptx) | Editable slides for the team demonstration |

## Reproduce the evaluation

From the repository root, install the backend dependencies. Download the pinned PDFs into an external local directory on the first run. Omitting `--download` uses an existing corpus.

```sh
python -m pip install -r backend/requirements.txt
python -m research.evaluation.run --pdf-dir ../researchmind-pdfs --download
python -m research.evaluation.run --pdf-dir ../researchmind-pdfs --output research/evaluation/retrieval-results.json
```

The project loads MiniLM on first use. Set `RESEARCHMIND_EMBEDDING_MODEL_PATH` to a local model directory for offline evaluation. The PDF directory can also be used to upload the annotated papers from the browser. During the demo, use RM01, RM02, RM04 and RM09 to compare controlled imagery, real-world datasets, segmentation, and domain shift.

## Source verification

Run the API from `backend/` with `RESEARCHMIND_SEARCH_SOURCE=auto`, `openalex`, or `arxiv` in its environment. Call `GET /api/papers/search?q=crop%20disease&limit=5`. Check that titles and source URLs are returned and every record has `content_status=metadata_only`. If a provider is unavailable, the API can use the other provider in auto mode. A single-provider configuration reports a failure as HTTP 503.

In the tested environment, OpenAlex returned live results. The arXiv metadata API timed out initially. A later live check returned ten usable records. All ten pinned PDF and abstract URLs were accessible. The arXiv adapter, parser, fallback, and result deduplication have mocked tests.
