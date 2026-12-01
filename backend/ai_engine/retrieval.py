from dataclasses import dataclass
from functools import lru_cache
import os
from threading import Lock

import numpy as np

from .errors import ModelUnavailable

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
MODEL_LOCK = Lock()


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
        with MODEL_LOCK:
            model = _load_model(os.environ.get("RESEARCHMIND_EMBEDDING_MODEL_PATH") or MODEL_NAME)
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
    except Exception as exc:
        raise ModelUnavailable("Could not load or run the MiniLM embedding model.") from exc


def retrieve(passages, query, *, per_query=2, limit=8, embed=encode_texts):
    """Rank a single paper's passages across topic and extraction queries."""
    if not passages:
        return []
    queries = [
        query,
        "Research study methods, experimental setup, datasets and evaluation protocol",
        "Study findings, experimental results and measured performance",
        "Study limitations, missing evaluations and future work",
    ]
    vectors = np.asarray(embed(queries + [passage.text for passage in passages]), dtype=float)
    if (
        vectors.ndim != 2 or vectors.shape[0] != len(queries) + len(passages)
        or not vectors.shape[1] or not np.isfinite(vectors).all()
    ):
        raise ModelUnavailable("The embedding model returned invalid vectors.")
    vectors = _normalize(vectors)
    scores = vectors[:len(queries)] @ vectors[len(queries):].T
    rankings = np.argsort(-scores, axis=1, kind="stable")
    selected = dict.fromkeys(int(index) for column in rankings[:, :per_query].T for index in column)
    return [passages[index] for index in list(selected)[:limit]]
