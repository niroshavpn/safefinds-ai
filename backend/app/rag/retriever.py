"""Retrieve candidate recalls and score the confirmed matches."""
from datetime import date

from app.rag.vectorstore import collection

MIN_RELEVANCE = 0.40   # calibrated in Step 4: real matches >= 0.43, noise ~0.35

SEVERE_WORDS = (
    "death", "serious injury", "fire", "burn", "chok", "suffocat", "strangulat",
    "electrocut", "poison", "explo", "carbon monoxide", "entrapment",
)


def retrieve_recalls(query: str, k: int = 6, min_relevance: float = MIN_RELEVANCE) -> list[dict]:
    """Stage 1: fast vector search for candidates (high recall, imperfect precision)."""
    res = collection("recalls").query(query_texts=[query], n_results=k)
    hits = []
    for doc_id, doc, meta, dist in zip(
        res["ids"][0], res["documents"][0], res["metadatas"][0], res["distances"][0]
    ):
        relevance = round(1 - dist, 3)
        if relevance >= min_relevance:
            hits.append({"id": doc_id, "text": doc, "meta": meta, "relevance": relevance})
    return hits


def safety_score(matched: list[dict], related_count: int = 0) -> dict:
    """Score ONLY recalls the judge confirmed are about the product asked.

    recalled - at least one confirmed recall; score reflects how severe/recent/many
    no_match - only related products (other brands/types) were found
    unknown  - nothing relevant in the data (no data is NOT the same as safe)
    """
    if not matched:
        return {
            "score": None,
            "level": "no_match" if related_count else "unknown",
            "recall_count": 0,
            "related_count": related_count,
        }

    penalty = 0.0
    this_year = date.today().year
    for r in matched:
        m = r["meta"]
        years_ago = this_year - (m.get("year") or this_year)
        recency = 1.0 if years_ago <= 2 else 0.7 if years_ago <= 5 else 0.4
        severity = 2.0 if any(w in m.get("hazards", "").lower() for w in SEVERE_WORDS) else 1.0
        penalty += 30 * recency * severity

    return {
        "score": max(0, min(40, round(100 - penalty))),  # a confirmed recall never scores above 40
        "level": "recalled",
        "recall_count": len(matched),
        "related_count": related_count,
    }