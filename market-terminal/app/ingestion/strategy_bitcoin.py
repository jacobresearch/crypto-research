"""Strategy (formerly MicroStrategy): the paper gain or loss on its bitcoin each quarter.

Since 1 January 2025 Strategy carries its bitcoin at fair value, so each quarter's
income statement includes an unrealized gain or loss on digital assets. This import
takes those quarterly figures from Strategy's XBRL filings (SEC company facts), and the
fair value of its bitcoin at each quarter end.

For the quarter not yet reported it adds an estimate, clearly marked:
    fair value at the last reported quarter end x (Bitcoin price now / price then - 1).
That counts only bitcoin held at that date, not bitcoin bought since, so it is a guide
to direction and size, not a forecast of the reported figure.

Quarterly figures: a 10-Q's three-month value where one is filed; a fourth quarter is
the annual figure less the nine-month figure, marked as calculated.

    python -m app.ingestion.strategy_bitcoin                     # update the signal
    python -m app.ingestion.strategy_bitcoin --preview out.json  # no database
"""
import re
from datetime import date, datetime, timezone
from typing import Optional

from app.ingestion.agentic import get_json, run

SIGNAL_NAME = "strategy_bitcoin_pnl"
CIK = "0001050446"
SOURCE_URL = "https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=0001050446&type=10-Q"
VALUE_CONCEPTS = ["CryptoAssetFairValueNoncurrent", "CryptoAssetFairValue", "CryptoAssetFairValueCurrent"]
PRICE_URL = "https://coins.llama.fi/prices/historical/{ts}/coingecko:bitcoin"
PRICE_NOW_URL = "https://coins.llama.fi/prices/current/coingecko:bitcoin"
FIRST_PERIOD = "2025-01-01"


def days(start: str, end: str) -> int:
    return (date.fromisoformat(end) - date.fromisoformat(start)).days


def quarter_of(end: str) -> str:
    d = date.fromisoformat(end)
    return f"{d.year}-Q{(d.month - 1) // 3 + 1}"


GAIN_PATTERN = re.compile(r"(Crypto|Digital)Assets?.*Unrealized.*Gain|Unrealized.*(Gain|Loss).*(Crypto|Digital)Asset|^CryptoAsset(FairValue)?GainLoss(Operating|Nonoperating)?$")


def entries(facts: dict, concepts: list) -> tuple:
    """(concept, USD entries) for the first listed us-gaap concept Strategy reports."""
    gaap = (facts.get("facts") or {}).get("us-gaap") or {}
    for c in concepts:
        rows = ((gaap.get(c) or {}).get("units") or {}).get("USD") or []
        if rows:
            return c, rows
    return None, []


def gain_entries(facts: dict) -> tuple:
    """Every USD entry under any concept for the unrealized gain on digital assets, in any taxonomy.

    Strategy has tagged different quarters with different concepts (us-gaap and its own),
    so all are pooled; where two give the same period, the latest filing wins.
    """
    used, rows = [], []
    for taxonomy, concepts in (facts.get("facts") or {}).items():
        if taxonomy == "dei":
            continue
        for name, concept in concepts.items():
            if "Realized" in name.replace("Unrealized", "") or not GAIN_PATTERN.search(name):
                continue
            usd = (concept.get("units") or {}).get("USD") or []
            if usd:
                used.append(f"{taxonomy}:{name}")
                rows += usd
    return used, rows


def latest_filed(rows: list) -> dict:
    """(start, end) -> the most recently filed value, so restatements win."""
    out = {}
    for r in sorted(rows, key=lambda r: r.get("filed", "")):
        out[(r.get("start"), r["end"])] = r
    return out


def quarters(rows: list) -> list:
    """Quarterly figures: a filed three-month value where there is one; otherwise the
    year-to-date figure less the year-to-date figure one quarter earlier (marked calculated)."""
    by_period = latest_filed([r for r in rows if r.get("start") and r["start"] >= FIRST_PERIOD])
    out = {}
    for (start, end), r in by_period.items():
        if 80 <= days(start, end) <= 100:
            out[quarter_of(end)] = {"quarter": quarter_of(end), "end": end, "usd_bn": round(r["val"] / 1e9, 3), "calculated": False, "form": r.get("form")}
    # Year to date: periods starting 1 January and ending at a quarter end.
    ytd = {end: r["val"] for (start, end), r in by_period.items() if start.endswith("-01-01") and start[:4] == end[:4]}
    for end, val in sorted(ytd.items()):
        q = quarter_of(end)
        if q in out or end.endswith("-03-31"):
            continue
        prev_end = {"06-30": "03-31", "09-30": "06-30", "12-31": "09-30"}[end[5:]]
        prev = ytd.get(f"{end[:4]}-{prev_end}")
        if prev is None:
            continue
        out[q] = {"quarter": q, "end": end, "usd_bn": round((val - prev) / 1e9, 3), "calculated": True,
                  "formula": f"year to {end} less year to {end[:4]}-{prev_end}", "form": by_period[(f"{end[:4]}-01-01", end)].get("form")}
    # A first quarter missing its own figure: the half year less the second quarter.
    for end, val in ytd.items():
        if end.endswith("-06-30"):
            q1 = f"{end[:4]}-Q1"
            q2 = out.get(f"{end[:4]}-Q2")
            if q1 not in out and q2 and not q2["calculated"]:
                out[q1] = {"quarter": q1, "end": f"{end[:4]}-03-31", "usd_bn": round(val / 1e9 - q2["usd_bn"], 3), "calculated": True,
                           "formula": "half year less the second quarter", "form": by_period[(f"{end[:4]}-01-01", end)].get("form")}
    return sorted(out.values(), key=lambda q: q["end"])


def fair_values(rows: list) -> dict:
    return {end: round(r["val"] / 1e9, 3) for (_, end), r in latest_filed([r for r in rows if not r.get("start")]).items() if end >= "2024-12-31"}


def price_on(day: str) -> Optional[float]:
    ts = int(datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp()) + 20 * 3600  # 4 p.m. New York
    coin = (get_json(PRICE_URL.format(ts=ts)).get("coins") or {}).get("coingecko:bitcoin") or {}
    return round(coin["price"], 2) if coin.get("price") else None


def quarter_end_after(end: str) -> str:
    d = date.fromisoformat(end)
    m = d.month + 3
    y, m = d.year + (m > 12), (m - 1) % 12 + 1
    return {3: f"{y}-03-31", 6: f"{y}-06-30", 9: f"{y}-09-30", 12: f"{y}-12-31"}[m]


def build(today: date, stored: Optional[dict], conn) -> tuple:
    from app.ingestion.sec_common import fetch_company_facts
    facts = fetch_company_facts(CIK)
    gain_concept, gain_rows = gain_entries(facts)
    value_concept, value_rows = entries(facts, VALUE_CONCEPTS)
    qs = quarters(gain_rows)
    values = fair_values(value_rows)
    estimate = None
    if qs and qs[-1]["end"] in values:
        last = qs[-1]["end"]
        nxt = quarter_end_after(last)
        complete = today.isoformat() > nxt
        then = price_on(last)
        if complete:  # the quarter has ended but isn't reported yet: use its closing price
            end_price, end_date = price_on(nxt), nxt
        else:
            now = (get_json(PRICE_NOW_URL).get("coins") or {}).get("coingecko:bitcoin") or {}
            end_price = now.get("price")
            end_date = datetime.fromtimestamp(now["timestamp"], tz=timezone.utc).strftime("%Y-%m-%d") if end_price else None
        if end_price and then:
            estimate = {"quarter": quarter_of(nxt), "end": nxt, "complete": complete,
                        "usd_bn": round(values[last] * (end_price / then - 1), 3),
                        "fair_value_start_usd_bn": values[last], "price_start": then, "price_end": round(end_price, 2),
                        "price_date": end_date,
                        "formula": "fair value at the last quarter end x (price now / price then - 1)"}
    metadata = {"as_of": today.isoformat(), "source": SOURCE_URL, "concepts": {"gain": gain_concept, "fair_value": value_concept},
                "quarters": qs, "fair_value_usd_bn": values, "estimate": estimate}
    return (qs[-1]["usd_bn"] if qs else None), metadata


def find_problems(metadata: dict, stored: Optional[dict]) -> list:
    problems = []
    if len(metadata["quarters"]) < 3:
        problems.append(f"only {len(metadata['quarters'])} quarters of unrealized gains found ({metadata['concepts']})")
    if stored and len(metadata["quarters"]) < len(stored.get("quarters") or []):
        problems.append("fewer quarters than last time")
    return problems


def describe(m: dict) -> str:
    e = m["estimate"]
    return f"{SIGNAL_NAME}: {len(m['quarters'])} quarters; estimate {e['quarter'] + ' ' + str(e['usd_bn']) + 'bn' if e else 'none'}"


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
