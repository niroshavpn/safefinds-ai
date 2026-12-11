"""Browse endpoints for the home page."""
from fastapi import APIRouter, Query

from app.rag.vectorstore import collection

router = APIRouter(prefix="/recalls", tags=["recalls"])
FIELDS = ("recall_number", "date", "title", "products", "hazards", "units")


@router.get("/recent")
def recent(limit: int = Query(8, ge=1, le=50)):
    """Newest recalls in the index."""
    metas = collection("recalls").get(include=["metadatas"])["metadatas"]
    metas = sorted(metas, key=lambda m: m.get("date", ""), reverse=True)[:limit]
    return [{k: m.get(k, "") for k in FIELDS} for m in metas]
