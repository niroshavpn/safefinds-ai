"""Run the eval set against the REAL pipeline and report quality metrics.

    python -m evals.run_evals            # all cases
    python -m evals.run_evals --limit 5  # quick check

Uses real LLM calls (2 per question). Pauses between questions to respect free-tier rate limits.
"""
import argparse
import json
import pathlib
import re
import statistics
import time
from datetime import datetime

from app.config import settings
from app.rag.generator import stream_answer
from app.routers.ask import _prepare

HERE = pathlib.Path(__file__).parent
CASES = HERE / "eval_set.jsonl"
RESULTS = HERE / "results"


def level_ok(expected: str, actual: str) -> bool:
    if expected == "not_recalled":
        return actual in ("no_match", "unknown")
    return expected == actual


def run(limit, pause):
    cases = [json.loads(line) for line in CASES.open() if line.strip()][:limit]
    rows = []
    for i, c in enumerate(cases, 1):
        t0 = time.perf_counter()
        sources, safety = _prepare(c["question"])
        answer = "".join(stream_answer(c["question"], sources))
        latency = (time.perf_counter() - t0) * 1000

        matched = {s["recall_number"] for s in sources if s["match"] == "match"}
        cited = {int(n) for n in re.findall(r"\[(\d+)\]", answer)}
        valid = {s["n"] for s in sources}

        row = {
            "question": c["question"],
            "expect_level": c["expect_level"],
            "level": safety["level"],
            "level_ok": level_ok(c["expect_level"], safety["level"]),
            "recall_ok": (c["expect_recall"] in matched) if c.get("expect_recall") else None,
            "cited": bool(cited) if safety["level"] == "recalled" else None,
            "citations_valid": cited <= valid,
            "latency_ms": round(latency),
            "answer": answer,
        }
        rows.append(row)
        mark = "PASS" if row["level_ok"] and row["recall_ok"] is not False else "FAIL"
        print(f"[{i:>2}/{len(cases)}] {mark}  {safety['level']:<9} {latency/1000:4.1f}s  {c['question']}")
        time.sleep(pause)
    return rows


def pct(values):
    vals = [v for v in values if v is not None]
    return f"{100 * sum(vals) / len(vals):.0f}% ({sum(vals)}/{len(vals)})" if vals else "n/a"


def report(rows):
    lat = sorted(r["latency_ms"] for r in rows)
    p95 = lat[min(len(lat) - 1, int(round(0.95 * (len(lat) - 1))))]
    summary = {
        "model": settings.llm_model,
        "cases": len(rows),
        "verdict_accuracy": pct([r["level_ok"] for r in rows]),
        "expected_recall_found": pct([r["recall_ok"] for r in rows]),
        "recalled_answers_cited": pct([r["cited"] for r in rows]),
        "citations_valid": pct([r["citations_valid"] for r in rows]),
        "latency_p50_s": round(statistics.median(lat) / 1000, 2),
        "latency_p95_s": round(p95 / 1000, 2),
    }
    print("\n=== SafeFinds eval summary ===")
    for k, v in summary.items():
        print(f"{k:<24} {v}")

    fails = [r for r in rows if not r["level_ok"] or r["recall_ok"] is False]
    if fails:
        print("\nFailures to inspect:")
        for r in fails:
            print(f"- {r['question']}  (expected {r['expect_level']}, got {r['level']}, recall_ok={r['recall_ok']})")

    RESULTS.mkdir(exist_ok=True)
    out = RESULTS / f"eval_{datetime.now():%Y%m%d_%H%M}.json"
    out.write_text(json.dumps({"summary": summary, "rows": rows}, indent=2))
    print(f"\nSaved -> {out}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--limit", type=int, default=None)
    p.add_argument("--pause", type=float, default=8.0)
    a = p.parse_args()
    report(run(a.limit, a.pause))
