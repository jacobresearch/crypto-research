"""Cyber incidents at banks and related institutions, counted by month.

One record in the register is one confirmed incident at one institution, dated
by its first official disclosure ("Made public"). A supplier breach disclosed
by several institutions is a record for each.

Data: Bank Incidents register (https://bankincidents.org), CC BY 4.0. Free, no key.

    python -m app.ingestion.bank_incidents                      # upsert into signals
    python -m app.ingestion.bank_incidents --preview out.json   # write a file, no database
"""
import csv
import io
import time
from collections import Counter
from datetime import date
from typing import Optional

import requests

from app.ingestion.agentic import ATTEMPTS, TIMEOUT_SECONDS, run, shrank

CSV_URL = "https://bankincidents.org/data/bankincidents.csv"
SOURCE_URL = "https://bankincidents.org"
SIGNAL_NAME = "bank_incidents"

DATE_COLUMN = "Made public"
TYPE_COLUMN = "Type"
COUNTRY_COLUMN = "Country"
TYPES = ["Data breach", "Services down", "Money stolen"]

# Limits outside which the download must be wrong.
MIN_RECORDS = 400
# Records can be merged or withdrawn, but not this many between two daily imports.
MAX_SHRINKAGE = 0.1


def get_csv(url: str = CSV_URL) -> str:
    for attempt in range(1, ATTEMPTS + 1):
        try:
            response = requests.get(url, timeout=TIMEOUT_SECONDS, headers={"User-Agent": "market-terminal"})
            response.raise_for_status()
            return response.content.decode("utf-8-sig")
        except requests.RequestException:
            if attempt == ATTEMPTS:
                raise
            time.sleep(10 * attempt)


def parse(text: str) -> list:
    rows = list(csv.DictReader(io.StringIO(text)))
    if rows and DATE_COLUMN not in rows[0]:
        raise ValueError(f"No '{DATE_COLUMN}' column; columns are {list(rows[0])}")
    return rows


def types_of(row: dict) -> list:
    """A record can have several types, separated by semicolons."""
    return [t.strip() for t in (row.get(TYPE_COLUMN) or "").split(";") if t.strip()]


def build_metadata(rows: list, today: date) -> dict:
    dated = [r for r in rows if (r.get(DATE_COLUMN) or "")[:4].isdigit()]
    months = Counter(r[DATE_COLUMN][:7] for r in dated)
    types = {}
    for r in dated:
        month = types.setdefault(r[DATE_COLUMN][:7], Counter())
        month.update(types_of(r))
    first, last = min(months), max(months)
    # Every month from the first, so a month with none shows as zero.
    keys, y, m = [], int(first[:4]), int(first[5:])
    while f"{y:04d}-{m:02d}" <= max(last, today.isoformat()[:7]):
        keys.append(f"{y:04d}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return {
        "as_of": today.isoformat(),
        "months": {k: months.get(k, 0) for k in keys},
        "types": {k: {t: types.get(k, Counter()).get(t, 0) for t in TYPES} for k in keys},
        "total": len(dated),
        "undated": len(rows) - len(dated),
        "countries": len({r.get(COUNTRY_COLUMN) for r in dated if r.get(COUNTRY_COLUMN)}),
        # The current month is still being reported.
        "partial_month": today.isoformat()[:7],
        "source": SOURCE_URL,
    }


def find_problems(metadata: dict, stored: Optional[dict], today: Optional[date] = None) -> list:
    today = today or date.today()
    problems = []
    if metadata["total"] < MIN_RECORDS:
        problems.append(f"only {metadata['total']} dated records")
    if max(metadata["months"]) > today.isoformat()[:7]:
        problems.append(f"records dated after this month, up to {max(metadata['months'])}")
    if stored and shrank(metadata["total"], stored.get("total"), MAX_SHRINKAGE):
        problems.append(f"records fell from {stored['total']} to {metadata['total']}")
    return problems


def build(today: date, stored: Optional[dict], conn) -> tuple:
    metadata = build_metadata(parse(get_csv()), today)
    return metadata["total"], metadata


def describe(m: dict) -> str:
    latest = max(m["months"])
    return f"{m['total']} incidents in {m['countries']} countries; {m['months'][latest]} so far in {latest}"


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
