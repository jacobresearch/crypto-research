"""The company registry (roadmap item 4.1): one record per company, for every importer.

    from app.companies import for_dataset, cik_of, in_category
    for company in for_dataset("sec_financials"): ...   # [{"ticker", "cik", ...}]

    python -m app.run app.companies      # check against EDGAR and sync to the database

The registry lives in app/config/companies.yaml. A company has one record however
many narratives it feeds: Amazon is tagged ai, robotics and payments. Its
`datasets` list says which importers cover it, so bringing a company into an
import is a one-line change there.

Syncing reads each SEC filer's record from EDGAR, checks the ticker belongs to
that CIK, fills in the fiscal year end and the SEC's name and industry, and
writes the registry to the companies table for pages and agents to query. A
ticker that doesn't match its CIK fails the sync, so a typo can't feed one
company's filings into another's record.
"""
import time
from functools import lru_cache
from pathlib import Path
from typing import Optional

REGISTRY_PATH = Path(__file__).resolve().parent / "config/companies.yaml"
SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik}.json"
REQUEST_PAUSE_SECONDS = 0.2

SCHEMA_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS companies (
        ticker TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        cik TEXT,
        listing TEXT,
        fiscal_year_end TEXT,
        categories TEXT[] NOT NULL DEFAULT '{}',
        datasets TEXT[] NOT NULL DEFAULT '{}',
        ir_url TEXT,
        sec_name TEXT,
        sec_tickers TEXT[],
        sec_industry TEXT,
        checked_at TIMESTAMPTZ,
        updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    );
    """,
    "CREATE INDEX IF NOT EXISTS companies_categories ON companies USING GIN (categories);",
]


@lru_cache(maxsize=1)
def load() -> tuple:
    import yaml
    companies = yaml.safe_load(REGISTRY_PATH.read_text())["companies"]
    seen = set()
    for c in companies:
        if c["ticker"] in seen:
            raise ValueError(f"{c['ticker']} is in the registry twice")
        seen.add(c["ticker"])
        c["cik"] = str(c.get("cik") or "")
        if c["cik"] and (len(c["cik"]) != 10 or not c["cik"].isdigit()):
            raise ValueError(f"{c['ticker']}: CIK must be 10 digits, got {c['cik']!r}")
        c.setdefault("categories", [])
        c.setdefault("datasets", [])
    return tuple(companies)


def by_ticker(ticker: str) -> dict:
    for c in load():
        if c["ticker"] == ticker:
            return c
    raise KeyError(f"{ticker} is not in the company registry")


def cik_of(ticker: str) -> str:
    cik = by_ticker(ticker)["cik"]
    if not cik:
        raise KeyError(f"{ticker} has no SEC CIK in the registry")
    return cik


def for_dataset(dataset: str) -> list:
    """Companies an importer covers, in registry order, as dicts with at least ticker and cik."""
    return [dict(c) for c in load() if dataset in c["datasets"]]


def in_category(category: str) -> list:
    return [dict(c) for c in load() if category in c["categories"]]


def check_against_sec(company: dict, submissions: dict) -> Optional[str]:
    """A problem with the registry entry, judged from EDGAR's record for its CIK, or None."""
    tickers = [t.upper() for t in submissions.get("tickers") or []]
    if tickers and company["ticker"].upper() not in tickers:
        return f"{company['ticker']}: CIK {company['cik']} belongs to {submissions.get('name')} ({', '.join(tickers)})"
    return None


def main() -> None:
    from psycopg2.extras import execute_values

    from app.ingestion.agentic import connect
    from app.ingestion.sec_common import SEC_USER_AGENT
    import requests

    problems, rows = [], []
    for c in load():
        sec = {}
        if c["cik"]:
            time.sleep(REQUEST_PAUSE_SECONDS)
            response = requests.get(SUBMISSIONS_URL.format(cik=c["cik"]), headers={"User-Agent": SEC_USER_AGENT}, timeout=30)
            response.raise_for_status()
            sec = response.json()
            problem = check_against_sec(c, sec)
            if problem:
                problems.append(problem)
        rows.append((
            c["ticker"], c["name"], c["cik"] or None, c.get("listing"),
            str(c.get("fiscal_year_end") or "") or sec.get("fiscalYearEnd"),
            c["categories"], c["datasets"], c.get("ir_url") or None,
            sec.get("name"), sec.get("tickers"), sec.get("sicDescription"),
        ))
    if problems:
        raise SystemExit("Registry does not match EDGAR, nothing synced:\n  " + "\n  ".join(problems))

    conn = connect()
    try:
        with conn.cursor() as cur:
            for statement in SCHEMA_STATEMENTS:
                cur.execute(statement)
            execute_values(cur, """
                INSERT INTO companies (ticker, name, cik, listing, fiscal_year_end, categories, datasets, ir_url,
                                       sec_name, sec_tickers, sec_industry, checked_at)
                VALUES %s
                ON CONFLICT (ticker) DO UPDATE SET
                    name = EXCLUDED.name, cik = EXCLUDED.cik, listing = EXCLUDED.listing,
                    fiscal_year_end = EXCLUDED.fiscal_year_end, categories = EXCLUDED.categories,
                    datasets = EXCLUDED.datasets, ir_url = EXCLUDED.ir_url, sec_name = EXCLUDED.sec_name,
                    sec_tickers = EXCLUDED.sec_tickers, sec_industry = EXCLUDED.sec_industry,
                    checked_at = EXCLUDED.checked_at, updated_at = NOW();
            """, rows, template="(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())")
            # Companies taken out of the registry leave the table too.
            cur.execute("DELETE FROM companies WHERE NOT (ticker = ANY(%s));", ([r[0] for r in rows],))
        conn.commit()
    finally:
        conn.close()
    filers = sum(1 for r in rows if r[2])
    print(f"Synced {len(rows)} companies ({filers} SEC filers checked against EDGAR).")


if __name__ == "__main__":
    main()
