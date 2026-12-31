"""US spending on building factories, each month since 2002.

The value of construction put in place on private manufacturing buildings,
at a seasonally adjusted annual rate. It shows how much is being invested in
new US factory capacity, which reshoring and industrial policy (the CHIPS Act,
the Inflation Reduction Act's manufacturing credits) are meant to raise.

Data: US Census Bureau, Construction Spending, via FRED (TLMFGCONS). Uses the
FRED API when FRED_API_KEY is set, and FRED's public CSV download otherwise.

    python -m app.ingestion.manufacturing_construction                      # upsert into signals
    python -m app.ingestion.manufacturing_construction --preview out.json   # write a file, no database
"""
import csv
import io
import os
import time
from datetime import date
from typing import Optional

import requests

from app.ingestion.agentic import ENV_PATH, get_json, run

SERIES_ID = "TLMFGCONS"
API_URL = "https://api.stlouisfed.org/fred/series/observations"
CSV_URL = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={SERIES_ID}"
SOURCE_URL = f"https://fred.stlouisfed.org/series/{SERIES_ID}"
SIGNAL_NAME = "us_manufacturing_construction"

# Limits outside which the download must be wrong.
MIN_MONTHS = 200
# Each month is published about five weeks after it ends.
MAX_AGE_DAYS = 120
# US$ billions, annual rate.
VALUE_RANGE = (5, 1000)
MAX_MONTHLY_CHANGE = 0.25


def fetch() -> dict:
    """Month ("2026-10") to US$ millions, annual rate."""
    from dotenv import load_dotenv

    load_dotenv(ENV_PATH)
    key = os.environ.get("FRED_API_KEY")
    if key:
        payload = get_json(API_URL, {"series_id": SERIES_ID, "api_key": key, "file_type": "json"})
        return {o["date"][:7]: float(o["value"]) for o in payload["observations"] if o["value"] != "."}
    for attempt in range(1, 4):
        try:
            response = requests.get(CSV_URL, timeout=60)
            response.raise_for_status()
            rows = list(csv.DictReader(io.StringIO(response.text)))
            if not rows or SERIES_ID not in rows[0]:
                raise ValueError(f"Unexpected FRED response: {response.text[:300]}")
            return {
                r["observation_date"][:7]: float(r[SERIES_ID])
                for r in rows
                if r[SERIES_ID] not in ("", ".")
            }
        except (requests.RequestException, ValueError):
            if attempt == 3:
                raise
            time.sleep(10 * attempt)


def build_metadata(millions: dict, today: date) -> dict:
    months = {m: round(v / 1000, 2) for m, v in sorted(millions.items())}
    return {
        "as_of": today.isoformat(),
        "months": months,
        "latest": max(months),
        "unit": "US$ billions, seasonally adjusted annual rate",
        "series_id": SERIES_ID,
        "source": SOURCE_URL,
    }


def next_month(m: str) -> str:
    year, month = int(m[:4]), int(m[5:])
    return f"{year + month // 12}-{month % 12 + 1:02d}"


def find_problems(metadata: dict, stored: Optional[dict], today: Optional[date] = None) -> list:
    today = today or date.today()
    months = metadata["months"]
    ordered = sorted(months)
    problems = []
    if len(ordered) < MIN_MONTHS:
        problems.append(f"only {len(ordered)} months")
    latest = date(int(ordered[-1][:4]), int(ordered[-1][5:]), 1)
    if (today - latest).days > MAX_AGE_DAYS:
        problems.append(f"latest month is {ordered[-1]}")
    for m in ordered:
        if not VALUE_RANGE[0] < months[m] < VALUE_RANGE[1]:
            problems.append(f"{m}: {months[m]} is out of range")
    for previous, m in zip(ordered, ordered[1:]):
        if next_month(previous) != m:
            problems.append(f"missing months between {previous} and {m}")
        elif abs(months[m] / months[previous] - 1) > MAX_MONTHLY_CHANGE:
            problems.append(f"{m}: jumped from {months[previous]} to {months[m]}")
    if stored and metadata["latest"] < stored.get("latest", ""):
        problems.append(f"FRED now ends at {metadata['latest']}, but {stored['latest']} is already stored")
    return problems


def build(today: date, stored: Optional[dict], conn) -> tuple:
    metadata = build_metadata(fetch(), today)
    return metadata["months"][metadata["latest"]], metadata


def describe(m: dict) -> str:
    return f"${m['months'][m['latest']]:.1f}B annual rate in {m['latest']}, {len(m['months'])} months"


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
