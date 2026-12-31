"""The crypto market: size, where it trades and who holds it, for the Crypto dashboard.

- global: total market value, 24-hour volume and Bitcoin's and Ether's shares;
- exchanges: the ten most trusted spot exchanges on CoinGecko's ranking, with a
  year of monthly volume each, in US dollars;
- dex_monthly: on-chain (decentralised) exchange volume by month for two years,
  leaving out venues DefiLlama lists that trade off-chain, such as prediction
  markets; dex_venues: the largest on-chain venues over 30 days;
- derivatives: the largest derivatives exchanges by open interest;
- treasuries: Bitcoin and Ether held by listed companies.

Each day's totals are also kept from run to run in `daily`, so history builds for
figures the sources only give as a snapshot (open interest, company holdings).

Data: CoinGecko public API and DefiLlama (both free, no key).

    python -m app.ingestion.crypto_market                      # upsert into signals
    python -m app.ingestion.crypto_market --preview out.json   # write a file, no database
"""
import re
import time
from datetime import date, datetime, timezone
from typing import Optional

from app.ingestion.agentic import get_json, run, shrank
from app.ingestion.tokenization import PAUSE_SECONDS, get

SIGNAL_NAME = "crypto_market"
COINGECKO_URL = "https://www.coingecko.com/en/exchanges"
DEFILLAMA_DEX_URL = "https://defillama.com/dexs"
DEX_API = "https://api.llama.fi/overview/dexs"

TOP_EXCHANGES = 10
TOP_DEX_VENUES = 10
TOP_DERIVATIVES = 8
TOP_COMPANIES = 10
DEX_MONTHS = 24
VOLUME_DAYS = 365

# Limits outside which the download must be wrong.
MIN_MARKET_CAP_USD_BN = 500
MIN_EXCHANGES = 6
MAX_SHRINKAGE = 0.5


def bn(v) -> float:
    return round(float(v or 0) / 1e9, 3)


def month_of(seconds: float) -> str:
    return datetime.fromtimestamp(seconds, tz=timezone.utc).strftime("%Y-%m")


def finished(months: dict, today: date, keep: int) -> dict:
    """The last `keep` finished months, rounded to US$ billions."""
    current = today.strftime("%Y-%m")
    done = sorted(m for m in months if m < current)[-keep:]
    return {m: round(months[m] / 1e9, 3) for m in done}


def btc_prices(chart: dict) -> dict:
    """Day (YYYY-MM-DD) to Bitcoin's US$ price, from CoinGecko's market_chart."""
    return {datetime.fromtimestamp(ms / 1000, tz=timezone.utc).date().isoformat(): price
            for ms, price in chart.get("prices", [])}


def exchange_months(points: list, prices: dict, today: date) -> dict:
    """Daily volume in BTC to monthly volume in US$ billions, valued at each day's price."""
    months = {}
    for ms, volume_btc in points:
        day = datetime.fromtimestamp(ms / 1000, tz=timezone.utc).date().isoformat()
        price = prices.get(day)
        if price is None:
            continue
        key = day[:7]
        months[key] = months.get(key, 0) + float(volume_btc) * price
    return finished(months, today, 12)


def offchain_venues(protocols: list) -> set:
    """Venues DefiLlama lists among DEXs that trade off-chain, such as prediction markets."""
    return {p["name"] for p in protocols
            if "Off Chain" in (p.get("chains") or []) or "prediction" in (p.get("category") or "").lower()}


def dex_history(breakdown: list, offchain: set, today: date) -> dict:
    months = {}
    for ts, parts in breakdown:
        on_chain = sum(v for name, v in parts.items() if name not in offchain and v)
        key = month_of(int(ts))
        months[key] = months.get(key, 0) + on_chain
    return finished(months, today, DEX_MONTHS)


def dex_venues(protocols: list, offchain: set) -> list:
    """The largest on-chain venues by 30-day volume, with versions of one protocol combined."""
    grouped = {}
    for p in sorted(protocols, key=lambda p: -(p.get("total30d") or 0)):
        if p["name"] in offchain or not p.get("total30d"):
            continue
        key = p.get("parentProtocol") or p["name"]
        # Named after its largest version, without the version number: "Uniswap V3" is "Uniswap".
        row = grouped.setdefault(key, {"name": re.sub(r"\s+V\d+(\.\d+)?$", "", p.get("displayName") or p["name"]),
                                       "volume_30d_usd_bn": 0.0, "chains": set()})
        row["volume_30d_usd_bn"] += p["total30d"]
        row["chains"].update(c for c in p.get("chains") or [] if c != "Off Chain")
    rows = sorted(grouped.values(), key=lambda r: -r["volume_30d_usd_bn"])
    return [{"name": r["name"], "volume_30d_usd_bn": bn(r["volume_30d_usd_bn"]), "chain_count": len(r["chains"])} for r in rows]


def treasury(data: dict) -> dict:
    return {
        "total_holdings": round(data.get("total_holdings") or 0, 2),
        "total_value_usd_bn": bn(data.get("total_value_usd")),
        "share_of_supply_pct": data.get("market_cap_dominance"),
        "company_count": len(data.get("companies") or []),
        "companies": [
            {"name": c["name"], "symbol": c.get("symbol"), "country": c.get("country"),
             "holdings": c.get("total_holdings"), "value_usd_bn": bn(c.get("total_current_value_usd")),
             "share_of_supply_pct": c.get("percentage_of_total_supply")}
            for c in sorted(data.get("companies") or [], key=lambda c: -(c.get("total_holdings") or 0))[:TOP_COMPANIES]
        ],
    }


def find_problems(metadata: dict, stored: Optional[dict]) -> list:
    problems = []
    cap = metadata["global"]["market_cap_usd_bn"]
    if cap < MIN_MARKET_CAP_USD_BN:
        problems.append(f"total market value is only ${cap:.0f}B")
    with_history = [e for e in metadata["exchanges"] if len(e["monthly_volume_usd_bn"]) >= 6]
    if len(with_history) < MIN_EXCHANGES:
        problems.append(f"only {len(with_history)} exchanges with six months of volume")
    if len(metadata["dex_monthly_usd_bn"]) < 12:
        problems.append("under a year of DEX volume")
    if not metadata["treasuries"]["bitcoin"]["companies"]:
        problems.append("no company Bitcoin holdings")
    if stored and shrank(cap, (stored.get("global") or {}).get("market_cap_usd_bn"), MAX_SHRINKAGE):
        problems.append(f"market value fell from ${stored['global']['market_cap_usd_bn']:.0f}B to ${cap:.0f}B in a day")
    return problems


def build(today: date, stored: Optional[dict], conn) -> tuple:
    calls = []

    def gecko(path, params=None):
        if calls:
            time.sleep(PAUSE_SECONDS)
        calls.append(path)
        return get(path, params)

    g = gecko("/global")["data"]
    prices = btc_prices(gecko("/coins/bitcoin/market_chart", {"vs_currency": "usd", "days": VOLUME_DAYS, "interval": "daily"}))
    btc_now = prices[max(prices)]

    exchanges = []
    for e in gecko("/exchanges", {"per_page": TOP_EXCHANGES})[:TOP_EXCHANGES]:
        points = gecko(f"/exchanges/{e['id']}/volume_chart", {"days": VOLUME_DAYS})
        exchanges.append({
            "id": e["id"], "name": e["name"], "country": e.get("country"), "trust_rank": e.get("trust_score_rank"),
            "volume_24h_usd_bn": bn((e.get("trade_volume_24h_btc") or 0) * btc_now),
            "monthly_volume_usd_bn": exchange_months(points, prices, today),
        })

    derivatives = [
        {"name": d["name"], "open_interest_usd_bn": bn((d.get("open_interest_btc") or 0) * btc_now),
         "volume_24h_usd_bn": bn(float(d.get("trade_volume_24h_btc") or 0) * btc_now)}
        for d in gecko("/derivatives/exchanges", {"order": "open_interest_btc_desc", "per_page": TOP_DERIVATIVES})[:TOP_DERIVATIVES]
    ]
    treasuries = {coin: treasury(gecko(f"/companies/public_treasury/{coin}")) for coin in ("bitcoin", "ethereum")}

    dex = get_json(DEX_API, {"excludeTotalDataChart": "true", "excludeTotalDataChartBreakdown": "false"})
    offchain = offchain_venues(dex["protocols"])

    metadata = {
        "as_of": today.isoformat(),
        "global": {
            "market_cap_usd_bn": bn(g["total_market_cap"]["usd"]),
            "volume_24h_usd_bn": bn(g["total_volume"]["usd"]),
            "market_cap_change_24h_pct": round(g.get("market_cap_change_percentage_24h_usd") or 0, 2),
            "btc_share_pct": round(g["market_cap_percentage"].get("btc", 0), 2),
            "eth_share_pct": round(g["market_cap_percentage"].get("eth", 0), 2),
            "btc_price_usd": round(btc_now, 2),
        },
        "btc_month_end_usd": {m: round(p, 2) for m, p in sorted({d[:7]: prices[d] for d in sorted(prices)}.items())
                              if m < today.strftime("%Y-%m")},
        "exchanges": exchanges,
        "dex_monthly_usd_bn": dex_history(dex["totalDataChartBreakdown"], offchain, today),
        "dex_venues": dex_venues(dex["protocols"], offchain)[:TOP_DEX_VENUES],
        "dex_offchain_left_out": sorted(offchain),
        "derivatives": derivatives,
        "treasuries": treasuries,
        "sources": {"coingecko": COINGECKO_URL, "defillama": DEFILLAMA_DEX_URL},
    }
    daily = dict((stored or {}).get("daily", {}))
    daily[today.isoformat()] = {
        "market_cap_usd_bn": metadata["global"]["market_cap_usd_bn"],
        "open_interest_usd_bn": round(sum(d["open_interest_usd_bn"] for d in derivatives), 3),
        "company_btc": treasuries["bitcoin"]["total_holdings"],
        "company_eth": treasuries["ethereum"]["total_holdings"],
    }
    metadata["daily"] = dict(sorted(daily.items()))
    return metadata["global"]["market_cap_usd_bn"], metadata


def describe(m: dict) -> str:
    g = m["global"]
    last = max(m["dex_monthly_usd_bn"]) if m["dex_monthly_usd_bn"] else "none"
    return (f"market ${g['market_cap_usd_bn']:.0f}B, BTC {g['btc_share_pct']:.1f}%; {len(m['exchanges'])} exchanges; "
            f"DEX months to {last}; companies hold {m['treasuries']['bitcoin']['total_holdings']:,.0f} BTC")


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
