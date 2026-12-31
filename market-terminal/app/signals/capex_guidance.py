"""Hyperscaler capex guidance against what was spent (roadmap item 4.4).

    python -m app.run app.signals.capex_guidance

A proprietary dataset built from two sources:
- guidance: every full-year capital expenditure figure the hyperscalers gave in
  their earnings releases, as extracted and checked by app.guidance (each with
  the quoted sentence and the release it came from);
- actuals: full-year capital expenditure from the SEC's company facts.

For each company and year it records how guidance moved from release to
release, and, once the year is reported, the actual against the last guidance.
Meta guides capex including principal payments on finance leases, so its
actual adds those payments to like-for-like. Companies that give capex
guidance only on their earnings calls (Microsoft) have no guidance here.

Stored as one signal, capex_guidance, whose metadata holds the dataset.
"""
import json
import re
import time
from datetime import date
from typing import Optional

from app.companies import by_ticker
from app.ingestion.agentic import connect
from app.ingestion.sec_common import fetch_company_facts

SIGNAL_NAME = "capex_guidance"
COMPANIES = ["MSFT", "GOOGL", "AMZN", "META", "ORCL"]
CAPEX_CONCEPTS = ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"]
FINANCE_LEASE_CONCEPT = "FinanceLeasePrincipalPayments"
CAPEX_METRIC = re.compile(r"capital expenditure|capex", re.IGNORECASE)
# Net figures after partner funding are a different measure from capital expenditure.
EXCLUDE_METRIC = re.compile(r"net cash outlay|net of", re.IGNORECASE)

UPSERT_SQL = """
    INSERT INTO signals (signal_name, date, value, metadata) VALUES (%s, %s, %s, %s)
    ON CONFLICT (signal_name, date) DO UPDATE SET value = EXCLUDED.value, metadata = EXCLUDED.metadata, calculated_at = NOW();
"""


def guided_year(period: str) -> Optional[int]:
    """The fiscal year a full-year guidance period refers to, or None for a quarter."""
    if re.search(r"\bQ[1-4]\b|[1-4]Q'|quarter", period, re.IGNORECASE):
        return None
    years = re.findall(r"20\d\d", period)
    return int(years[0]) if len(years) == 1 else None


def annual_values(facts: dict, concepts: list) -> dict:
    """Fiscal year (the year its period ends) to US$ billions, summed across `concepts` where each is present."""
    gaap = facts.get("facts", {}).get("us-gaap", {})
    totals = {}
    for concept in concepts:
        by_year = {}
        for e in (gaap.get(concept) or {}).get("units", {}).get("USD", []):
            # Only figures from annual reports: quarterly reports can carry trailing
            # twelve-month figures, which also span a year but are not a fiscal year.
            if "start" not in e or e.get("fp") != "FY" or not str(e.get("form", "")).startswith(("10-K", "20-F", "40-F")):
                continue
            days = (date.fromisoformat(e["end"]) - date.fromisoformat(e["start"])).days
            if 350 <= days <= 380:
                by_year[date.fromisoformat(e["end"]).year] = e["val"]
        for year, value in by_year.items():
            totals.setdefault(year, {})[concept] = value
    return totals


def actual_capex(facts: dict, include_finance_leases: bool) -> dict:
    """Fiscal year to capex in US$ billions: the first capex concept present, plus finance lease principal if asked."""
    capex = annual_values(facts, CAPEX_CONCEPTS)
    leases = annual_values(facts, [FINANCE_LEASE_CONCEPT]) if include_finance_leases else {}
    out = {}
    for year, values in capex.items():
        base = next((values[c] for c in CAPEX_CONCEPTS if c in values), None)
        if base is None:
            continue
        lease = leases.get(year, {}).get(FINANCE_LEASE_CONCEPT, 0) if include_finance_leases else 0
        out[year] = round((base + lease) / 1e9, 2)
    return out


def guidance_rows(conn) -> list:
    with conn.cursor() as cur:
        cur.execute("""
            SELECT i.entities, i.quote, d.url, d.published_at::date FROM items i JOIN documents d ON d.id = i.document_id
            WHERE i.kind = 'guidance' AND i.entities->>'ticker' = ANY(%s)
              AND i.entities->>'unit' = 'usd_billions'
            ORDER BY d.published_at;
        """, (COMPANIES,))
        return cur.fetchall()


def build(rows: list, actuals: dict) -> dict:
    companies = {}
    for e, quote, url, filed in rows:
        if not CAPEX_METRIC.search(e["metric"]) or EXCLUDE_METRIC.search(e["metric"]):
            continue
        year = guided_year(e["period"])
        if year is None:
            continue
        company = companies.setdefault(e["ticker"], {"years": {}})
        updates = company["years"].setdefault(str(year), {"guidance": []})["guidance"]
        update = {"filed": filed.isoformat(), "low": e["low"], "high": e["high"],
                  "mid": round((e["low"] + e["high"]) / 2, 2), "metric": e["metric"], "quote": quote, "source": url}
        # A release can repeat the same figure; keep one entry per release.
        if not any(u["filed"] == update["filed"] for u in updates):
            updates.append(update)
    for ticker, company in companies.items():
        company["includes_finance_leases"] = any(
            "finance lease" in u["metric"].lower() for y in company["years"].values() for u in y["guidance"])
        for year, entry in company["years"].items():
            actual = actuals.get(ticker, {}).get("with_leases" if company["includes_finance_leases"] else "plain", {}).get(int(year))
            last = entry["guidance"][-1]
            first = entry["guidance"][0]
            entry["first_mid"], entry["last_mid"] = first["mid"], last["mid"]
            entry["revision_pct"] = round((last["mid"] / first["mid"] - 1) * 100, 1) if first["mid"] else None
            if actual is not None:
                entry["actual"] = actual
                entry["vs_last_guidance"] = "below" if actual < last["low"] else "above" if actual > last["high"] else "within"
    for ticker in COMPANIES:
        companies.setdefault(ticker, {"years": {}, "includes_finance_leases": False})
        companies[ticker]["name"] = by_ticker(ticker)["name"]
        companies[ticker]["actual_capex"] = {str(y): v for y, v in sorted(actuals.get(ticker, {}).get("plain", {}).items()) if y >= 2019}
    return companies


def main() -> None:
    actuals = {}
    for ticker in COMPANIES:
        time.sleep(0.2)
        facts = fetch_company_facts(by_ticker(ticker)["cik"])
        actuals[ticker] = {"plain": actual_capex(facts, False), "with_leases": actual_capex(facts, True)}
    conn = connect()
    try:
        companies = build(guidance_rows(conn), actuals)
        guided = sum(len(c["years"]) for c in companies.values())
        if guided == 0:
            raise SystemExit("No capex guidance found; run app.guidance first. Nothing stored.")
        metadata = {
            "as_of": date.today().isoformat(),
            "companies": companies,
            "source_guidance": "Company earnings releases on SEC EDGAR (exhibit 99 to Item 2.02 8-Ks)",
            "source_actuals": "SEC company facts: payments to acquire property, plant and equipment",
        }
        latest_year = str(date.today().year)
        total = sum(c["years"][latest_year]["last_mid"] for c in companies.values() if latest_year in c["years"])
        with conn.cursor() as cur:
            cur.execute(UPSERT_SQL, (SIGNAL_NAME, date.today(), total, json.dumps(metadata)))
        conn.commit()
    finally:
        conn.close()
    print(f"{SIGNAL_NAME}: {guided} company-years of guidance; " + "; ".join(
        f"{t} {', '.join(sorted(c['years']))}" for t, c in companies.items() if c["years"]))


if __name__ == "__main__":
    main()
