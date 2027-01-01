"""Hyperscalers' operating cash flow, capex and free cash flow, each quarter, from SEC filings.

Reads the quarterly figures app.ingestion.sec_financials stores and writes one
signal, hyperscaler_free_cash_flow, whose latest row holds every quarter for
each company and for the five together:

    operating cash flow   net cash provided by operating activities
    capex                 cash paid for property and equipment
    free cash flow        operating cash flow minus capex

Quarters are placed at the nearest calendar quarter end, so Microsoft's and
Oracle's fiscal quarters line up with the others. Finance leases, which some
companies use for part of their data centre build, are not in capex here.

    python -m app.signals.free_cash_flow
    python -m app.signals.free_cash_flow --preview out.json   # write a file, no database
"""
import argparse
import json
import os
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

import psycopg2
from dotenv import load_dotenv
from psycopg2.extras import Json

from app.signals.hyperscaler import (
    CAPEX_CONCEPTS,
    COMPANIES,
    nearest_calendar_quarter_end,
    resolve_multi_alias_series,
)

ENV_PATH = Path(__file__).resolve().parents[2] / ".env"
SIGNAL_NAME = "hyperscaler_free_cash_flow"
OPERATING_CASH_FLOW_CONCEPTS = [
    "NetCashProvidedByUsedInOperatingActivities",
    "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations",
]
START = date(2019, 1, 1)
NAMES = {"MSFT": "Microsoft", "AMZN": "Amazon", "GOOGL": "Alphabet", "META": "Meta", "ORCL": "Oracle"}

# A quarter's operating cash flow outside these, in US$ billions, must be a bad figure.
OCF_RANGE = (-50, 200)
# Microsoft's quarterly operating cash flow must sum to its reported fiscal year.
CHECK_TICKER = "MSFT"

UPSERT_SQL = """
    INSERT INTO signals (signal_name, date, value, metadata)
    VALUES (%s, %s, %s, %s)
    ON CONFLICT (signal_name, date)
    DO UPDATE SET value = EXCLUDED.value, metadata = EXCLUDED.metadata, calculated_at = NOW();
"""


def bn(v) -> float:
    return round(float(Decimal(v) / Decimal(1e9)), 3)


def by_calendar_quarter(series: dict) -> dict:
    """{end date: value} to {'2026-09-30': value}, from START on."""
    return {nearest_calendar_quarter_end(d).isoformat(): v for d, v in series.items() if d >= START}


def build_metadata(ocf: dict, capex: dict, today: date) -> dict:
    """ocf and capex: {ticker: {quarter: value}}. Quarters where a company lacks
    either figure are left out for it; the total covers quarters where all have both."""
    companies, quarters_all = {}, None
    for t in COMPANIES:
        qs = sorted(ocf.get(t, {}).keys() & capex.get(t, {}).keys())
        rows = {}
        for q in qs:
            o, c = bn(ocf[t][q]), bn(capex[t][q])
            if OCF_RANGE[0] <= o <= OCF_RANGE[1]:
                rows[q] = {"ocf": o, "capex": c, "fcf": round(o - c, 3)}
        companies[t] = {"name": NAMES[t], "quarters": rows}
        quarters_all = set(rows) if quarters_all is None else quarters_all & set(rows)
    total = {
        q: {k: round(sum(companies[t]["quarters"][q][k] for t in COMPANIES), 3) for k in ("ocf", "capex", "fcf")}
        for q in sorted(quarters_all or [])
    }
    latest = max(total) if total else None
    return {
        "as_of": today.isoformat(),
        "companies": companies,
        "total": total,
        "latest_quarter": latest,
        "unit": "US$ billions per quarter",
        "source": "https://www.sec.gov/edgar/search/",
    }


def check_annual(conn, quarters: dict) -> list:
    """Microsoft's four quarters against its 10-K fiscal-year figure, for recent years."""
    with conn.cursor() as cur:
        cur.execute(
            "SELECT start_date, end_date, value FROM raw_sec_financials WHERE ticker = %s AND concept = %s "
            "AND form = '10-K' AND end_date - start_date BETWEEN 350 AND 380 ORDER BY end_date DESC LIMIT 3;",
            (CHECK_TICKER, OPERATING_CASH_FLOW_CONCEPTS[0]),
        )
        years = cur.fetchall()
    problems = []
    for start, end, value in years:
        inside = [v for d, v in quarters.items() if start < d <= end]
        if len(inside) == 4 and abs(sum(inside) - value) > abs(value) * Decimal("0.005"):
            problems.append(f"{CHECK_TICKER} year to {end}: quarters sum to {sum(inside)}, 10-K says {value}")
    if not years:
        problems.append(f"no {CHECK_TICKER} annual operating cash flow to check against")
    return problems


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", metavar="FILE")
    args = parser.parse_args()
    load_dotenv(ENV_PATH)
    conn = psycopg2.connect(os.environ["DATABASE_URL"])
    try:
        raw_ocf = {t: resolve_multi_alias_series(conn, t, OPERATING_CASH_FLOW_CONCEPTS) for t in COMPANIES}
        raw_capex = {t: resolve_multi_alias_series(conn, t, CAPEX_CONCEPTS) for t in COMPANIES}
        problems = check_annual(conn, raw_ocf[CHECK_TICKER])
        metadata = build_metadata({t: by_calendar_quarter(s) for t, s in raw_ocf.items()},
                                  {t: by_calendar_quarter(s) for t, s in raw_capex.items()}, date.today())
        if not metadata["latest_quarter"]:
            problems.append("no quarter with all five companies' cash flow and capex")
        if problems:
            sys.exit(f"{SIGNAL_NAME} failed checks, nothing stored:\n  " + "\n  ".join(problems))
        latest = metadata["latest_quarter"]
        value = metadata["total"][latest]["fcf"]
        if args.preview:
            Path(args.preview).write_text(json.dumps([{"signal_name": SIGNAL_NAME, "date": latest, "value": value, "metadata": metadata}]))
        else:
            with conn.cursor() as cur:
                cur.execute(UPSERT_SQL, (SIGNAL_NAME, latest, value, Json(metadata)))
            conn.commit()
    finally:
        conn.close()
    t = metadata["total"][latest]
    print(f"{SIGNAL_NAME}: {latest} operating cash flow ${t['ocf']:.1f}B, capex ${t['capex']:.1f}B, "
          f"free cash flow ${t['fcf']:.1f}B; {len(metadata['total'])} quarters")


if __name__ == "__main__":
    main()
