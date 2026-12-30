"""Cross-border trade in industrial robots, by country and year, from UN Comtrade.

Customs code HS 847950 covers "industrial robots, not elsewhere specified or
included". Each country reports its own exports and imports to the UN, in US
dollars and units, so a year fills in as countries report, over a year or more.
The latest year is marked complete only once its reporters account for nearly
all of the year before's exports (COMPLETE_SHARE).

This measures trade across borders in one customs category. It is not the
number of robots installed, and robots made and installed in the same country,
such as most of China's, never appear in it.

Data: UN Comtrade public API (https://comtradeplus.un.org), free tier without a key.

    python -m app.ingestion.comtrade_robots                      # upsert into signals
    python -m app.ingestion.comtrade_robots --preview out.json   # write a file, no database
"""
import time
from datetime import date
from typing import Optional

from app.ingestion.agentic import get_json, run, shrank

API_URL = "https://comtradeapi.un.org/public/v1/preview/C/A/HS"
REPORTERS_URL = "https://comtradeapi.un.org/files/v1/app/reference/Reporters.json"
SOURCE_URL = "https://comtradeplus.un.org/TradeFlow?Frequency=A&Flows=X&CommodityCodes=847950"
SIGNAL_NAME = "robot_trade"
HS_CODE = "847950"
FIRST_YEAR = 2017
FLOWS = {"X": "exports", "M": "imports"}
# A year counts as complete once its reporters made this share of the year before's exports.
COMPLETE_SHARE = 0.95

# Limits outside which the data must be wrong.
MIN_REPORTERS = 40
MAX_SHRINKAGE = 0.20


def fetch_year(year: int, flow: str) -> list:
    page = get_json(API_URL, {"period": year, "cmdCode": HS_CODE, "flowCode": flow, "partnerCode": 0})
    return page.get("data") or []


def by_country(rows: list, names: dict) -> dict:
    """ISO3 code to {value (USD), units}, for rows that are a country's trade with the world."""
    out = {}
    for r in rows:
        if r.get("partnerCode") != 0 or r.get("cmdCode") != HS_CODE:
            continue
        code, value = r.get("reporterCode"), r.get("primaryValue")
        iso = names.get(code, {}).get("iso")
        if not iso or not value:
            continue
        units = r.get("qty") if r.get("qtyUnitCode") == 5 else None
        out[iso] = {"value": round(value), "units": round(units) if units else None}
    return out


def complete_years(years: dict) -> list:
    """Years whose reporters cover COMPLETE_SHARE of the year before's exports."""
    done, ordered = [], sorted(years)
    for prev, year in zip(ordered, ordered[1:]):
        before = years[prev]["exports"]
        total = sum(v["value"] for v in before.values())
        covered = sum(v["value"] for k, v in before.items() if k in years[year]["exports"])
        if total and covered / total >= COMPLETE_SHARE:
            done.append(year)
    return ordered[:1] + done


def build_metadata(years: dict, names: dict, today: date) -> dict:
    complete = complete_years(years)
    return {
        "as_of": today.isoformat(),
        "years": dict(sorted(years.items())),
        "complete_years": complete,
        "latest_complete": max(complete) if complete else None,
        "countries": {v["iso"]: v["name"] for v in names.values()},
        "hs_code": HS_CODE,
        "source": SOURCE_URL,
    }


def find_problems(metadata: dict, stored: Optional[dict]) -> list:
    problems = []
    latest = metadata["latest_complete"]
    if not latest:
        return ["no complete year"]
    reporters = len(metadata["years"][latest]["exports"])
    if reporters < MIN_REPORTERS:
        problems.append(f"only {reporters} exporters in {latest}")
    if stored and stored.get("latest_complete") == latest:
        old = sum(v["value"] for v in stored["years"][latest]["exports"].values())
        new = sum(v["value"] for v in metadata["years"][latest]["exports"].values())
        if shrank(new, old, MAX_SHRINKAGE):
            problems.append(f"{latest} exports fell from {old} to {new}")
    return problems


def build(today: date, stored: Optional[dict], conn) -> tuple:
    names = {r["reporterCode"]: {"iso": r.get("reporterCodeIsoAlpha3"), "name": r["text"]}
             for r in get_json(REPORTERS_URL)["results"] if not r.get("isGroup") and r.get("reporterCodeIsoAlpha3")}
    years = {}
    for year in range(FIRST_YEAR, today.year):
        flows = {}
        for code, key in FLOWS.items():
            flows[key] = by_country(fetch_year(year, code), names)
            # The free tier allows about one request a second.
            time.sleep(2)
        if flows["exports"]:
            years[str(year)] = flows
    metadata = build_metadata(years, names, today)
    latest = metadata["latest_complete"]
    total = sum(v["value"] for v in metadata["years"][latest]["exports"].values()) if latest else None
    return total, metadata


def describe(m: dict) -> str:
    y = m["latest_complete"]
    exports = m["years"][y]["exports"]
    top = sorted(exports, key=lambda k: -exports[k]["value"])[:3]
    return (f"years {min(m['years'])}-{max(m['years'])}, latest complete {y}: "
            f"${sum(v['value'] for v in exports.values()) / 1e9:.2f}B from {len(exports)} exporters, top {top}")


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
