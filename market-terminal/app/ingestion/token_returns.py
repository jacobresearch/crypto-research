"""Price returns of large crypto tokens: the last full year and the year to date.

Tokens: every token CoinGecko values at US$1 billion or more today, leaving out
stablecoins, wrapped and bridged tokens and liquid-staking tokens (which track another
token's price). Prices at 00:00 UTC on 1 January come from DefiLlama's coin prices,
which use CoinGecko ids. A token without a price on a date is left out of that year.

Tokens priced near US$1 at both dates that moved under 10% (tokenised funds and
stablecoins CoinGecko's categories miss) are also left out.

Because the list is today's large tokens, last year's returns leave out tokens that
fell below US$1 billion during the year (survivorship); the website says so.

Data: CoinGecko public API and DefiLlama coin prices (both free, no key).

    python -m app.ingestion.token_returns                     # update the signal
    python -m app.ingestion.token_returns --preview out.json  # no database
"""
import time
from datetime import date, datetime, timezone
from typing import Optional

from app.ingestion.agentic import get_json, run
from app.ingestion.tokenization import PAUSE_SECONDS, get

SIGNAL_NAME = "token_returns"
PRICES_URL = "https://coins.llama.fi/prices/historical/{ts}/{coins}"
SOURCES = {"coingecko": "https://www.coingecko.com/", "defillama": "https://defillama.com/"}
MIN_MARKET_CAP = 1e9
LEAVE_OUT = ["stablecoins", "wrapped-tokens", "bridged-tokens", "liquid-staking-tokens", "liquid-restaking-tokens", "tokenized-gold"]
BATCH = 60
MIN_TOKENS = 20


def large_tokens() -> list:
    tokens = []
    for page in (1, 2):
        batch = get("/coins/markets", {"vs_currency": "usd", "order": "market_cap_desc", "per_page": 250, "page": page})
        tokens += [t for t in batch if (t.get("market_cap") or 0) >= MIN_MARKET_CAP]
        if not batch or (batch[-1].get("market_cap") or 0) < MIN_MARKET_CAP:
            break
        time.sleep(PAUSE_SECONDS)
    return tokens


def left_out_ids() -> set:
    ids = set()
    for category in LEAVE_OUT:
        time.sleep(PAUSE_SECONDS)
        ids |= {t["id"] for t in get("/coins/markets", {"vs_currency": "usd", "category": category, "per_page": 250, "page": 1}) or []}
    return ids


def prices_on(day: str, ids: list) -> dict:
    ts = int(datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp())
    out = {}
    for i in range(0, len(ids), BATCH):
        coins = ",".join(f"coingecko:{c}" for c in ids[i:i + BATCH])
        for key, v in (get_json(PRICES_URL.format(ts=ts, coins=coins)).get("coins") or {}).items():
            # A price stamped more than a day from the date is a stale one.
            if v.get("price") and abs(v.get("timestamp", ts) - ts) < 86400:
                out[key.split(":", 1)[1]] = v["price"]
    return out


def stable_value(then: Optional[float], now: Optional[float]) -> bool:
    """A token priced near $1 at both dates and barely moving: a tokenised fund or stablecoin the categories missed."""
    return bool(then and now and 0.9 <= then <= 1.3 and 0.9 <= now <= 1.3 and abs(now / then - 1) < 0.1)


def pct(now: Optional[float], then: Optional[float]) -> Optional[float]:
    return round((now / then - 1) * 100, 2) if now and then else None


def build(today: date, stored: Optional[dict], conn) -> tuple:
    excluded = left_out_ids()
    tokens = [t for t in large_tokens() if t["id"] not in excluded]
    ids = [t["id"] for t in tokens]
    year = today.year
    start, prev_start = prices_on(f"{year}-01-01", ids), prices_on(f"{year - 1}-01-01", ids)
    stable = [t["id"] for t in tokens if stable_value(prev_start.get(t["id"]) or start.get(t["id"]), t["current_price"])]
    tokens = [t for t in tokens if t["id"] not in stable]
    rows = [{"id": t["id"], "symbol": t["symbol"].upper(), "name": t["name"], "market_cap_usd_bn": round(t["market_cap"] / 1e9, 2),
             "price_now": t["current_price"], "price_year_start": start.get(t["id"]), "price_prev_year_start": prev_start.get(t["id"]),
             "ytd_pct": pct(t["current_price"], start.get(t["id"])),
             "prev_year_pct": pct(start.get(t["id"]), prev_start.get(t["id"]))} for t in tokens]
    metadata = {"as_of": today.isoformat(), "year": year, "prev_year": year - 1, "sources": SOURCES,
                "min_market_cap_usd_bn": MIN_MARKET_CAP / 1e9, "left_out_categories": LEAVE_OUT, "left_out_stable_value": stable, "tokens": rows}
    return len(rows), metadata


def find_problems(metadata: dict, stored: Optional[dict]) -> list:
    n = sum(1 for t in metadata["tokens"] if t["prev_year_pct"] is not None)
    return [] if n >= MIN_TOKENS else [f"only {n} tokens with a full-year return"]


def describe(m: dict) -> str:
    return f"{SIGNAL_NAME}: {len(m['tokens'])} tokens of US$1B or more"


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
