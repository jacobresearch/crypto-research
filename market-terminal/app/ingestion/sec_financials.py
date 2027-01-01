import os

import psycopg2
from dotenv import load_dotenv

from app.companies import for_dataset
from app.ingestion.sec_common import (
    ENV_PATH,
    build_rows,
    dedupe_rows,
    fetch_company_facts,
    upsert_rows,
)

# Companies and CIKs come from the company registry (app/config/companies.yaml):
# those with "sec_financials" in their datasets.
COMPANIES = for_dataset("sec_financials")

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
# For free cash flow. Some companies add "ContinuingOperations" to the tag.
OPERATING_CASH_FLOW_CONCEPTS = [
    "NetCashProvidedByUsedInOperatingActivities",
    "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations",
]
CONCEPTS_OF_INTEREST = (
    REVENUE_CONCEPTS
    + CAPEX_CONCEPTS
    + GROSS_PROFIT_CONCEPTS
    + COST_OF_REVENUE_CONCEPTS
    + OPERATING_INCOME_CONCEPTS
    + OPERATING_CASH_FLOW_CONCEPTS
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
