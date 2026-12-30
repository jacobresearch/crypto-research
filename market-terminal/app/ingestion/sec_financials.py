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
COMPANIES = [
    {"ticker": "MSFT", "cik": "0000789019"},
    {"ticker": "AMZN", "cik": "0001018724"},
    {"ticker": "GOOGL", "cik": "0001652044"},
    {"ticker": "META", "cik": "0001326801"},
    {"ticker": "ORCL", "cik": "0001341439"},
    # Chip makers, for margins across the AI value chain.
    {"ticker": "NVDA", "cik": "0001045810"},
    {"ticker": "AMD", "cik": "0000002488"},
    {"ticker": "AVGO", "cik": "0001730168"},
    # US-listed robotics and automation companies, for the Robotics dashboard.
    {"ticker": "ISRG", "cik": "0001035267"},  # Intuitive Surgical: surgical robots
    {"ticker": "SYM", "cik": "0001837240"},  # Symbotic: warehouse automation
    {"ticker": "TER", "cik": "0000097210"},  # Teradyne: Universal Robots and MiR, with chip testing
    {"ticker": "ROK", "cik": "0001024478"},  # Rockwell Automation: factory control systems
    {"ticker": "CGNX", "cik": "0000851205"},  # Cognex: machine vision
]

# The us-gaap tag used for a given metric has changed over the years (e.g.
# ASC 606 adoption moved revenue off "Revenues" onto the newer tag around
# 2018). Try each alias per metric and ingest whichever concepts actually
# exist for a given company — nothing is renamed, the real SEC tag name is
# stored in the `concept` column as-is.
REVENUE_CONCEPTS = [
    "RevenueFromContractWithCustomerExcludingAssessedTax",
    "Revenues",
]
CAPEX_CONCEPTS = [
    "PaymentsToAcquirePropertyPlantAndEquipment",
    # Amazon uses this tag instead, and stopped using the one above around 2017.
    "PaymentsToAcquireProductiveAssets",
]
# For margins. Some companies report gross profit; others only the cost of
# revenue, under either tag, so gross profit is revenue minus that cost.
GROSS_PROFIT_CONCEPTS = ["GrossProfit"]
COST_OF_REVENUE_CONCEPTS = ["CostOfRevenue", "CostOfGoodsAndServicesSold"]
OPERATING_INCOME_CONCEPTS = ["OperatingIncomeLoss"]
CONCEPTS_OF_INTEREST = (
    REVENUE_CONCEPTS
    + CAPEX_CONCEPTS
    + GROSS_PROFIT_CONCEPTS
    + COST_OF_REVENUE_CONCEPTS
    + OPERATING_INCOME_CONCEPTS
)


def main():
    load_dotenv(ENV_PATH)
    database_url = os.environ["DATABASE_URL"]

    conn = psycopg2.connect(database_url)
    summary = []
    try:
        for company in COMPANIES:
            facts = fetch_company_facts(company["cik"])
            rows = dedupe_rows(
                build_rows(company["ticker"], company["cik"], facts, CONCEPTS_OF_INTEREST)
            )
            row_count = upsert_rows(conn, rows)
            concepts_found = sorted({r[2] for r in rows})
            summary.append((company["ticker"], row_count, concepts_found))
    finally:
        conn.close()

    print("SEC financials ingestion summary:")
    for ticker, row_count, concepts_found in summary:
        print(f"  {ticker}: {row_count} rows upserted — concepts: {', '.join(concepts_found)}")


if __name__ == "__main__":
    main()
