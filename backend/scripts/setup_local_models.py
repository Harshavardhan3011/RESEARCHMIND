"""Download approved optional local NLP model weights for later CPU-only inference."""

from __future__ import annotations

import argparse
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--target",
        default="models/all-MiniLM-L6-v2",
        help="Local directory in which to cache the model.",
    )
    args = parser.parse_args()

    from sentence_transformers import SentenceTransformer

    target = Path(args.target).resolve()
    target.mkdir(parents=True, exist_ok=True)
    SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2", device="cpu").save(str(target))
    print(f"Saved CPU-compatible embedding model to {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
