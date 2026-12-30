"""Quarterly robot orders, production and shipments in Japan, from the Japan Robot Association.

JARA publishes each quarter's results for its member companies as an Excel
workbook (https://www.jara.jp/e/data/quarterly.html). Each workbook gives the
quarter and the same quarter a year earlier:

- orders and production, in units and million yen;
- shipments, domestic and export, in units and million yen;
- shipments by application, such as welding or assembly, in units.

Later workbooks may restate the year-earlier quarter, so workbooks are read
oldest first and a later figure replaces an earlier one. The quarterly figures
cover JARA members only; its annual figures, which include non-members, are a
different series and are not mixed in here. Workbooks before 2025 are PDFs only.

Data: Japan Robot Association, quarterly statistics.

    python -m app.ingestion.jara_robots                      # upsert into signals
    python -m app.ingestion.jara_robots --preview out.json   # write a file, no database
"""
import io
import re
from datetime import date
from typing import Optional

import requests

from app.ingestion.agentic import run, shrank

PAGE_URL = "https://www.jara.jp/e/data/quarterly.html"
FILE_BASE = "https://www.jara.jp/e/data/"
SIGNAL_NAME = "jara_robot_statistics"
QUARTERS = {"January-March": 1, "April-June": 2, "July-September": 3, "October-December": 4}
LINK = re.compile(r'href="(dl/quarter/((?:January-March|April-June|July-September|October-December))-(20\d\d)[^"]*\.xlsx)"', re.I)

# Limits outside which the data must be wrong.
MIN_QUARTERS = 6
MAX_SHRINKAGE = 0.10


def workbooks() -> list:
    """(year, quarter, url), oldest first. A revised file ("re1") replaces the original."""
    page = requests.get(PAGE_URL, timeout=60)
    page.raise_for_status()
    found = {}
    for href, name, year in LINK.findall(page.text):
        key = (int(year), QUARTERS[name])
        # Prefer the latest revision: "re2" over "re1" over the original.
        if key not in found or href > found[key]:
            found[key] = href
    return [(y, q, FILE_BASE + href) for (y, q), href in sorted(found.items())]


def numbers(row) -> list:
    return [float(v) for v in row if isinstance(v, (int, float)) and v == v]


def label(value) -> str:
    return str(value).replace("\u3000", " ").strip() if isinstance(value, str) else ""


def parse(content: bytes) -> dict:
    """{"current": {...}, "prior": {...}} for one workbook."""
    import pandas as pd

    sheets = pd.read_excel(io.BytesIO(content), sheet_name=None, header=None)
    apps, industries = sheets["Applications"], sheets["Industries"]
    out = {"current": {}, "prior": {}}

    def pair(frame, row: int, key: str):
        prior, current = numbers(frame.iloc[row].tolist())[:2]
        out["prior"][key], out["current"][key] = round(prior, 1), round(current, 1)

    rows = [label(v) for v in apps.iloc[:, 0]]
    for name, key in (("Orders", "orders"), ("Production", "production")):
        i = rows.index(name)
        pair(apps, i, f"{key}_units")
        pair(apps, i + 1, f"{key}_yen_m")

    # Applications: top-level rows have their name in the first column; the
    # three numbers before and after are domestic, export and total.
    start = next(i for i, r in enumerate(rows) if "Plastic" in r)
    for i in range(start, len(rows)):
        name = rows[i]
        if not name:
            continue
        if name.lower().startswith(("total", "grand", "note")):
            break
        values = numbers(apps.iloc[i].tolist())
        if len(values) >= 6:
            out["prior"].setdefault("applications", {})[name] = values[2]
            out["current"].setdefault("applications", {})[name] = values[5]

    labels = [label(industries.iloc[i, 1]) or label(industries.iloc[i, 0]) for i in range(len(industries))]
    for name, key in (("Total domestic", "domestic"), ("Export", "export"), ("Grand total", "shipments")):
        i = next(n for n, l in enumerate(labels) if l.startswith(name))
        pair(industries, i, f"{key}_units")
        # The yen row is the next one with numbers.
        j = next(n for n in range(i + 1, i + 4) if label(industries.iloc[n, 2]).startswith("(million"))
        pair(industries, j, f"{key}_yen_m")
    return out


def build_metadata(quarters: dict, today: date) -> dict:
    ordered = dict(sorted(quarters.items()))
    for q in ordered.values():
        if q.get("production_units"):
            q["book_to_bill"] = round(q["orders_units"] / q["production_units"], 3)
        if q.get("shipments_units"):
            q["yen_m_per_unit"] = round(q["shipments_yen_m"] / q["shipments_units"], 3)
            q["export_share"] = round(q["export_units"] / q["shipments_units"] * 100, 1)
    return {"as_of": today.isoformat(), "quarters": ordered, "latest": max(ordered) if ordered else None,
            "source": PAGE_URL}


def find_problems(metadata: dict, stored: Optional[dict]) -> list:
    problems = []
    quarters = metadata["quarters"]
    if len(quarters) < MIN_QUARTERS:
        problems.append(f"only {len(quarters)} quarters")
    for k, q in quarters.items():
        for field in ("orders_units", "production_units", "shipments_units"):
            if not 1_000 < q.get(field, 0) < 1_000_000:
                problems.append(f"{k} {field}: {q.get(field)}")
        if q.get("shipments_units") and abs(q["domestic_units"] + q["export_units"] - q["shipments_units"]) > 2:
            problems.append(f"{k}: domestic and export shipments do not add up to the total")
    if stored and shrank(len(quarters), len(stored.get("quarters", {})), MAX_SHRINKAGE):
        problems.append(f"quarters fell from {len(stored['quarters'])} to {len(quarters)}")
    return problems


def build(today: date, stored: Optional[dict], conn) -> tuple:
    quarters = {}
    for year, quarter, url in workbooks():
        response = requests.get(url, timeout=120)
        response.raise_for_status()
        parsed = parse(response.content)
        # A later workbook's figures replace earlier ones, for both quarters it covers.
        quarters[f"{year - 1}-Q{quarter}"] = {**quarters.get(f"{year - 1}-Q{quarter}", {}), **parsed["prior"]}
        quarters[f"{year}-Q{quarter}"] = {**quarters.get(f"{year}-Q{quarter}", {}), **parsed["current"]}
    metadata = build_metadata(quarters, today)
    return metadata["quarters"][metadata["latest"]]["orders_units"], metadata


def describe(m: dict) -> str:
    q = m["quarters"][m["latest"]]
    return (f"{len(m['quarters'])} quarters to {m['latest']}: orders {q['orders_units']:,.0f}, "
            f"production {q['production_units']:,.0f}, book-to-bill {q['book_to_bill']}")


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
