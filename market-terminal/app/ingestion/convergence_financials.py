import os

import psycopg2
from dotenv import load_dotenv

from app.ingestion.sec_common import (
    ENV_PATH,
    build_rows,
    dedupe_rows,
    fetch_company_facts,
    upsert_rows,
)

# CIKs looked up once via https://www.sec.gov/files/company_tickers.json —
# these are static identifiers, no need to re-resolve them on every run.
# BLSH, ETOR, and BULL IPO'd in 2025 — expect very little history for them,
# not a bug.
COMPANIES = [
    {"ticker": "IBKR", "cik": "0001381197"},
    {"ticker": "SCHW", "cik": "0000316709"},
    {"ticker": "HOOD", "cik": "0001783879"},
    {"ticker": "COIN", "cik": "0001679788"},
    {"ticker": "BLSH", "cik": "0001872195"},
    {"ticker": "ETOR", "cik": "0001493318"},
    {"ticker": "BULL", "cik": "0001866364"},
    {"ticker": "PYPL", "cik": "0001633917"},
    {"ticker": "NU", "cik": "0001691493"},
    {"ticker": "GEMI", "cik": "0002055592"},
]

# Only revenue is relevant for this group (brokers/exchanges/fintechs, not
# capex-heavy infrastructure plays) — same alias resolution as sec_financials.py.
REVENUE_CONCEPTS = [
    "RevenueFromContractWithCustomerExcludingAssessedTax",
    "Revenues",
    # Webull (BULL) uses the "Including" variant instead.
    "RevenueFromContractWithCustomerIncludingAssessedTax",
]

# NU, BLSH, and ETOR are foreign private issuers that tag facts under
# ifrs-full instead of us-gaap (annual/interim 20-F/6-K reports). Note:
# for exchange-model businesses (BLSH, ETOR) this generic "Revenue" figure
# may include gross trading volume rather than net revenue comparable to
# the other companies in this group — included per explicit request, but
# treat cross-company comparisons involving BLSH/ETOR with caution.
IFRS_REVENUE_CONCEPTS = ["Revenue"]


def main():
    load_dotenv(ENV_PATH)
    database_url = os.environ["DATABASE_URL"]

    conn = psycopg2.connect(database_url)
    summary = []
    try:
        for company in COMPANIES:
            facts = fetch_company_facts(company["cik"])
            rows = dedupe_rows(
                build_rows(
                    company["ticker"],
                    company["cik"],
                    facts,
                    REVENUE_CONCEPTS,
                    ifrs_concepts=IFRS_REVENUE_CONCEPTS,
                )
            )
            row_count = upsert_rows(conn, rows)
            concepts_found = sorted({r[2] for r in rows})
            summary.append((company["ticker"], row_count, concepts_found))
    finally:
        conn.close()

    print("Convergence financials ingestion summary:")
    for ticker, row_count, concepts_found in summary:
        concepts_str = ", ".join(concepts_found) if concepts_found else "none found"
        print(f"  {ticker}: {row_count} rows upserted — concepts: {concepts_str}")


if __name__ == "__main__":
    main()
