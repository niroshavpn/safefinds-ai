# SafeFinds AI 🔎

**Know before you buy.** An AI product-safety advisor grounded in **2,103 official U.S. CPSC recalls** (2021 – Nov 2026). Every answer is verified against the source records and every claim is cited.

**[▶ Live demo](https://safefinds-ai.vercel.app)** · **[API docs](https://safefinds-ai-c8828.containers.snapdeploy.app/docs)** · ![CI](https://github.com/niroshavpn/safefinds-ai/actions/workflows/ci.yml/badge.svg)

<!-- drag your demo video / screenshot here -->

> Free-tier hosting: if the API has been idle, the first question can take a few extra seconds to wake it.

---

## What it does

Ask *"Is the BlendJet 2 blender safe?"* and SafeFinds:

1. finds the official recall (**24-069**, 4.8M units, fire + laceration hazards),
2. stamps a verdict: **RECALLED · NO MATCH · NO DATA**, with a Safety Score,
3. streams a plain-language answer with inline **[1]** citations,
4. shows evidence cards: units sold, incidents, remedy, where it was sold.

Ask about a product with no recall (*"Is my Samsung refrigerator safe?"*) and it says **no matching recall**, never "safe", and lists related products from other brands separately.

## How it works

```mermaid
flowchart LR
    Q[Question] --> R["1 · Retrieve<br/>MiniLM embeddings (ONNX)<br/>+ ChromaDB, top-6 ≥ 0.40"]
    R --> J["2 · Verify<br/>LLM judge labels each<br/>match / related / omit"]
    J --> S["3 · Score<br/>verdict + Safety Score<br/>from confirmed matches only"]
    S --> A["4 · Answer<br/>grounded, cited,<br/>streamed via SSE"]
```

**Why a judge stage?** Embeddings measure *topic*, not *identity*: "Refrigerator Magnets" scored highest for a Samsung-fridge question. Vector search gathers candidates; a fast LLM call verifies which ones are actually about the product asked. The verdict and the answer only use confirmed matches, so they can never contradict each other.

## Results (20-case eval set)

| Metric | Result |
|---|---|
| Verdict accuracy (recalled / no match / no data) | **100%** (20/20) |
| Expected recall found among matches | **100%** (11/11) |
| Recalled answers with citations | **100%** (16/16) |
| Citations pointing to real sources | **100%** (20/20) |
| Latency end-to-end (p50 / p95) | **1.3 s / 1.7 s** |

Run it: `cd backend && python -m evals.run_evals`

## Engineering highlights

- **Eval-driven prompting:** the eval showed only 33% of answers cited sources; one few-shot example raised it to 100% with no regressions.
- **Debugged false positives step by step:** score/answer disagreement → added LLM judge → tightened definitions (magnets ≠ fridges) → found the judge was missing evidence (added hazard text) → regression-tested across question types.
- **Don't ask an LLM what code can do:** the "related products" line is built deterministically after the LLM leaked prompt text into it.
- **Diagnosed latency from data:** a p95 of 9 s turned out to be free-tier rate limiting (pattern started after a burst of calls); spaced runs confirmed p50 1.3 s.
- **Honest verdicts:** "no data" is never shown as "safe".

## Tech stack

| Layer | Tools |
|---|---|
| Backend | Python 3.12, FastAPI, Pydantic, Server-Sent Events |
| Retrieval | all-MiniLM-L6-v2 (ONNX Runtime), ChromaDB |
| LLM | Provider-agnostic OpenAI-compatible client (Groq · gpt-oss-20b); swap via env vars |
| Frontend | Next.js 16, React, Tailwind CSS v4, Framer Motion, react-markdown |
| Quality | pytest (14 offline tests, LLM mocked), 20-case RAG eval harness |
| DevOps | Docker (non-root, multi-stage, data baked at build), docker-compose, GitHub Actions CI with container smoke test, branch protection |
| Hosting | API on SnapDeploy (AWS ECS) · Frontend on Vercel |

## Run locally

```bash
git clone https://github.com/niroshavpn/safefinds-ai.git && cd safefinds-ai
cp .env.example .env            # add your LLM_API_KEY (free key at console.groq.com)

# backend
cd backend && python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python -m ingestion.fetch_recalls && python -m ingestion.build_index
uvicorn app.main:app --reload    # http://127.0.0.1:8000/docs

# frontend (new terminal)
cd frontend && npm install
echo "NEXT_PUBLIC_API_URL=http://127.0.0.1:8000" > .env.local
npm run dev                      # http://localhost:3000
```

Or with Docker: `docker compose up --build`

## Data & limitations

- Source: [CPSC recalls](https://www.cpsc.gov/Recalls) bulk listing (public domain). Covers consumer products, not cars, food or drugs.
- A missing recall is **not** a safety guarantee; SafeFinds says so explicitly. Not affiliated with CPSC or Consumer Reports.
- Product images use category illustrations; the bulk data has no photos.

## Roadmap

- Pre-recall signals: flag hazard complaints in buyer reviews before an official recall
- NHTSA (vehicles, car seats) and FDA recall sources
- Hybrid BM25 + vector retrieval and model-number matching
