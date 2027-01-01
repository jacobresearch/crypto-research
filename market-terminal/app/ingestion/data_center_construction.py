"""US spending on building data centres, each month since 2014.

The value of private construction put in place on data centres, at a seasonally
adjusted annual rate, beside general offices, manufacturing and all private
nonresidential building for comparison. It counts the buildings and their
electrical and mechanical systems, not the servers and racks inside.

Census publishes data centres only in its detailed private construction
spreadsheet, not on FRED, so this reads that file.

Data: US Census Bureau, Value of Construction Put in Place, private construction
time series (https://www.census.gov/construction/c30/historical_data.html).

    python -m app.ingestion.data_center_construction                      # upsert into signals
    python -m app.ingestion.data_center_construction --preview out.json   # write a file, no database
"""
import io
import time
from datetime import date, datetime
from typing import Optional

import requests

from app.ingestion.agentic import run

FILE_URL = "https://www.census.gov/construction/c30/xlsx/privsatime.xlsx"
SOURCE_URL = "https://www.census.gov/construction/c30/historical_data.html"
SIGNAL_NAME = "us_data_center_construction"
HEADERS = {"User-Agent": "Mozilla/5.0 (research data import)"}

# Spreadsheet column name -> key stored. Data center and General are the two
# parts of Census's Office category.
COLUMNS = {
    "Data center": "data_centers",
    "General": "general_office",
    "Manufacturing": "manufacturing",
    "Nonresidential": "nonresidential",
}

# Limits outside which the download must be wrong.
MIN_MONTHS = 100
# Each month is published about five weeks after it ends.
MAX_AGE_DAYS = 120
# US$ billions, annual rate.
DATA_CENTER_RANGE = (1, 1000)
MAX_MONTHLY_CHANGE = 0.35
# Months the jump check covers: the early series was small, and moved more month to month.
CHECK_RECENT_MONTHS = 36


def fetch() -> bytes:
    for attempt in range(1, 4):
        try:
            res = requests.get(FILE_URL, headers=HEADERS, timeout=90)
            res.raise_for_status()
            return res.content
        except requests.RequestException:
            if attempt == 3:
                raise
            time.sleep(15 * attempt)


def month_of(label) -> Optional[str]:
    """'Oct-26p' or 'Jan-14' (p preliminary, r revised) to '2026-10'."""
    if isinstance(label, datetime):
        return label.strftime("%Y-%m")
    if not isinstance(label, str):
        return None
    text = label.strip().rstrip("pr")
    try:
        return datetime.strptime(text, "%b-%y").strftime("%Y-%m")
    except ValueError:
        return None


def parse(rows: list) -> tuple:
    """Rows of the sheet to ({month: {key: US$ billions}}, preliminary months)."""
    header_at = next((i for i, r in enumerate(rows) if r and r[0] == "Date"), None)
    if header_at is None:
        raise ValueError("no header row starting with 'Date'")
    header = [str(c).strip() if c is not None else "" for c in rows[header_at]]
    # The first column with each name: later columns reuse names like "General".
    index = {}
    for i, name in enumerate(header):
        if name in COLUMNS and COLUMNS[name] not in index:
            index[COLUMNS[name]] = i
    missing = set(COLUMNS.values()) - set(index)
    if missing:
        raise ValueError(f"columns not found: {sorted(missing)}; header is {header[:30]}")
    months, preliminary = {}, []
    for r in rows[header_at + 1:]:
        m = month_of(r[0] if r else None)
        if not m:
            continue
        values = {k: r[i] for k, i in index.items()}
        if not isinstance(values["data_centers"], (int, float)):
            continue
        months[m] = {k: round(v / 1000, 3) for k, v in values.items() if isinstance(v, (int, float))}
        if isinstance(r[0], str) and r[0].strip().endswith("p"):
            preliminary.append(m)
    return dict(sorted(months.items())), sorted(preliminary)


def build_metadata(months: dict, preliminary: list, today: date) -> dict:
    latest = max(months)
    return {
        "as_of": today.isoformat(),
        "months": months,
        "latest_month": latest,
        "latest": months[latest],
        "preliminary": preliminary,
        "unit": "US$ billions, seasonally adjusted annual rate",
        "source": SOURCE_URL,
    }


def find_problems(metadata: dict, stored: Optional[dict], today: Optional[date] = None) -> list:
    today = today or date.today()
    problems = []
    months = metadata["months"]
    if len(months) < MIN_MONTHS:
        problems.append(f"only {len(months)} months")
    latest = date.fromisoformat(metadata["latest_month"] + "-01")
    if (today - latest).days > MAX_AGE_DAYS:
        problems.append(f"latest month is {metadata['latest_month']}")
    low, high = DATA_CENTER_RANGE
    if not low <= metadata["latest"]["data_centers"] <= high:
        problems.append(f"data centres at ${metadata['latest']['data_centers']}B")
    keys = sorted(months)[-CHECK_RECENT_MONTHS:]
    for a, b in zip(keys, keys[1:]):
        x, y = months[a]["data_centers"], months[b]["data_centers"]
        if x and abs(y / x - 1) > MAX_MONTHLY_CHANGE:
            problems.append(f"data centres moved {y / x - 1:+.0%} from {a} to {b}")
    return problems


def build(today: date, stored: Optional[dict], conn) -> tuple:
    import openpyxl

    book = openpyxl.load_workbook(io.BytesIO(fetch()), read_only=True, data_only=True)
    rows = list(book.worksheets[0].iter_rows(values_only=True))
    months, preliminary = parse(rows)
    metadata = build_metadata(months, preliminary, today)
    return metadata["latest"]["data_centers"], metadata


def describe(m: dict) -> str:
    latest = m["latest"]
    return (f"data centres ${latest['data_centers']:.1f}B annual rate in {m['latest_month']}, "
            f"{latest['data_centers'] / latest['nonresidential'] * 100:.1f}% of private nonresidential; "
            f"{len(m['months'])} months")


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
