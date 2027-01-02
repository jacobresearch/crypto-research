"""Bitcoin's network: mining difficulty, transactions, fees and what miners earn.

- difficulty: every difficulty adjustment since 2009 (mempool.space), reduced to the
  difficulty in effect at each month's end and at each year's start;
- monthly: transactions confirmed, fees paid (US$) and total miner revenue (US$, block
  subsidy plus fees) for the past three years (blockchain.com charts), summed by month;
- btc_price_year_start: Bitcoin's US$ price at 00:00 UTC on 1 January each year, and
  the latest price (DefiLlama coin prices), so the website can show what a mining
  machine earns now against the start of the year.

A machine's daily bitcoin is proportional to 1 / difficulty (before fees), so its
bitcoin earnings change by difficulty_start / difficulty_now - 1 and its dollar
earnings by that times price_now / price_start. The website shows those formulas.

blockchain.com's charts run a few weeks behind; `daily_through` records the last day.

    python -m app.ingestion.bitcoin_network                     # update the signal
    python -m app.ingestion.bitcoin_network --preview out.json  # no database
"""
from collections import defaultdict
from datetime import date, datetime, timezone
from typing import Optional

from app.ingestion.agentic import get_json, run

SIGNAL_NAME = "bitcoin_network"
DIFFICULTY_URL = "https://mempool.space/api/v1/mining/difficulty-adjustments/all"
CHART_URL = "https://api.blockchain.info/charts/{name}"
PRICE_HISTORY_URL = "https://coins.llama.fi/prices/historical/{ts}/coingecko:bitcoin"
PRICE_NOW_URL = "https://coins.llama.fi/prices/current/coingecko:bitcoin"
SOURCES = {"mempool": "https://mempool.space/graphs/mining/hashrate-difficulty",
           "blockchain": "https://www.blockchain.com/explorer/charts",
           "defillama": "https://defillama.com/"}
CHARTS = {"transactions": "n-transactions", "fees_usd": "transaction-fees-usd", "revenue_usd": "miners-revenue"}
FIRST_PRICE_YEAR = 2020
MIN_ADJUSTMENTS = 400
MIN_DAYS = 700


def trillions(v: float) -> float:
    """Difficulty in trillions to 6 significant figures, so early years' tiny values aren't rounded to 0."""
    return float(f"{v / 1e12:.6g}")


def utc_day(ts: float) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d")


def adjustments(rows: list) -> list:
    """(date, difficulty) for each adjustment, oldest first. mempool rows are [time, height, difficulty, ratio]."""
    return sorted((utc_day(r[0]), float(r[2])) for r in rows or [] if len(r) >= 3 and r[2])


def in_effect(adjs: list, day: str) -> Optional[float]:
    """The difficulty in effect at the start of `day`: the last adjustment before it."""
    value = None
    for d, v in adjs:
        if d >= day:
            break
        value = v
    return value


def month_ends(adjs: list, today: date) -> dict:
    """YYYY-MM -> difficulty in effect at the month's end (or today for this month), in trillions."""
    out, year, month = {}, int(adjs[0][0][:4]), int(adjs[0][0][5:7])
    while (year, month) <= (today.year, today.month):
        nxt = f"{year + (month == 12)}-{month % 12 + 1:02d}-01"
        v = in_effect(adjs, nxt)  # no adjustment lies in the future, so this month's is the latest
        if v:
            out[f"{year}-{month:02d}"] = trillions(v)
        year, month = year + (month == 12), month % 12 + 1
    return out


def year_starts(adjs: list, today: date) -> dict:
    """Year -> difficulty (trillions) in effect on 1 January, from 2010."""
    return {str(y): trillions(in_effect(adjs, f"{y}-01-01"))
            for y in range(int(adjs[0][0][:4]) + 1, today.year + 1) if in_effect(adjs, f"{y}-01-01")}


def chart(data: dict) -> dict:
    return {utc_day(p["x"]): p["y"] for p in (data or {}).get("values") or [] if p.get("y") is not None}


def fetch_chart(name: str) -> dict:
    url = CHART_URL.format(name=name)
    try:
        return chart(get_json(url, params={"timespan": "3years", "format": "json", "sampled": "false"}, attempts=2, wait=10))
    except Exception:  # noqa: BLE001 - try once more with blockchain.info's default sampling
        return chart(get_json(url, params={"timespan": "3years", "format": "json"}, attempts=1))


def daily_rows(series: dict) -> list:
    days = sorted(set.intersection(*(set(s) for s in series.values())))
    return [{"date": d, **{k: round(series[k][d], 2) for k in series}} for d in days]


def monthly(rows: list) -> dict:
    """YYYY-MM -> days, transactions, fees and revenue summed; averages are worked out from these."""
    out = defaultdict(lambda: {"days": 0, "transactions": 0.0, "fees_usd": 0.0, "revenue_usd": 0.0})
    for r in rows:
        m = out[r["date"][:7]]
        m["days"] += 1
        for k in ("transactions", "fees_usd", "revenue_usd"):
            m[k] += r[k]
    return {k: {f: round(v, 2) for f, v in m.items()} for k, m in sorted(out.items())}


def price_at(day: str) -> Optional[float]:
    ts = int(datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp())
    coin = (get_json(PRICE_HISTORY_URL.format(ts=ts)).get("coins") or {}).get("coingecko:bitcoin") or {}
    return round(coin["price"], 2) if coin.get("price") else None


DIFFICULTY_KEYS = ("adjustments", "adjustment_count", "latest_adjustment", "difficulty_month_end_t", "difficulty_year_start_t")


def build(today: date, stored: Optional[dict], conn) -> tuple:
    # mempool.space is sometimes unreachable from GitHub's runners. Difficulty changes only
    # every two weeks, so then the last run's difficulty figures are kept (and said so) and
    # transactions, fees and prices still update.
    try:
        adjs = adjustments(get_json(DIFFICULTY_URL, attempts=2, wait=5))
    except Exception as exc:  # noqa: BLE001
        if not stored or not stored.get("latest_adjustment"):
            raise
        print(f"Warning: mempool.space unreachable ({type(exc).__name__}); keeping the last difficulty figures.")
        adjs = None
    # blockchain.info's chart API sometimes answers 404 or fails for a while. Each chart is tried
    # twice with the full daily series, then once with its default sampling; if one still fails,
    # the last run's transaction and fee figures are kept (and said so) and the rest updates.
    rows = None
    try:
        rows = daily_rows({k: fetch_chart(v) for k, v in CHARTS.items()})
    except Exception as exc:  # noqa: BLE001
        if not stored or not stored.get("monthly"):
            raise
        print(f"Warning: blockchain.info charts unavailable ({type(exc).__name__}: {str(exc)[:120]}); "
              f"keeping the last transaction and fee figures (through {stored.get('daily_through')}).")
    prices = dict((stored or {}).get("btc_price_year_start") or {})
    for y in range(FIRST_PRICE_YEAR, today.year + 1):
        if str(y) not in prices:
            p = price_at(f"{y}-01-01")
            if p:
                prices[str(y)] = p
    now = (get_json(PRICE_NOW_URL).get("coins") or {}).get("coingecko:bitcoin") or {}
    if adjs:
        difficulty = {
            "adjustments": [{"date": d, "difficulty_t": round(v / 1e12, 4)} for d, v in adjs if d >= "2024-01-01"],
            "adjustment_count": len(adjs), "latest_adjustment": {"date": adjs[-1][0], "difficulty_t": round(adjs[-1][1] / 1e12, 4)},
            "difficulty_month_end_t": month_ends(adjs, today), "difficulty_year_start_t": year_starts(adjs, today),
            "difficulty_as_of": today.isoformat(),
        }
    else:
        difficulty = {k: stored[k] for k in DIFFICULTY_KEYS if k in stored}
        difficulty["difficulty_as_of"] = stored.get("difficulty_as_of") or stored.get("as_of")
    latest = difficulty["latest_adjustment"]
    metadata = {
        "as_of": today.isoformat(), "sources": SOURCES, **difficulty,
        "daily_through": (rows[-1]["date"] if rows else None) if rows is not None else stored.get("daily_through"),
        "monthly": monthly(rows) if rows is not None else stored["monthly"],
        "btc_price_year_start": dict(sorted(prices.items())),
        "btc_price_now": {"usd": round(now["price"], 2), "date": utc_day(now["timestamp"])} if now.get("price") else None,
    }
    return latest["difficulty_t"], metadata


def find_problems(metadata: dict, stored: Optional[dict]) -> list:
    problems = []
    if metadata["adjustment_count"] < MIN_ADJUSTMENTS:
        problems.append(f"only {metadata['adjustment_count']} difficulty adjustments")
    if sum(m["days"] for m in metadata["monthly"].values()) < MIN_DAYS:
        problems.append("under two years of daily transactions and fees")
    if not metadata["btc_price_now"]:
        problems.append("no current Bitcoin price")
    return problems


def describe(m: dict) -> str:
    l = m["latest_adjustment"]
    return f"{SIGNAL_NAME}: difficulty {l['difficulty_t']}T from {l['date']}; fees through {m['daily_through']}"


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
