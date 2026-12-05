# RESEARCHMIND research and QA report

**Study question** How well does the project retrieve page-level evidence about image-based crop disease recognition?

**Scope** Ten public papers published as arXiv preprints between 2016 and 2026, with five annotated for this study. The corpus contains paper PDFs for literature analysis. The underlying image collections are outside this benchmark.

## Project workflow

The React workspace sends discovery, upload, and analysis requests to FastAPI. OpenAlex and arXiv supply discovery metadata. PyMuPDF extracts uploaded text by page and SQLite stores the resulting records. The analysis engine uses overlapping page chunks, MiniLM embeddings, and BM25 ranking with reciprocal rank fusion. An LLM synthesizes the retrieved excerpts and proposes gaps. Exact quote matching and a separate evidence review screen those gaps before the frontend renders the report.

## Literature synthesis

| Research strand | What the corpus shows |
| --- | --- |
| Controlled classification | The original PlantVillage experiment used tens of thousands of labelled leaf images and reports a strong held-out result within its study. The train/test scope matters when interpreting that result. [RM01, pp. 1–3](https://arxiv.org/pdf/1604.03169v1) |
| Real-world photography | PlantDoc evaluates images with varied backgrounds and discusses weak transfer from PlantVillage. The apple challenge illustrates the dependence of results on crop-specific data and class distributions. [RM02, pp. 3–4](https://arxiv.org/pdf/1911.10317v1), [RM03, pp. 5–6](https://arxiv.org/pdf/2004.11958v1) |
| Localization | PlantSeg supplies segmentation masks and compares several segmentation methods. Its qualitative examples illustrate missed regions. The pinned version's abstract rounds the image count, while the dataset section gives the exact value used in the benchmark. [RM04, pp. 1, 3, 7–9](https://arxiv.org/pdf/2409.04038v1) |
| Generalization | The unified multi-crop study reports a large in-domain versus cross-domain gap for its PlantVillage-trained model. It also compares pooled training and a hierarchical classifier. [RM09, pp. 4–6](https://arxiv.org/pdf/2610.04456v1) |
| Additional approaches | The companion papers cover in-the-wild multimodal classification, image or text search, few-shot adaptation, vision-language pretraining, and field wheat recognition. [RM05–RM08 and RM10](../dataset/catalog.json) |

A research question supported by this selection is how performance changes when validation holds out an independently collected field dataset under a shared crop–disease label mapping. The papers give reasons to evaluate this question. The corpus does not establish global novelty or justify treating classification accuracy, disease F1, and segmentation IoU as interchangeable.

## Dataset and references

The [catalog](../dataset/catalog.json) records the exact preprint version, authors, year, PDF URL, checksum, and page count. The selection spans controlled datasets, field and web imagery, crop-specific benchmarks, and multimodal work. It is a purposive convenience sample.

The [ground truth](../ground_truth/annotations.json) records four items per annotated paper, covering method, dataset, finding, and limitation. Each item has an expected answer and a short verbatim excerpt on a one-based PDF page. RM01, RM02, and RM04 form the development split. RM03 and RM09 form the holdout split. The split is by paper, and the answers were authored before scoring retrieval. The continuous text is checked after whitespace normalization.

## Evaluation results

The evaluator runs the actual retriever. It gives the retriever the annotated paper ID and question, ranks passages within that paper, and measures whether the reference page or excerpt appears in the returned passages. This isolates within-paper retrieval.

| Split | Quotes verified | Page hit@1 | Page hit@3 | Exact quote hit@3 |
| --- | ---: | ---: | ---: | ---: |
| Development | 12/12 | 2/12 | 3/12 | 3/12 |
| Holdout | 8/8 | 4/8 | 6/8 | 4/8 |
| Total | 20/20 | 6/20 | 9/20 | 7/20 |

The release ranks the top two matches to the user's topic before adding passages for methods, findings, and limitations. On the same benchmark the holdout gained one page hit and one exact quote hit at rank three, with development scores unchanged. The holdout was consulted during the follow-up comparison. Treat these numbers as a retrospective check and use fresh papers to measure generalization.

See [per-question evidence](../evaluation/retrieval-results.json) for the returned page order and misses. A page-level hit can still miss the required evidence span. Citation checks here verify the benchmark excerpts against the pinned source PDFs.

## Quality assurance and limitations

- OpenAlex returned live public metadata. The arXiv metadata endpoint initially timed out. On a later live integration run the fallback responded successfully, and a direct adapter test returned ten usable records. Adapter behavior was checked with Atom fixtures and simulated failures, including fallback and deduplication. The arXiv paper PDFs were available for the benchmark.
- The sources and labels were selected and annotated by one reviewer. The small holdout split makes scores sensitive to individual questions. The evaluation gives the retriever the paper ID and does not measure cross-corpus discovery.
- Live LLM extraction precision, recall, unsupported-claim rate, and gap relevance were not measured. Automated backend tests exercise citation and provider handling with mocked LLM responses.

For a live scoring pass, record the model identifier and keep the holdout papers unchanged. Review each predicted field against the manual references and record true positives, false positives, and missed items. For every proposed gap, record whether each citation matches its PDF page and whether the excerpt supports the claim in context. Record gap relevance and reviewer notes separately. Report the judged counts, denominators, and request timings.

## Demo

Search for crop disease recognition, open one source result, and explain the metadata-only label. Upload at least three pinned full-text PDFs, select them in the library, and run analysis. Compare the extracted methods and datasets. Open a gap citation and check the quote against the cited PDF page. If using mocked LLM responses, label the demonstration accordingly.
