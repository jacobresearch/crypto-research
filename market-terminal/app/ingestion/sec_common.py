from pathlib import Path
from typing import Optional

import requests
from psycopg2.extras import execute_values

ENV_PATH = Path(__file__).resolve().parents[2] / ".env"

# SEC EDGAR requires a descriptive User-Agent with a real contact email on
# every request, or it blocks the request. See:
# https://www.sec.gov/os/webmaster-faq#developers
SEC_USER_AGENT = "MarketTerminal researchingchacko@gmail.com"

COMPANYFACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"

# 20-F/6-K cover foreign private issuers (annual/interim reports) that still
# tag facts under us-gaap, e.g. Webull.
VALID_FORMS = {"10-Q", "10-K", "20-F", "6-K"}

UPSERT_SQL = """
    INSERT INTO raw_sec_financials (
        ticker, cik, concept, fiscal_year, fiscal_period,
        start_date, end_date, filed_date, form, value, unit
    )
    VALUES %s
    ON CONFLICT (ticker, concept, start_date, end_date, form)
    DO UPDATE SET
        fiscal_year = EXCLUDED.fiscal_year,
        fiscal_period = EXCLUDED.fiscal_period,
        filed_date = EXCLUDED.filed_date,
        value = EXCLUDED.value,
        unit = EXCLUDED.unit,
        ingested_at = NOW();
"""


def fetch_company_facts(cik: str) -> dict:
    url = COMPANYFACTS_URL.format(cik=cik)
    response = requests.get(url, headers={"User-Agent": SEC_USER_AGENT}, timeout=30)
    response.raise_for_status()
    return response.json()


def _collect_concept_rows(ticker: str, cik: str, taxonomy: dict, concepts: list) -> list:
    rows = []
    for concept_name in concepts:
        concept = taxonomy.get(concept_name)
        if not concept:
            continue

        for unit_name, entries in concept.get("units", {}).items():
            for e in entries:
                if e.get("form") not in VALID_FORMS:
                    continue
                if e.get("start") is None or e.get("end") is None:
                    continue

                rows.append(
                    (
                        ticker,
                        cik,
                        concept_name,
                        e.get("fy"),
                        e.get("fp"),
                        e["start"],
                        e["end"],
                        e.get("filed"),
                        e.get("form"),
                        e.get("val"),
                        unit_name,
                    )
                )
    return rows


def build_rows(
    ticker: str,
    cik: str,
    facts: dict,
    concepts: list,
    ifrs_concepts: Optional[list] = None,
) -> list:
    usgaap = facts.get("facts", {}).get("us-gaap", {})
    rows = _collect_concept_rows(ticker, cik, usgaap, concepts)

    # Foreign private issuers (e.g. NU, BLSH, ETOR) tag facts under ifrs-full
    # instead of us-gaap and file 20-F/6-K rather than 10-K/10-Q. Only fall
    # back to IFRS concepts when the us-gaap lookup found nothing at all —
    # this must never change behavior for companies that already have
    # us-gaap data.
    if not rows and ifrs_concepts:
        ifrs = facts.get("facts", {}).get("ifrs-full", {})
        rows = _collect_concept_rows(ticker, cik, ifrs, ifrs_concepts)

    return rows


def dedupe_rows(rows: list) -> list:
    # SEC filings re-disclose prior periods as comparatives (e.g. a quarter's
    # figures reappear in the next filing's prior-year-comparative column),
    # so the same (concept, start, end, form) natural key can appear more
    # than once per company. Keep whichever was filed most recently.
    best = {}
    for row in rows:
        _, _, concept, _, _, start, end, filed, form, _, _ = row
        key = (concept, start, end, form)
        existing = best.get(key)
        if existing is None or (filed or "") >= (existing[7] or ""):
            best[key] = row
    return list(best.values())


def upsert_rows(conn, rows) -> int:
    if not rows:
        return 0
    with conn.cursor() as cur:
        execute_values(cur, UPSERT_SQL, rows)
    conn.commit()
    return len(rows)
