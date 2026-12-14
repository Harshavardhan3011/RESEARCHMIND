from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
import os
from pathlib import Path
import re
from threading import Lock

import numpy as np

from .errors import ModelUnavailable

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
MODEL_LOCK = Lock()
WORD = re.compile(r"[^\W_]+(?:[-._/][^\W_]+)*")
RRF_K = 60


def _terms(text):
    for word in WORD.findall(text.casefold()):
        yield word
        # Index both the complete identifier and its components (PlantVillage-38, ResNet-50).
        parts = re.split(r"[-._/]", word)
        if len(parts) > 1:
            yield from parts


def _bm25(texts, queries):
    counts = [Counter(_terms(text)) for text in texts]
    lengths = np.array([sum(count.values()) for count in counts])
    average = lengths.mean() or 1
    k1, b = 1.2, 0.75
    normalization = k1 * (1 - b + b * lengths / average)
    query_terms = [set(_terms(query)) for query in queries]
    term_scores = {}
    for term in set().union(*query_terms):
        frequencies = np.array([count[term] for count in counts])
        document_frequency = np.count_nonzero(frequencies)
        idf = np.log1p((len(texts) - document_frequency + 0.5) / (document_frequency + 0.5))
        term_scores[term] = idf * frequencies * (k1 + 1) / (frequencies + normalization)
    scores = np.zeros((len(queries), len(texts)))
    for row, terms in enumerate(query_terms):
        for term in sorted(terms):
            scores[row] += term_scores[term]
    return scores


def _fused_rankings(semantic, lexical, window):
    rankings = []
    for semantic_row, lexical_row in zip(semantic, lexical):
        semantic_order = np.argsort(-semantic_row, kind="stable")
        lexical_order = np.argsort(-lexical_row, kind="stable")
        lexical_matches = [index for index in lexical_order if lexical_row[index] > 0]
        scores = np.zeros(len(semantic_row))
        for ranking in (semantic_order[:window], lexical_matches[:window]):
            for rank, index in enumerate(ranking, start=1):
                scores[index] += 1 / (RRF_K + rank)
        # Use semantic order to break ties, including when there are no keyword hits.
        rankings.append(sorted(semantic_order, key=lambda index: -scores[index]))
    return rankings


@dataclass(frozen=True)
class Passage:
    paper_id: str
    page: int
    text: str


def chunk_page(paper_id, page, text, words_per_chunk=350, overlap_words=60):
    if not 0 <= overlap_words < words_per_chunk:
        raise ValueError("Overlap must be smaller than the chunk size.")
    words = text.split()
    passages = []
    for start in range(0, len(words), words_per_chunk - overlap_words):
        end = start + words_per_chunk
        passages.append(Passage(paper_id, page, " ".join(words[start:end])))
        if end >= len(words):
            break
    return passages


@lru_cache(maxsize=1)
def _load_model(model_path):
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(model_path, device="cpu")


def _normalize(vectors):
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    return vectors / np.where(norms == 0, 1, norms)


def encode_texts(texts):
    """Pool embedding windows so longer chunks are scored beyond their first 256 tokens."""
    try:
        local_enabled = os.environ.get(
            "RESEARCHMIND_ENABLE_LOCAL_MODELS", "true"
        ).strip().lower() in {"1", "true", "yes", "on"}
        if not local_enabled:
            raise ModelUnavailable(
                "Local embedding models are disabled.",
                category="disabled",
                retryable=False,
            )
        model_path = os.environ.get("RESEARCHMIND_EMBEDDING_MODEL_PATH", "").strip()
        allow_download = os.environ.get("RESEARCHMIND_ALLOW_MODEL_DOWNLOAD", "false").strip().lower() in {
            "1", "true", "yes", "on",
        }
        if not model_path:
            if not allow_download:
                raise ModelUnavailable(
                    "No local embedding model is configured and model downloads are disabled.",
                    category="local_model_missing",
                    retryable=False,
                )
            model_path = MODEL_NAME
        elif not Path(model_path).is_dir():
            raise ModelUnavailable(
                "The configured local embedding model directory does not exist.",
                category="local_model_missing",
                retryable=False,
            )
        with MODEL_LOCK:
            model = _load_model(model_path)
            tokenizer = model.tokenizer
            capacity = model.max_seq_length - tokenizer.num_special_tokens_to_add(pair=False)
            windows = []
            counts = []
            for text in texts:
                offsets = tokenizer(
                    text, add_special_tokens=False, return_offsets_mapping=True,
                    truncation=False, verbose=False,
                )["offset_mapping"]
                start_count = len(windows)
                for start in range(0, len(offsets), capacity):
                    part = offsets[start:start + capacity]
                    windows.append(text[part[0][0]:part[-1][1]])
                if len(windows) == start_count:
                    windows.append(text)
                counts.append(len(windows) - start_count)
            vectors = model.encode(
                windows, batch_size=16, convert_to_numpy=True,
                normalize_embeddings=True, show_progress_bar=False,
            )
        groups = np.split(vectors, np.cumsum(counts)[:-1])
        return np.stack([group.mean(axis=0) for group in groups])
    except ModelUnavailable:
        raise
    except Exception as exc:
        raise ModelUnavailable("Could not load or run the MiniLM embedding model.") from exc


def retrieve(passages, query, *, per_query=2, limit=8, embed=encode_texts):
    """Rank topic matches first, then reserve coverage across secondary query intents."""
    if not passages or per_query <= 0 or limit <= 0:
        return []
    unique_passages = {}
    for passage in passages:
        unique_passages.setdefault(passage.text.casefold(), passage)
    passages = list(unique_passages.values())
    queries = [
        query,
        "Research study methods, experimental setup, datasets and evaluation protocol",
        "Study findings, experimental results and measured performance",
        "Study limitations, missing evaluations and future work",
    ]
    texts = [passage.text for passage in passages]
    vectors = np.asarray(embed(queries + texts), dtype=float)
    if (
        vectors.ndim != 2 or vectors.shape[0] != len(queries) + len(passages)
        or not vectors.shape[1] or not np.isfinite(vectors).all()
    ):
        raise ModelUnavailable("The embedding model returned invalid vectors.")
    vectors = _normalize(vectors)
    semantic = vectors[:len(queries)] @ vectors[len(queries):].T
    rankings = _fused_rankings(semantic, _bm25(texts, queries), window=max(limit, per_query) * 2)
    primary, *secondary = rankings
    by_coverage = zip(*(ranking[:per_query] for ranking in secondary))
    selected = dict.fromkeys(primary[:per_query])
    for same_rank in by_coverage:
        selected.update(dict.fromkeys(same_rank))
    return [passages[index] for index in list(selected)[:limit]]
