"""Tokenized real-world assets on-chain, by asset class and token, from CoinGecko.

CoinGecko's "Tokenized Assets" category is the market value of tokens backed by
real-world assets: Treasury and money market funds, private credit, gold and
other commodities, stocks, ETFs and real estate. Its narrower categories give
the split by asset class; a token can sit in more than one of them.

History: month ends summed across the largest tokens' market values over the
past year, plus the category total recorded each day from the first run on.

Data: CoinGecko public API (https://www.coingecko.com). Free, no key.

    python -m app.ingestion.tokenization                      # upsert into signals
    python -m app.ingestion.tokenization --preview out.json   # write a file, no database
"""
import time
from datetime import date, datetime, timezone
from typing import Optional

import requests

from app.ingestion.agentic import TIMEOUT_SECONDS, run, shrank

API = "https://api.coingecko.com/api/v3"
SOURCE_URL = "https://www.coingecko.com/en/categories/tokenized-products"
SIGNAL_NAME = "tokenized_assets"

TOTAL_CATEGORY = "tokenized-products"
# Asset classes shown, CoinGecko category id to name. Commodities other than gold
# are worked out as commodities minus gold.
CLASSES = {
    "tokenized-private-credit": "Private credit",
    "tokenized-treasuries": "Treasuries",
    "tokenized-money-market-fund-mmfs": "Money market funds",
    "tokenized-gold": "Gold",
    "tokenized-stock": "Stocks",
    "tokenized-exchange-traded-funds-etfs": "ETFs",
    "tokenized-non-us-government-securities": "Non-US government securities",
    "real-estate": "Real estate",
}
COMMODITIES = "tokenized-commodities"
TOP_TOKENS = 15
PER_PAGE = 250
MAX_PAGES = 8
# Tokens counted: those worth at least this much. The category lists many tiny ones.
MIN_TOKEN_USD = 1e6
HISTORY_TOKENS = 15
HISTORY_DAYS = 365
# The public API allows a few calls a minute.
PAUSE_SECONDS = 7

# Limits outside which the download must be wrong.
MIN_TOTAL_USD = 10e9
MIN_TOKENS = 30
MAX_SHRINKAGE = 0.3


def get(path: str, params: Optional[dict] = None, attempts: int = 5):
    for attempt in range(1, attempts + 1):
        try:
            res = requests.get(f"{API}{path}", params=params, timeout=TIMEOUT_SECONDS, headers={"accept": "application/json"})
            if res.status_code == 429 and attempt < attempts:
                time.sleep(30 * attempt)
                continue
            res.raise_for_status()
            return res.json()
        except requests.RequestException:
            if attempt == attempts:
                raise
            time.sleep(10 * attempt)


def bn(v) -> float:
    return round(float(v or 0) / 1e9, 3)


def build_snapshot(categories: list, tokens: list, today: date) -> dict:
    by_id = {c.get("id"): c for c in categories}
    if TOTAL_CATEGORY not in by_id:
        raise ValueError(f"No '{TOTAL_CATEGORY}' category in CoinGecko's list")
    classes = [[name, bn(by_id[cid].get("market_cap"))] for cid, name in CLASSES.items() if cid in by_id]
    if COMMODITIES in by_id and "tokenized-gold" in by_id:
        other = bn(by_id[COMMODITIES].get("market_cap")) - bn(by_id["tokenized-gold"].get("market_cap"))
        if other > 0:
            classes.append(["Other commodities", round(other, 3)])
    ranked = sorted((t for t in tokens if (t.get("market_cap") or 0) >= MIN_TOKEN_USD), key=lambda t: -t["market_cap"])
    return {
        "as_of": today.isoformat(),
        "total_usd_bn": bn(by_id[TOTAL_CATEGORY].get("market_cap")),
        "token_count": len(ranked),
        "classes": sorted(classes, key=lambda c: -c[1]),
        "tokens": [
            {"id": t["id"], "name": t.get("name"), "symbol": (t.get("symbol") or "").upper(), "market_cap_usd_bn": bn(t["market_cap"])}
            for t in ranked[:TOP_TOKENS]
        ],
        "source": SOURCE_URL,
    }


def month_ends(points: list) -> dict:
    """[[ms, value], ...] to month (YYYY-MM) to the last value in it."""
    months = {}
    for ms, value in sorted(points):
        months[datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m")] = float(value or 0)
    return months


def build_history(series: list, today: date) -> dict:
    """Sums month ends across tokens. The current month and any month a token's
    series does not reach back to are left out, so every month has the same tokens."""
    current = today.isoformat()[:7]
    common = set.intersection(*(set(m) for m in series)) if series else set()
    return {m: round(sum(s[m] for s in series) / 1e9, 3) for m in sorted(common) if m < current}


# A large token CoinGecko takes out of the category is not a failed download: the last total
# is compared without it. Only tokens worth at least this much count as removals.
MIN_REMOVED_USD_BN = 1.0


def removed_tokens(metadata: dict, stored: Optional[dict]) -> list:
    """Large tokens in the last run that are no longer in the category, e.g. Figure's HELOC
    token (about $30B) leaving CoinGecko's tokenized-products category on 2 January 2027."""
    if not stored:
        return []
    now = {t["id"] for t in metadata.get("tokens", [])}
    return [t for t in stored.get("tokens", []) if t["id"] not in now and t.get("market_cap_usd_bn", 0) >= MIN_REMOVED_USD_BN]


def comparable_total(metadata: dict, stored: dict) -> Optional[float]:
    total = stored.get("total_usd_bn")
    if total is None:
        return None
    return total - sum(t["market_cap_usd_bn"] for t in removed_tokens(metadata, stored))


def find_problems(metadata: dict, stored: Optional[dict]) -> list:
    problems = []
    if metadata["total_usd_bn"] * 1e9 < MIN_TOTAL_USD:
        problems.append(f"total is only ${metadata['total_usd_bn']:.1f}B")
    if metadata["token_count"] < MIN_TOKENS:
        problems.append(f"only {metadata['token_count']} tokens")
    if len(metadata.get("history", {})) < 6:
        problems.append(f"only {len(metadata.get('history', {}))} months of history")
    if stored and shrank(metadata["total_usd_bn"], comparable_total(metadata, stored), MAX_SHRINKAGE):
        problems.append(f"total fell from ${stored['total_usd_bn']:.1f}B to ${metadata['total_usd_bn']:.1f}B")
    return problems


def build(today: date, stored: Optional[dict], conn) -> tuple:
    categories = get("/coins/categories")
    time.sleep(PAUSE_SECONDS)
    tokens = []
    for page in range(1, MAX_PAGES + 1):
        batch = get("/coins/markets", {"vs_currency": "usd", "category": TOTAL_CATEGORY, "order": "market_cap_desc",
                                       "per_page": PER_PAGE, "page": page})
        tokens += batch
        # Ordered by market value, so stop once a page reaches tokens below the floor.
        if len(batch) < PER_PAGE or (batch[-1].get("market_cap") or 0) < MIN_TOKEN_USD:
            break
        time.sleep(PAUSE_SECONDS)
    metadata = build_snapshot(categories, tokens, today)

    series, covered = [], 0.0
    for t in metadata["tokens"][:HISTORY_TOKENS]:
        time.sleep(PAUSE_SECONDS)
        try:
            chart = get(f"/coins/{t['id']}/market_chart", {"vs_currency": "usd", "days": HISTORY_DAYS, "interval": "daily"})
        except requests.RequestException as err:  # One token's history missing should not stop the rest.
            print(f"  skipped history for {t['id']}: {err}")
            continue
        months = month_ends(chart.get("market_caps") or [])
        # Leave out tokens too new for a year of history, so each month has the same tokens.
        if len(months) >= 12:
            series.append(months)
            covered += t["market_cap_usd_bn"]
    metadata["history"] = build_history(series, today)
    metadata["history_tokens"] = len(series)
    metadata["history_coverage_pct"] = round(covered / metadata["total_usd_bn"] * 100, 1) if metadata["total_usd_bn"] else 0
    # The category total, one point a day, kept from run to run. When a large token leaves the
    # category the earlier daily totals included it, so the daily series restarts (and says why).
    daily = dict((stored or {}).get("daily_totals", {}))
    changes = list((stored or {}).get("category_changes", []))
    removed = removed_tokens(metadata, stored)
    if removed:
        changes.append({"date": today.isoformat(), "removed": [{"name": t["name"], "usd_bn": t["market_cap_usd_bn"]} for t in removed],
                        "note": "Removed from CoinGecko's category; daily totals restart from this date."})
        daily = {}
        print("Note: no longer in the category: " + ", ".join(f"{t['name']} (${t['market_cap_usd_bn']:.1f}B)" for t in removed))
    metadata["category_changes"] = changes
    daily[today.isoformat()] = metadata["total_usd_bn"]
    metadata["daily_totals"] = dict(sorted(daily.items()))
    return metadata["total_usd_bn"], metadata


def describe(m: dict) -> str:
    top = m["tokens"][0]
    return (f"${m['total_usd_bn']:.1f}B across {m['token_count']} tokens; largest {top['name']} "
            f"${top['market_cap_usd_bn']:.1f}B; {len(m['history'])} months of history from "
            f"{m['history_tokens']} tokens covering {m['history_coverage_pct']}%")


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
