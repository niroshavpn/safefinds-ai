"""Fast, offline unit tests. The LLM and vector DB are mocked - no API key or network needed."""
from fastapi.testclient import TestClient

from app.main import app
from app.rag import generator, retriever
from app.routers import ask as ask_router
from app.routers import recalls as recalls_router

client = TestClient(app)


# ---------- helpers ----------
def recall(rel=0.6, year=2025, hazards="The product can catch fire."):
    return {
        "id": "recall-x", "text": "t", "relevance": rel,
        "meta": {"year": year, "hazards": hazards, "title": "T", "products": "P",
                 "recall_number": "00-000", "date": f"{year}-01-01"},
    }


def source(n, match, rel, products="Product"):
    return {"n": n, "match": match, "relevance": rel, "products": products, "title": "T",
            "recall_number": "00-000", "date": "2025-01-01", "hazards": "h", "remedy_type": "",
            "remedies": "", "units": "", "incidents": ""}


# ---------- safety score ----------
def test_no_data_is_unknown_not_safe():
    s = retriever.safety_score([], related_count=0)
    assert s["level"] == "unknown" and s["score"] is None


def test_only_related_products_is_no_match():
    s = retriever.safety_score([], related_count=3)
    assert s["level"] == "no_match" and s["score"] is None


def test_confirmed_recall_never_scores_above_40():
    s = retriever.safety_score([recall(hazards="minor label error", year=2010)])
    assert s["level"] == "recalled" and s["score"] <= 40


def test_severe_recent_recalls_score_lower_than_mild_old_ones():
    mild = retriever.safety_score([recall(year=2012, hazards="label error")] * 2)
    severe = retriever.safety_score([recall(year=2026, hazards="risk of death from fire")] * 2)
    assert severe["score"] < mild["score"]


# ---------- judge ----------
def test_judge_falls_back_to_relevance_when_llm_is_down(monkeypatch):
    def boom(*args, **kwargs):
        raise generator.OpenAIError("service down")

    monkeypatch.setattr(generator.client.chat.completions, "create", boom)
    labels = generator.judge_matches("q", [source(1, "other", 0.70), source(2, "other", 0.45)])
    assert labels == {1: "match", 2: "related"}


def test_judge_with_no_sources_makes_no_call():
    assert generator.judge_matches("q", []) == {}


# ---------- answer ----------
def test_related_line_is_built_by_code_top3_by_relevance():
    srcs = [source(1, "match", 0.9, "A"), source(2, "related", 0.5, "B"), source(3, "related", 0.7, "C"),
            source(4, "related", 0.6, "D"), source(5, "related", 0.4, "E")]
    line = generator._related_line(srcs)
    assert "C [3], D [4], B [2]" in line and "A [1]" not in line and "E [5]" not in line


def test_no_match_answer_skips_the_llm(monkeypatch):
    def must_not_call(*args, **kwargs):
        raise AssertionError("LLM should not be called when nothing matches")

    monkeypatch.setattr(generator.client.chat.completions, "create", must_not_call)
    text = "".join(generator.stream_answer("q", [source(1, "related", 0.5, "Galanz Fridge")]))
    assert "No matching recall" in text and "Galanz Fridge [1]" in text


def test_no_sources_returns_safe_fallback_message():
    text = "".join(generator.stream_answer("q", []))
    assert "isn't a guarantee" in text


# ---------- API ----------
FAKE_SOURCES = [source(1, "match", 0.65, "BlendJet 2")]
FAKE_SAFETY = {"score": 40, "level": "recalled", "recall_count": 1, "related_count": 0}


def fake_pipeline(monkeypatch):
    monkeypatch.setattr(ask_router, "_prepare", lambda q: (FAKE_SOURCES, FAKE_SAFETY))
    monkeypatch.setattr(ask_router, "stream_answer", lambda q, s: iter(["Recalled ", "for fire [1]."]))


def test_health():
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"


def test_ask_returns_answer_verdict_and_sources(monkeypatch):
    fake_pipeline(monkeypatch)
    r = client.post("/ask", json={"question": "Is the BlendJet 2 safe?"})
    body = r.json()
    assert r.status_code == 200
    assert body["answer"] == "Recalled for fire [1]."
    assert body["safety"]["level"] == "recalled"
    assert body["sources"][0]["products"] == "BlendJet 2"


def test_ask_stream_sends_meta_then_tokens_then_done(monkeypatch):
    fake_pipeline(monkeypatch)
    r = client.post("/ask/stream", json={"question": "Is the BlendJet 2 safe?"})
    text = r.text
    assert r.status_code == 200
    assert text.index("event: meta") < text.index("event: token") < text.index("event: done")


def test_ask_rejects_too_short_questions():
    assert client.post("/ask", json={"question": "a"}).status_code == 422


def test_recent_recalls_sorted_newest_first(monkeypatch):
    class FakeCollection:
        def get(self, include):
            return {"metadatas": [
                {"recall_number": "1", "date": "2024-01-01", "title": "old", "products": "", "hazards": "", "units": ""},
                {"recall_number": "2", "date": "2026-11-25", "title": "new", "products": "", "hazards": "", "units": ""},
            ]}

    monkeypatch.setattr(recalls_router, "collection", lambda name: FakeCollection())
    r = client.get("/recalls/recent?limit=1")
    assert r.status_code == 200 and r.json()[0]["title"] == "new"
