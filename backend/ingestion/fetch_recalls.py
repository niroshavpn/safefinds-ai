"""Download CPSC recalls and save them as clean JSON Lines.

Run from the backend folder:
    python -m ingestion.fetch_recalls                  # CSV bulk file (default, recommended)
    python -m ingestion.fetch_recalls --source api     # REST API (when it's up)
"""
import argparse
import html
import json
import pathlib
import re
import time
from collections import Counter

import pandas as pd
import requests

CSV_URL = "https://www.cpsc.gov/s3fs-public/recall-data/recalls_recall_listing.csv"
API_URL = "https://www.saferproducts.gov/RestWebServices/Recall"
HEADERS = {"User-Agent": "SafeFinds/0.1 (portfolio project; contact: your-email@example.com)"}

DATA_DIR = pathlib.Path(__file__).resolve().parents[2] / "data"
RAW_CSV = DATA_DIR / "raw" / "recalls.csv"
OUT = DATA_DIR / "processed" / "recalls.jsonl"


def tidy(value) -> str:
    """Clean HTML entities, markdown links and extra whitespace."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    text = html.unescape(str(value))
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)  # [text](url) -> text
    text = re.sub(r"<[^>]+>", " ", text)                   # strip stray HTML tags
    return re.sub(r"\s+", " ", text).strip()


# ---------- CSV source ----------
def download_csv() -> None:
    RAW_CSV.parent.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {CSV_URL} ...")
    with requests.get(CSV_URL, headers=HEADERS, timeout=300, stream=True) as r:
        r.raise_for_status()
        with RAW_CSV.open("wb") as f:
            for chunk in r.iter_content(chunk_size=1 << 20):
                f.write(chunk)
    print(f"Saved {RAW_CSV.stat().st_size / 1e6:.1f} MB -> {RAW_CSV}")


def from_csv(since: str) -> list[dict]:
    df = pd.read_csv(RAW_CSV, dtype=str)
    df["parsed_date"] = pd.to_datetime(df["Date"], errors="coerce", format="mixed")
    df = df[df["parsed_date"] >= pd.Timestamp(since)]
    df = df[df["Recall Number"].notna() & df["Recall Heading"].notna()]

    rows = []
    for _, r in df.iterrows():
        rows.append({
            "id": tidy(r["Recall Number"]),
            "recall_number": tidy(r["Recall Number"]),
            "date": r["parsed_date"].strftime("%Y-%m-%d"),
            "title": tidy(r["Recall Heading"]),
            "products": tidy(r["Name of product"]),
            "description": tidy(r["Description"]),
            "hazards": tidy(r["Hazard Description"]),
            "remedy_type": tidy(r["Remedy Type"]),
            "remedies": tidy(r["Remedy"]),
            "units": tidy(r["Units"]),
            "incidents": tidy(r["Incidents"]),
            "sold_at": tidy(r["Sold At"]),
            "manufacturers": tidy(r["Manufacturers"]),
            "manufactured_in": tidy(r["Manufactured In"]),
            "image": None,
            "url": None,
        })
    return rows


# ---------- API source ----------
def names(items, key="Name"):
    return ", ".join(i.get(key, "").strip() for i in (items or []) if i.get(key))


def from_api(since: str, retries: int = 4) -> list[dict]:
    for attempt in range(1, retries + 1):
        print(f"Fetching API recalls since {since} (attempt {attempt}/{retries}) ...")
        try:
            r = requests.get(API_URL, params={"format": "json", "RecallDateStart": since},
                             headers=HEADERS, timeout=180)
            r.raise_for_status()
            data = r.json()
            if len(data) == 1 and data[0].get("RecallID") == 0:  # error disguised as data
                raise RuntimeError(data[0].get("Title"))
            break
        except (requests.RequestException, RuntimeError, ValueError) as e:
            print(f"  failed: {e}")
            if attempt == retries:
                raise SystemExit("CPSC API unavailable. Use --source csv instead.")
            time.sleep(15 * attempt)

    rows = []
    for rec in data:
        if not rec.get("RecallID"):
            continue
        rows.append({
            "id": tidy(rec.get("RecallNumber")) or str(rec["RecallID"]),
            "recall_number": tidy(rec.get("RecallNumber")),
            "date": (rec.get("RecallDate") or "")[:10],
            "title": tidy(rec.get("Title")),
            "products": names(rec.get("Products")),
            "description": tidy(rec.get("Description")),
            "hazards": names(rec.get("Hazards")),
            "remedy_type": "",
            "remedies": names(rec.get("Remedies")),
            "units": "",
            "incidents": "",
            "sold_at": "",
            "manufacturers": names(rec.get("Manufacturers")),
            "manufactured_in": names(rec.get("ManufacturerCountries"), "Country"),
            "image": (rec.get("Images") or [{}])[0].get("URL"),
            "url": rec.get("URL"),
        })
    return rows


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--source", choices=["csv", "api"], default="csv")
    p.add_argument("--since", default="2021-01-01", help="Earliest recall date (YYYY-MM-DD)")
    p.add_argument("--skip-download", action="store_true", help="Reuse data/raw/recalls.csv")
    args = p.parse_args()

    if args.source == "csv":
        if not args.skip_download or not RAW_CSV.exists():
            download_csv()
        rows = from_csv(args.since)
    else:
        rows = from_api(args.since)

    rows = list({r["id"]: r for r in rows if r["id"]}.values())  # de-duplicate

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w") as f:
        for row in rows:
            f.write(json.dumps(row) + "\n")

    # data-quality report
    print(f"\nSaved {len(rows)} recalls -> {OUT}")
    for field in ["hazards", "remedies", "units", "incidents", "sold_at", "manufacturers"]:
        filled = sum(1 for r in rows if r[field])
        print(f"  {field:<14} filled in {filled:>5} ({filled / max(len(rows), 1):.0%})")
    years = Counter(r["date"][:4] for r in rows if r["date"])
    print("  by year:", dict(sorted(years.items())))
    print("\nSample:\n", json.dumps(rows[0], indent=2)[:900])


if __name__ == "__main__":
    main()