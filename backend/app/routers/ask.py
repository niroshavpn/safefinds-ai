"""Ask endpoints: retrieve -> judge -> answer. Streaming (SSE) for the UI, plain JSON for testing."""
import json
import time

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.rag.generator import build_sources, judge_matches, stream_answer
from app.rag.retriever import retrieve_recalls, safety_score

router = APIRouter(prefix="/ask", tags=["ask"])


class AskIn(BaseModel):
    question: str = Field(min_length=3, max_length=500, examples=["Is the BlendJet 2 blender safe?"])


def _prepare(question: str):
    recalls = retrieve_recalls(question)              # 1. candidates
    sources = build_sources(recalls)
    labels = judge_matches(question, sources)         # 2. verify
    for s in sources:
        s["match"] = labels.get(s["n"], "other")
    matched = [r for r, s in zip(recalls, sources) if s["match"] == "match"]
    related = sum(1 for s in sources if s["match"] == "related")
    shown = [s for s in sources if s["match"] != "other"]
    return shown, safety_score(matched, related)      # 3. score confirmed matches only


@router.post("")
def ask(body: AskIn):
    """Non-streaming version - handy in /docs."""
    t0 = time.perf_counter()
    sources, safety = _prepare(body.question)
    answer = "".join(stream_answer(body.question, sources))
    return {
        "answer": answer,
        "safety": safety,
        "sources": sources,
        "latency_ms": round((time.perf_counter() - t0) * 1000),
    }


@router.post("/stream")
def ask_stream(body: AskIn):
    """Server-Sent Events: 'meta' (sources + verdict) first, then 'token's, then 'done'."""
    t0 = time.perf_counter()
    sources, safety = _prepare(body.question)

    def events():
        yield f"event: meta\ndata: {json.dumps({'sources': sources, 'safety': safety})}\n\n"
        for token in stream_answer(body.question, sources):
            yield f"event: token\ndata: {json.dumps(token)}\n\n"
        done = {"latency_ms": round((time.perf_counter() - t0) * 1000)}
        yield f"event: done\ndata: {json.dumps(done)}\n\n"

    return StreamingResponse(events(), media_type="text/event-stream")
