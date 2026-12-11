"""Embed recalls and store them in ChromaDB.

Run from the backend folder:
    python -m ingestion.build_index
"""
import json
import pathlib
import time

from app.rag.vectorstore import collection

DATA_DIR = pathlib.Path(__file__).resolve().parents[2] / "data"
RECALLS = DATA_DIR / "processed" / "recalls.jsonl"
BATCH = 128


def to_document(r: dict) -> str:
    """Text that gets embedded. Most important info first (the model reads ~256 tokens)."""
    return (
        f"{r['title']}. "
        f"Product: {r['products']}. "
        f"Hazard: {r['hazards']} "
        f"Remedy: {r['remedy_type']}. "
        f"{r['description'][:600]}"
    )


def to_metadata(r: dict) -> dict:
    """Chroma metadata values must be str/int/float/bool, never None."""
    return {
        "type": "recall",
        "recall_number": r["recall_number"] or "",
        "title": r["title"][:300],
        "date": r["date"] or "",
        "year": int(r["date"][:4]) if r["date"] else 0,
        "products": r["products"][:300],
        "hazards": r["hazards"][:500],
        "remedy_type": r["remedy_type"] or "",
        "remedies": r["remedies"][:500],
        "units": r["units"] or "",
        "incidents": r["incidents"][:300],
        "sold_at": r["sold_at"][:200],
        "manufacturers": r["manufacturers"][:200],
        "url": r["url"] or "",
        "image": r["image"] or "",
    }


def index_recalls():
    rows = [json.loads(line) for line in RECALLS.open()]
    col = collection("recalls")
    print(f"Embedding {len(rows)} recalls (first run downloads the model, ~90 MB) ...")
    t0 = time.perf_counter()
    for i in range(0, len(rows), BATCH):
        batch = rows[i : i + BATCH]
        col.upsert(
            ids=[f"recall-{r['id']}" for r in batch],
            documents=[to_document(r) for r in batch],
            metadatas=[to_metadata(r) for r in batch],
        )
        print(f"  {min(i + BATCH, len(rows))}/{len(rows)}", end="\r")
    print(f"\nDone: {col.count()} recalls indexed in {time.perf_counter() - t0:.0f}s")


if __name__ == "__main__":
    index_recalls()