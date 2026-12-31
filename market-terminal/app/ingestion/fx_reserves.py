"""The currencies central banks hold their foreign exchange reserves in, each quarter since 1999.

Shares of allocated reserves: those whose currency central banks report to the
IMF, which by now is nearly all of them. The US dollar's share is the most
direct measure of its role as the world's reserve currency.

Data: IMF, Currency Composition of Official Foreign Exchange Reserves (COFER),
through the IMF's public SDMX API. Free, no key.

    python -m app.ingestion.fx_reserves                      # upsert into signals
    python -m app.ingestion.fx_reserves --preview out.json   # write a file, no database
"""
import csv
import io
import time
from datetime import date
from typing import Optional

import requests

from app.ingestion.agentic import run

# World, allocated reserves, share of total, quarterly.
SHARES_URL = "https://api.imf.org/external/sdmx/3.0/data/dataflow/IMF.STA/COFER/+/G001.AFXRA.*.SHRO_PT.Q"
# World, allocated and total reserves, US dollars, quarterly.
VALUES_URL = "https://api.imf.org/external/sdmx/3.0/data/dataflow/IMF.STA/COFER/+/G001.AFXRA+TFXRA.CI_T.NV_USD.Q"
CSV_HEADERS = {"Accept": "application/vnd.sdmx.data+csv;version=2.0.0"}
SOURCE_URL = "https://data.imf.org/en/datasets/IMF.STA:COFER"
SIGNAL_NAME = "fx_reserve_composition"

# Currencies charted on their own. Everything else, including the pre-euro
# currencies and the IMF's own "other currencies", is grouped as Other.
CURRENCIES = {
    "CI_USD": "US dollar",
    "CI_EUR": "Euro",
    "CI_JPY": "Japanese yen",
    "CI_GBP": "Pound sterling",
    "CI_CNY": "Chinese renminbi",
}
OTHER = "Other"

# Limits outside which the download must be wrong.
MIN_QUARTERS = 100
# COFER is published about three months after each quarter ends.
MAX_AGE_DAYS = 300
SUM_TOLERANCE = 0.5
USD_RANGE = (40, 80)
MAX_QUARTERLY_CHANGE = 5

ATTEMPTS = 4
TIMEOUT_SECONDS = 120


def get_csv(url: str) -> list:
    for attempt in range(1, ATTEMPTS + 1):
        try:
            response = requests.get(url, headers=CSV_HEADERS, timeout=TIMEOUT_SECONDS)
            response.raise_for_status()
            rows = list(csv.DictReader(io.StringIO(response.content.decode("utf-8-sig"))))
            if not rows or "OBS_VALUE" not in rows[0]:
                raise ValueError(f"Unexpected IMF response: {response.text[:300]}")
            return rows
        except (requests.RequestException, ValueError):
            if attempt == ATTEMPTS:
                raise
            time.sleep(10 * attempt)


def parse_shares(rows: list) -> dict:
    """Quarter ("2026-Q3") to {currency name: share}, with the rest grouped as Other."""
    quarters = {}
    for row in rows:
        if not row["OBS_VALUE"] or row["FXR_CURRENCY"] == "CI_T":
            continue
        name = CURRENCIES.get(row["FXR_CURRENCY"], OTHER)
        shares = quarters.setdefault(row["TIME_PERIOD"], {})
        shares[name] = shares.get(name, 0) + float(row["OBS_VALUE"])
    return {q: {k: round(v, 2) for k, v in s.items()} for q, s in sorted(quarters.items())}


def parse_values(rows: list) -> dict:
    """Quarter to {"allocated": US$, "total": US$}."""
    keys = {"AFXRA": "allocated", "TFXRA": "total"}
    quarters = {}
    for row in rows:
        if row["OBS_VALUE"]:
            quarters.setdefault(row["TIME_PERIOD"], {})[keys[row["INDICATOR"]]] = float(row["OBS_VALUE"])
    return quarters


def quarter_end(q: str) -> date:
    year, n = int(q[:4]), int(q[-1])
    return date(year, 12, 31) if n == 4 else date(year, n * 3 + 1, 1)


def build_metadata(shares: dict, values: dict, today: date) -> dict:
    return {
        "as_of": today.isoformat(),
        "quarters": shares,
        "latest": max(shares),
        "reserves_usd": {q: values[q] for q in sorted(values) if q in shares},
        "currencies": list(CURRENCIES.values()) + [OTHER],
        "source": SOURCE_URL,
    }


def find_problems(metadata: dict, stored: Optional[dict], today: Optional[date] = None) -> list:
    today = today or date.today()
    quarters = metadata["quarters"]
    problems = []
    if len(quarters) < MIN_QUARTERS:
        problems.append(f"only {len(quarters)} quarters")
    if (today - quarter_end(metadata["latest"])).days > MAX_AGE_DAYS:
        problems.append(f"latest quarter is {metadata['latest']}")
    for q, shares in quarters.items():
        if abs(sum(shares.values()) - 100) > SUM_TOLERANCE:
            problems.append(f"{q}: shares sum to {sum(shares.values()):.2f}")
        usd = shares.get("US dollar")
        if usd is None or not USD_RANGE[0] < usd < USD_RANGE[1]:
            problems.append(f"{q}: US dollar share is {usd}")
    ordered = sorted(quarters)
    for previous, q in zip(ordered, ordered[1:]):
        jump = abs(quarters[q].get("US dollar", 0) - quarters[previous].get("US dollar", 0))
        if jump > MAX_QUARTERLY_CHANGE:
            problems.append(f"{q}: US dollar share moved {jump:.1f} points in a quarter")
    if stored and metadata["latest"] < stored.get("latest", ""):
        problems.append(f"IMF now ends at {metadata['latest']}, but {stored['latest']} is already stored")
    return problems


def build(today: date, stored: Optional[dict], conn) -> tuple:
    metadata = build_metadata(parse_shares(get_csv(SHARES_URL)), parse_values(get_csv(VALUES_URL)), today)
    return metadata["quarters"][metadata["latest"]].get("US dollar"), metadata


def describe(m: dict) -> str:
    latest = m["quarters"][m["latest"]]
    return f"US dollar {latest['US dollar']:.1f}% of allocated reserves in {m['latest']}, {len(m['quarters'])} quarters"


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
