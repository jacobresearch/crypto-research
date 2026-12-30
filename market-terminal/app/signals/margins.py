"""Capex as a share of revenue, and gross and operating margins, from SEC filings.

Reads the quarterly figures app.ingestion.sec_financials stores and writes one
signal per company and measure, each quarter's value in percent:

    capex_to_revenue_{ticker}      capex ÷ revenue, for the hyperscalers
    capex_to_revenue_agg           the same for Microsoft, Amazon, Alphabet and Meta together
    gross_margin_{ticker}          gross profit ÷ revenue
    operating_margin_{ticker}      operating income ÷ revenue

for the hyperscalers, the chip makers and the robotics companies.

Gross profit is the reported figure where a company gives one, and revenue
minus cost of revenue where it does not. Oracle reports neither, so it has no
gross margin.

    python -m app.signals.margins
"""
import os
import sys
from decimal import Decimal
from pathlib import Path

import psycopg2
from dotenv import load_dotenv
from psycopg2.extras import Json

from app.signals.hyperscaler import (
    AGG_COMPANIES,
    CAPEX_CONCEPTS,
    COMPANIES as HYPERSCALERS,
    REVENUE_CONCEPTS,
    build_aggregate_series,
    resolve_multi_alias_series,
    upsert_signal_rows,
)

ENV_PATH = Path(__file__).resolve().parents[2] / ".env"

CHIP_MAKERS = ["NVDA", "AMD", "AVGO"]
ROBOTICS = ["ISRG", "SYM", "TER", "ROK", "CGNX"]
MARGIN_COMPANIES = HYPERSCALERS + CHIP_MAKERS + ROBOTICS

GROSS_PROFIT_CONCEPTS = ["GrossProfit"]
COST_OF_REVENUE_CONCEPTS = ["CostOfRevenue", "CostOfGoodsAndServicesSold"]
OPERATING_INCOME_CONCEPTS = ["OperatingIncomeLoss"]

# Percentages outside these must come from a bad figure, and are skipped.
CAPEX_SHARE_RANGE = (0, 200)
MARGIN_RANGE = (-100, 100)

# Microsoft reports gross profit and cost of revenue both, so revenue minus cost
# must match its gross profit: a check that the two ways of getting there agree.
CHECK_TICKER = "MSFT"
CHECK_TOLERANCE = Decimal("0.005")
# Recent quarters only: old filings were sometimes restated under other tags.
CHECK_QUARTERS = 8


def gross_profit_series(gross: dict, revenue: dict, cost: dict) -> dict:
    """Reported gross profit where there is one, else revenue minus cost of revenue."""
    derived = {d: revenue[d] - cost[d] for d in revenue.keys() & cost.keys()}
    return {**derived, **gross}


def ratio_series(numerator: dict, denominator: dict, limits: tuple) -> dict:
    """Quarter end to numerator ÷ denominator in percent, with both parts, where both
    exist for the same quarter and the result is within `limits`."""
    out = {}
    for d in sorted(numerator.keys() & denominator.keys()):
        if not denominator[d]:
            continue
        pct = float(Decimal(numerator[d]) / Decimal(denominator[d]) * 100)
        if limits[0] <= pct <= limits[1]:
            out[d] = (pct, numerator[d], denominator[d])
    return out


def signal_rows(signal_name: str, series: dict, labels: tuple) -> list:
    return [
        (
            signal_name,
            d,
            pct,
            Json({labels[0]: float(top), labels[1]: float(bottom), "end_date": str(d)}),
        )
        for d, (pct, top, bottom) in series.items()
    ]


def check_gross_profit(gross: dict, revenue: dict, cost: dict) -> list:
    """Recent quarters where reported gross profit and revenue minus cost disagree.
    Raises if there are none to compare, since then nothing was checked."""
    problems = []
    for d in sorted(gross.keys() & revenue.keys() & cost.keys())[-CHECK_QUARTERS:]:
        derived = revenue[d] - cost[d]
        if gross[d] and abs(derived - gross[d]) / abs(gross[d]) > CHECK_TOLERANCE:
            problems.append(f"{d}: gross profit {gross[d]} but revenue minus cost {derived}")
    if not gross.keys() & revenue.keys() & cost.keys():
        problems.append("no quarters with gross profit, revenue and cost of revenue to compare")
    return problems


def main():
    load_dotenv(ENV_PATH)
    conn = psycopg2.connect(os.environ["DATABASE_URL"])
    try:
        series = {
            t: {
                "revenue": resolve_multi_alias_series(conn, t, REVENUE_CONCEPTS),
                "capex": resolve_multi_alias_series(conn, t, CAPEX_CONCEPTS),
                "gross": resolve_multi_alias_series(conn, t, GROSS_PROFIT_CONCEPTS),
                "cost": resolve_multi_alias_series(conn, t, COST_OF_REVENUE_CONCEPTS),
                "operating": resolve_multi_alias_series(conn, t, OPERATING_INCOME_CONCEPTS),
            }
            for t in MARGIN_COMPANIES
        }

        check = series[CHECK_TICKER]
        problems = check_gross_profit(check["gross"], check["revenue"], check["cost"])
        if problems:
            print(f"{CHECK_TICKER} gross profit check failed, nothing stored:\n  " + "\n  ".join(problems[:5]))
            sys.exit(1)

        rows, latest = [], {}
        for t in HYPERSCALERS:
            capex_share = ratio_series(series[t]["capex"], series[t]["revenue"], CAPEX_SHARE_RANGE)
            rows += signal_rows(f"capex_to_revenue_{t.lower()}", capex_share, ("capex", "revenue"))
            latest[f"capex_to_revenue_{t.lower()}"] = capex_share
        agg = ratio_series(
            build_aggregate_series({t: series[t]["capex"] for t in HYPERSCALERS}, AGG_COMPANIES),
            build_aggregate_series({t: series[t]["revenue"] for t in HYPERSCALERS}, AGG_COMPANIES),
            CAPEX_SHARE_RANGE,
        )
        rows += signal_rows("capex_to_revenue_agg", agg, ("capex", "revenue"))
        latest["capex_to_revenue_agg"] = agg

        for t in MARGIN_COMPANIES:
            s = series[t]
            gross = gross_profit_series(s["gross"], s["revenue"], s["cost"])
            gross_margin = ratio_series(gross, s["revenue"], MARGIN_RANGE)
            operating_margin = ratio_series(s["operating"], s["revenue"], MARGIN_RANGE)
            rows += signal_rows(f"gross_margin_{t.lower()}", gross_margin, ("gross_profit", "revenue"))
            rows += signal_rows(f"operating_margin_{t.lower()}", operating_margin, ("operating_income", "revenue"))
            latest[f"gross_margin_{t.lower()}"] = gross_margin
            latest[f"operating_margin_{t.lower()}"] = operating_margin

        count = upsert_signal_rows(conn, rows)
    finally:
        conn.close()

    print(f"Margin signals: {count} rows upserted. Latest quarter of each:")
    for name, values in latest.items():
        if values:
            d = max(values)
            print(f"  {name}: {values[d][0]:.1f}% @ {d} ({len(values)} quarters)")
        else:
            print(f"  {name}: no data")


if __name__ == "__main__":
    main()
