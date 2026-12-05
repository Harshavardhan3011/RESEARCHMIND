"""Validate exact quotes and evaluate the repository's real hybrid retrieval."""

import argparse
import hashlib
import json
from pathlib import Path

import httpx
import pymupdf

from backend.ai_engine.retrieval import chunk_page, retrieve

ROOT = Path(__file__).resolve().parents[1]


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_papers(catalog, directory, download):
    pages = {}
    for paper in catalog:
        paper_id = paper["paper_id"]
        path = directory / f"{paper_id}.pdf"
        raw = path.read_bytes() if path.is_file() else None
        if raw is None and download:
            response = httpx.get(paper["pdf_url"], timeout=35, follow_redirects=True)
            response.raise_for_status()
            raw = response.content
        if raw is None:
            raise ValueError(f"Missing {path}. Use --download to retrieve pinned PDFs.")
        if hashlib.sha256(raw).hexdigest() != paper["sha256"]:
            raise ValueError(f"PDF checksum differs from the pinned corpus for {paper_id}.")
        if not path.is_file():
            path.write_bytes(raw)
        with pymupdf.open(stream=raw, filetype="pdf") as document:
            if len(document) != paper["pages"]:
                raise ValueError(f"Unexpected page count in {paper_id}.")
            pages[paper_id] = {
                index: " ".join(page.get_text().split())
                for index, page in enumerate(document, 1)
            }
    return pages


def evaluate(rows, pages):
    passages = {
        paper_id: [
            part for page, text in pages[paper_id].items() for part in chunk_page(paper_id, page, text)
        ]
        for paper_id in {row["paper_id"] for row in rows}
    }
    results = []
    for row in rows:
        paper_id, page, quote = row["paper_id"], row["page"], row["quote"]
        if not quote or quote not in pages[paper_id][page]:
            raise ValueError(f"Annotated quote does not match {paper_id} PDF page {page}: {row['id']}")
        ranked = retrieve(passages[paper_id], row["question"], limit=3)
        results.append({
            "id": row["id"],
            "split": row["split"],
            "paper_id": paper_id,
            "expected_page": page,
            "returned_pages": [passage.page for passage in ranked],
            "page_hit_at_1": bool(ranked and ranked[0].page == page),
            "page_hit_at_3": any(passage.page == page for passage in ranked),
            "quote_hit_at_3": any(passage.page == page and quote in passage.text for passage in ranked),
        })
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf-dir", required=True, type=Path)
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.download:
        args.pdf_dir.mkdir(parents=True, exist_ok=True)
    catalog = load_json(ROOT / "dataset" / "catalog.json")
    rows = load_json(ROOT / "ground_truth" / "annotations.json")
    results = evaluate(rows, read_papers(catalog, args.pdf_dir, args.download))
    metrics = {}
    for split in ("development", "holdout"):
        cases = [row for row in results if row["split"] == split]
        metrics[split] = {"cases": len(cases), "exact_citations_verified": len(cases)}
        for field in ("page_hit_at_1", "page_hit_at_3", "quote_hit_at_3"):
            metrics[split][field] = sum(row[field] for row in cases)
    output = json.dumps({"corpus_papers": len(catalog), "metrics": metrics, "cases": results}, indent=2) + "\n"
    if args.output:
        args.output.write_text(output, encoding="utf-8")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
