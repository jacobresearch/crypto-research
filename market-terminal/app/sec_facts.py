"""Core financials from the SEC's XBRL company facts, and a cross-check of deck figures.

    python -m app.run app.sec_facts              # every company in deck_metrics.yaml with a CIK
    python -m app.sec_facts --ticker NVDA --no-db --output nvda.json

app.ingestion.sec_financials stores the raw facts for the hyperscaler charts; this agent
turns the same company facts into standard calendar quarters for company profiles and
checks the deck agent's figures against them.

US-listed companies tag every figure in their 10-Q and 10-K filings; the SEC publishes
them per company at data.sec.gov/api/xbrl/companyfacts/CIK<cik>.json. This agent reads
the standard lines listed in CONCEPTS (revenue, operating income, net income, cash
flow, capex and a few balances) quarter by quarter, so decks only need reading for
segments, KPIs and guidance.

Quarters:
- A figure covering about three months is reported as it stands (kind reported).
- Cash-flow lines are reported year to date in 10-Qs and for the year in 10-Ks; the
  quarter is the difference between two consecutive year-to-date figures (kind
  calculated, with its formula), and the fourth quarter of income lines is the year
  less the first nine months, likewise marked calculated.
- Each figure is filed under the calendar quarter whose end is nearest its period
  end, the same convention as the deck agent (NVIDIA's October quarter is Q3).
- Later filings restate earlier periods; the most recently filed value wins and the
  earlier one is kept in history.

Cross-check: where company_deck_metrics has the same line (revenue, operating income,
net income, gross margin), the two are compared; matches within 0.5% are listed as
sec-matched and differences are listed for checking. Nothing is converted between
currencies: foreign filers' IFRS figures keep their own currency.

The result is one signal, company_sec_financials.
"""
import argparse
import json
import sys
from datetime import date, timedelta
from pathlib import Path
from typing import Optional

SIGNAL = "company_sec_financials"
DECK_SIGNAL = "company_deck_metrics"
MATCH = 0.005

# metric -> (flow or balance, [concepts in order of preference]); us-gaap first, then ifrs-full.
CONCEPTS = {
    "revenue": ("flow", ["us-gaap:Revenues", "us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax",
                         "us-gaap:SalesRevenueNet", "ifrs-full:Revenue"]),
    "gross_profit": ("flow", ["us-gaap:GrossProfit", "ifrs-full:GrossProfit"]),
    "research_development": ("flow", ["us-gaap:ResearchAndDevelopmentExpense",
                                      "ifrs-full:ResearchAndDevelopmentExpense"]),
    "operating_income": ("flow", ["us-gaap:OperatingIncomeLoss", "ifrs-full:ProfitLossFromOperatingActivities"]),
    "net_income": ("flow", ["us-gaap:NetIncomeLoss", "ifrs-full:ProfitLossAttributableToOwnersOfParent"]),
    "operating_cash_flow": ("flow", ["us-gaap:NetCashProvidedByUsedInOperatingActivities",
                                     "ifrs-full:CashFlowsFromUsedInOperatingActivities"]),
    "capex": ("flow", ["us-gaap:PaymentsToAcquirePropertyPlantAndEquipment",
                       "us-gaap:PaymentsToAcquireProductiveAssets",
                       "ifrs-full:PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities"]),
    "cash": ("balance", ["us-gaap:CashAndCashEquivalentsAtCarryingValue", "ifrs-full:CashAndCashEquivalents"]),
    "total_assets": ("balance", ["us-gaap:Assets", "ifrs-full:Assets"]),
    "long_term_debt": ("balance", ["us-gaap:LongTermDebtNoncurrent", "us-gaap:LongTermDebt"]),
}

# Deck metric -> SEC metric, for the cross-check.
RECONCILE = {"revenue": "revenue", "operating_income_gaap": "operating_income", "operating_income": "operating_income",
             "net_income_gaap": "net_income"}

QUARTER_ENDS = ((3, 31), (6, 30), (9, 30), (12, 31))


def calendar_quarter(end: str) -> str:
    """The calendar quarter whose end is nearest `end`: 2026-10-26 -> 2026-Q3, 2026-11-27 -> 2026-Q4."""
    d = date.fromisoformat(end)
    candidates = []
    for year in (d.year - 1, d.year, d.year + 1):
        for q, (m, day) in enumerate(QUARTER_ENDS, 1):
            candidates.append((abs((date(year, m, day) - d).days), f"{year}-Q{q}"))
    return min(candidates)[1]


def _days(f: dict) -> int:
    return (date.fromisoformat(f["end"]) - date.fromisoformat(f["start"])).days


def facts_for(data: dict, concept: str) -> list:
    """The filed values of one concept, in its first currency unit (USD where there is one)."""
    taxonomy, name = concept.split(":")
    entry = data.get("facts", {}).get(taxonomy, {}).get(name)
    if not entry:
        return []
    units = entry.get("units", {})
    unit = "USD" if "USD" in units else next((u for u in units if "/" not in u), None)
    return [dict(f, unit=unit, concept=concept) for f in units.get(unit, [])] if unit else []


def latest_by_period(facts: list) -> dict:
    """(start, end) -> the most recently filed fact, with earlier different values in history."""
    out: dict = {}
    for f in sorted(facts, key=lambda f: (f.get("filed", ""), f.get("accn", ""))):
        key = (f.get("start"), f["end"])
        prev = out.get(key)
        history = list(prev.get("history", [])) if prev else []
        if prev and prev["val"] != f["val"]:
            history.append({"value": prev["val"], "accn": prev.get("accn"), "filed": prev.get("filed")})
        out[key] = dict(f, history=history) if history else dict(f)
    return out


def _stored(f: dict, scale: float, kind: str, formula: Optional[str] = None) -> dict:
    out = {"value": f["val"] / scale, "unit": f"{f['unit'].lower()}_bn" if scale == 1e9 else f["unit"].lower(),
           "concept": f["concept"], "form": f.get("form"), "accn": f.get("accn"), "filed": f.get("filed"),
           "start": f.get("start"), "end": f["end"], "kind": kind}
    if formula:
        out["formula"] = formula
    if f.get("history"):
        out["history"] = [dict(h, value=h["value"] / scale) for h in f["history"]]
    return out


def quarters_for(facts: list, kind: str) -> dict:
    """calendar quarter -> stored figure, for one concept."""
    scale = 1e9
    by_period = latest_by_period(facts)
    out: dict = {}
    if kind == "balance":
        for (_, end), f in by_period.items():
            out[calendar_quarter(end)] = _stored(f, scale, "reported")
        return out
    durations = {k: f for k, f in by_period.items() if k[0]}
    # Quarters as reported.
    for (start, end), f in durations.items():
        if 80 <= _days(f) <= 100:
            out[calendar_quarter(end)] = _stored(f, scale, "reported")
    # Quarters worked out from year-to-date figures that share a start date.
    by_start: dict = {}
    for (start, end), f in durations.items():
        by_start.setdefault(start, []).append(f)
    for start, group in by_start.items():
        group.sort(key=lambda f: f["end"])
        for longer, shorter in zip(group[1:], group):
            gap = (date.fromisoformat(longer["end"]) - date.fromisoformat(shorter["end"])).days
            if not 80 <= gap <= 100:
                continue
            q = calendar_quarter(longer["end"])
            if q in out:
                continue
            diff = dict(longer, val=longer["val"] - shorter["val"], history=None)
            formula = (f"{longer['concept']} for {start} to {longer['end']} ({longer.get('form')}, {longer.get('accn')}) "
                       f"less {start} to {shorter['end']} ({shorter.get('form')}, {shorter.get('accn')})")
            out[q] = _stored(diff, scale, "calculated", formula)
    return out


def company_financials(data: dict) -> dict:
    """metric -> quarter -> figure, taking each metric from its first concept with data."""
    result: dict = {}
    for metric, (kind, concepts) in CONCEPTS.items():
        merged: dict = {}
        for concept in concepts:
            for q, fig in quarters_for(facts_for(data, concept), kind).items():
                merged.setdefault(q, fig)  # an earlier concept in the list wins for a quarter
        for q, fig in merged.items():
            result.setdefault(q, {})[metric] = fig
    return dict(sorted(result.items()))


def reconcile(sec: dict, decks: dict) -> dict:
    """Deck figures compared with SEC figures: {matched: n, differences: [...]} per company."""
    out = {}
    for ticker, company in (decks or {}).get("companies", {}).items():
        quarters = sec.get(ticker, {}).get("quarters", {})
        matched, differences = 0, []
        for q, figures in company.get("quarters", {}).items():
            for deck_metric, sec_metric in RECONCILE.items():
                d, s = figures.get(deck_metric), quarters.get(q, {}).get(sec_metric)
                if not d or not s or d.get("unit") != "usd_bn" or s.get("unit") != "usd_bn" or d.get("value") is None:
                    continue
                if abs(d["value"] - s["value"]) <= MATCH * max(abs(s["value"]), 1e-9):
                    matched += 1
                else:
                    differences.append({"quarter": q, "metric": deck_metric, "deck": d["value"], "sec": s["value"],
                                        "deck_file": d.get("file"), "sec_accn": s.get("accn"), "sec_kind": s.get("kind")})
        if matched or differences:
            out[ticker] = {"matched": matched, "differences": differences}
    return out


def tickers_to_read(only: Optional[str] = None) -> list:
    """(ticker, cik) for the companies in deck_metrics.yaml whose registry entry has a CIK."""
    from app import companies, decks
    out = []
    for ticker in decks.load_config():
        if only and ticker != only:
            continue
        try:
            cik = companies.cik_of(ticker)
        except Exception:  # noqa: BLE001 - not in the registry
            cik = ""
        if cik:
            out.append((ticker, cik))
    return out


def store(conn, metadata: dict) -> None:
    from psycopg2.extras import Json
    quarters = sum(len(c["quarters"]) for c in metadata["companies"].values())
    with conn.cursor() as cur:
        cur.execute("""
            INSERT INTO signals (signal_name, date, value, metadata) VALUES (%s, %s, %s, %s)
            ON CONFLICT (signal_name, date) DO UPDATE SET value = EXCLUDED.value, metadata = EXCLUDED.metadata;
        """, (SIGNAL, date.today(), quarters, Json(metadata)))
    conn.commit()


def main(argv: Optional[list] = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--ticker", help="one company")
    parser.add_argument("--no-db", action="store_true")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--facts", type=Path, help="read company facts from <dir>/<TICKER>.json instead of the SEC")
    args = parser.parse_args(argv)

    from app.ingestion.sec_common import fetch_company_facts
    metadata = {"as_of": date.today().isoformat(), "companies": {}, "reconciliation": {}}
    failures = []
    for ticker, cik in tickers_to_read(args.ticker):
        try:
            if args.facts:
                data = json.loads((args.facts / f"{ticker}.json").read_text())
            else:
                data = fetch_company_facts(cik)
        except Exception as exc:  # noqa: BLE001 - one company must not stop the rest
            failures.append(f"{ticker}: {exc}")
            continue
        quarters = company_financials(data)
        cutoff = f"{date.today().year - 6}-Q1"
        quarters = {q: v for q, v in quarters.items() if q >= cutoff}
        metadata["companies"][ticker] = {"name": data.get("entityName"), "cik": cik, "quarters": quarters}
        calculated = sum(1 for v in quarters.values() for f in v.values() if f["kind"] == "calculated")
        print(f"{ticker}: {len(quarters)} quarters ({min(quarters, default='-')} to {max(quarters, default='-')}), "
              f"{calculated} figures calculated from year-to-date totals")

    conn = None
    if not args.no_db:
        from app.ingestion.agentic import connect, latest_metadata
        conn = connect()
        metadata["reconciliation"] = reconcile(metadata["companies"], latest_metadata(conn, DECK_SIGNAL))
    for ticker, r in metadata["reconciliation"].items():
        print(f"Cross-check {ticker}: {r['matched']} deck figures match the SEC; {len(r['differences'])} differ")
        for d in r["differences"][:10]:
            print(f"  {d['quarter']} {d['metric']}: deck {d['deck']:.3f} vs SEC {d['sec']:.3f} ({d['sec_kind']})")
    if args.output:
        args.output.write_text(json.dumps(metadata, indent=1))
    if conn is not None:
        try:
            if metadata["companies"]:
                store(conn, metadata)
        finally:
            conn.close()
    for f in failures:
        print(f"Failed: {f}", file=sys.stderr)
    if failures and not metadata["companies"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
