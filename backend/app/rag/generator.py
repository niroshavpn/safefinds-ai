"""Judge candidate recalls, then stream a grounded answer from any OpenAI-compatible LLM."""
import json
from collections.abc import Iterator

from openai import OpenAI, OpenAIError

from app.config import settings

client = OpenAI(api_key=settings.llm_api_key, base_url=settings.llm_base_url)
FALLBACK_DIRECT_MATCH = 0.55  # used only if the judge call fails


def _extra() -> dict | None:
    # reasoning models (gpt-oss): keep thinking short - our tasks are simple and grounded
    return {"reasoning_effort": "low"} if "gpt-oss" in settings.llm_model else None


# ---------- Stage 2: judge ----------
JUDGE_PROMPT = """You decide which product-recall sources answer the user's question.
Return ONLY JSON: {"match": [numbers], "related": [numbers]}

First decide the question type:
A) SPECIFIC product (a brand or model is named, e.g. "Samsung refrigerator", "BlendJet 2").
B) CATEGORY (no brand, e.g. "e-bike batteries", "baby loungers", "space heaters").

match:
- Type A: a recall of that same brand/model.
- Type B: ANY recall of that kind of product - including recalls where the asked-about part or hazard
  is the reason (e.g. "e-bikes recalled because the battery can catch fire" MATCHES "e-bike batteries").
related:
- Type A: the same kind of product from a different brand or model.
- Type B: a close sibling product type (e.g. e-scooters or hoverboards for an e-bike question).
omit:
- Accessories, toys, decor or parts that merely share a word
  (refrigerator MAGNETS are not refrigerators; a phone CASE is not a phone).

For CATEGORY questions, when unsure between match and related, choose match.
For SPECIFIC questions, when unsure between match and related, choose related."""

def _ints(values) -> set[int]:
    out = set()
    for v in values or []:
        try:
            out.add(int(v))
        except (TypeError, ValueError):
            pass
    return out


def judge_matches(question: str, sources: list[dict]) -> dict[int, str]:
    """Return {source_number: 'match' | 'related'}; unlisted sources are irrelevant."""
    if not sources:
        return {}
    brief = "\n".join(
        f"[{s['n']}] {s['title']} | Product: {s['products']} | Hazard: {(s['hazards'] or '')[:200]}"
        for s in sources
    )    
    valid = {s["n"] for s in sources}
    try:
        r = client.chat.completions.create(
            model=settings.llm_model,
            temperature=0,
            max_tokens=800,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": JUDGE_PROMPT},
                {"role": "user", "content": f"Question: {question}\n\nSources:\n{brief}"},
            ],
            extra_body=_extra(),
        )
        data = json.loads(r.choices[0].message.content or "{}")
        labels = {n: "related" for n in _ints(data.get("related")) & valid}
        labels.update({n: "match" for n in _ints(data.get("match")) & valid})
        return labels
    except (OpenAIError, ValueError, TypeError, AttributeError):
        # degrade gracefully: fall back to the relevance threshold
        return {s["n"]: "match" if s["relevance"] >= FALLBACK_DIRECT_MATCH else "related" for s in sources}


# ---------- Stage 3: answer ----------
SYSTEM = """You are SafeFinds, an independent consumer product-safety assistant.
Rules:
- Answer ONLY using the numbered sources provided. Never use outside knowledge about recalls.
- Sources are labeled MATCH (a recall of the product asked about) or RELATED (a different brand or product type).
- EVERY sentence or bullet that states a fact MUST end with its source number in square brackets, like [1] or [2][3]. An answer without [n] citations is invalid. Never put a citation on its own line.
- If there are MATCH sources, lead with them: what was recalled, the hazard, and the remedy.
- If there are no MATCH sources, clearly say no matching recall was found in the data.
- Ignore RELATED sources completely; the app lists them separately.
- Never say a product is "safe" - only that no matching recall was found.
- One product: at most 100 words. A category with several recalls: a short bulleted list, at most 160 words.
- Simple markdown only: bullet lists and **bold** product names.

Example of the required style:
**BlendJet 2 Portable Blenders** were recalled because they can overheat or catch fire and the blades can break off [1]. The company is out of business, so discard the blender and do not resell it [1]."""

NO_INFO = (
    "I couldn't find any CPSC recall in my data that matches that product. "
    "That isn't a guarantee it's safe - check the product's manual and cpsc.gov for the latest notices."
)


def build_sources(recalls: list[dict]) -> list[dict]:
    sources = []
    for i, r in enumerate(recalls, start=1):
        m = r["meta"]
        sources.append({
            "n": i,
            "type": "recall",
            "match": "other",
            "title": m.get("title"),
            "recall_number": m.get("recall_number"),
            "date": m.get("date"),
            "products": m.get("products"),
            "hazards": m.get("hazards"),
            "remedy_type": m.get("remedy_type"),
            "remedies": m.get("remedies"),
            "units": m.get("units"),
            "incidents": m.get("incidents"),
            "sold_at": m.get("sold_at"),
            "url": m.get("url") or None,
            "image": m.get("image") or None,
            "relevance": r["relevance"],
        })
    return sources


def _context(sources: list[dict]) -> str:
    return "\n\n".join(
        f"[{s['n']}] ({'MATCH' if s['match'] == 'match' else 'RELATED'}) "
        f"{s['title']} (recall {s['recall_number']}, {s['date']})\n"
        f"Product: {s['products']}\nHazard: {s['hazards']}\n"
        f"Remedy ({s['remedy_type']}): {(s['remedies'] or '')[:400]}\n"
        f"Units: {s['units']} | Incidents: {(s['incidents'] or '')[:200]}"
        for s in sources
    )


def _related_line(sources: list[dict], limit: int = 3) -> str:
    """Built by code, not the LLM: deterministic and always correctly formatted."""
    related = sorted(
        (s for s in sources if s["match"] == "related"), key=lambda s: -s["relevance"]
    )[:limit]
    if not related:
        return ""
    items = ", ".join(f"{s['products']} [{s['n']}]" for s in related)
    return f"\n\n**Related but different products:** {items}."


def stream_answer(question: str, sources: list[dict]) -> Iterator[str]:
    if not sources:
        yield NO_INFO
        return

    matches = [s for s in sources if s["match"] == "match"]
    if not matches:
        # No LLM call needed: the judge already decided nothing matches
        yield "No matching recall was found in the data for that product."
        yield _related_line(sources)
        return

    try:
        stream = client.chat.completions.create(
            model=settings.llm_model,
            temperature=0.1,
            max_tokens=1200,
            stream=True,
            messages=[
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": f"Sources:\n{_context(matches)}\n\nQuestion: {question}"},
            ],
            extra_body=_extra(),
        )
        for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
    except OpenAIError as e:
        yield f"\n\n[The AI service returned an error: {e.__class__.__name__}: {e}]"
        return
    yield _related_line(sources)