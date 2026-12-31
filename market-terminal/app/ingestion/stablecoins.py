"""Stablecoin issuers, backing and chains, for the Stablecoins dashboard.

Total supply by currency comes from stablecoin_supply (app.ingestion.stablecoin_supply).
This import adds who issues the supply, how it is backed and where it lives:

- issuers: the largest stablecoins by US$ value, with their change over 30 days
  and how many chains each is on, plus everything else as one row;
- backing: supply by DefiLlama's peg mechanism (fiat-backed, crypto-backed,
  algorithmic);
- chains: the chains holding the most stablecoins;
- issuer_history: month-end supply of the largest coins over three years, for
  the market-share chart.

Data: DefiLlama stablecoins API (https://stablecoins.llama.fi). Free, no key.

    python -m app.ingestion.stablecoins                      # upsert into signals
    python -m app.ingestion.stablecoins --preview out.json   # write a file, no database
"""
from datetime import date, datetime, timezone
from typing import Optional

from app.ingestion.agentic import get_json, run, shrank

API = "https://stablecoins.llama.fi"
SOURCE_URL = "https://defillama.com/stablecoins"
SIGNAL_NAME = "stablecoin_market"

TOP_ISSUERS = 10
TOP_CHAINS = 10
HISTORY_COINS = 6
HISTORY_MONTHS = 36
MECHANISMS = {"fiat-backed": "Fiat-backed", "crypto-backed": "Crypto-backed", "algorithmic": "Algorithmic"}

# Limits outside which the download must be wrong.
MIN_TOTAL_USD_BN = 100
MIN_ISSUERS = 5
MIN_CHAINS = 5
MAX_SHRINKAGE = 0.25


def usd_value(amounts: Optional[dict], peg: str, price: Optional[float]) -> float:
    """US$ value of a coin's supply. Dollar coins count at $1; others at their price."""
    units = (amounts or {}).get(peg) or 0
    if peg == "peggedUSD":
        return units
    return units * (price or 0)


def build_issuers(coins: list) -> tuple:
    """(issuer rows largest first, backing totals, total US$ billions)."""
    rows, backing, total = [], {}, 0.0
    for coin in coins:
        peg, price = coin.get("pegType", ""), coin.get("price")
        now = usd_value(coin.get("circulating"), peg, price)
        if now <= 0:
            continue
        month_ago = usd_value(coin.get("circulatingPrevMonth"), peg, price)
        total += now
        mechanism = MECHANISMS.get(coin.get("pegMechanism"), "Other")
        backing[mechanism] = backing.get(mechanism, 0) + now
        rows.append({
            "id": str(coin["id"]),
            "name": coin["name"],
            "symbol": coin["symbol"],
            "peg": peg.replace("pegged", ""),
            "mechanism": mechanism,
            "supply_usd_bn": round(now / 1e9, 3),
            "change_30d_pct": round((now / month_ago - 1) * 100, 1) if month_ago > 0 else None,
            "chain_count": len(coin.get("chains") or []),
        })
    rows.sort(key=lambda r: -r["supply_usd_bn"])
    backing_rows = sorted(([k, round(v / 1e9, 3)] for k, v in backing.items()), key=lambda r: -r[1])
    return rows, backing_rows, round(total / 1e9, 3)


def build_chains(chains: list) -> list:
    rows = [[c["name"], round(sum((c.get("totalCirculatingUSD") or {}).values()) / 1e9, 3)] for c in chains]
    return sorted((r for r in rows if r[1] > 0), key=lambda r: -r[1])


def month_ends(points: list, today: date) -> dict:
    """YYYY-MM to US$ billions at the last day of each finished month, for the last HISTORY_MONTHS."""
    months = {}
    for point in sorted(points, key=lambda p: int(p["date"])):
        day = datetime.fromtimestamp(int(point["date"]), tz=timezone.utc).date()
        months[day.strftime("%Y-%m")] = sum((point.get("totalCirculatingUSD") or {}).values()) / 1e9
    finished = sorted(m for m in months if m < today.strftime("%Y-%m"))[-HISTORY_MONTHS:]
    return {m: round(months[m], 3) for m in finished}


def find_problems(metadata: dict, stored: Optional[dict]) -> list:
    problems = []
    if metadata["total_usd_bn"] < MIN_TOTAL_USD_BN:
        problems.append(f"total is only ${metadata['total_usd_bn']:.1f}B")
    if len(metadata["issuers"]) < MIN_ISSUERS:
        problems.append(f"only {len(metadata['issuers'])} issuers")
    if len(metadata["chains"]) < MIN_CHAINS:
        problems.append(f"only {len(metadata['chains'])} chains")
    if not any(i["symbol"] == "USDT" for i in metadata["issuers"]):
        problems.append("Tether (USDT) is missing")
    short = [name for name, months in metadata["issuer_history"].items() if len(months) < 12]
    if len(short) == len(metadata["issuer_history"]):
        problems.append("no coin has a year of history")
    if stored and shrank(metadata["total_usd_bn"], stored.get("total_usd_bn"), MAX_SHRINKAGE):
        problems.append(f"total fell from ${stored['total_usd_bn']:.1f}B to ${metadata['total_usd_bn']:.1f}B")
    return problems


def build(today: date, stored: Optional[dict], conn) -> tuple:
    coins = get_json(f"{API}/stablecoins", {"includePrices": "true"})["peggedAssets"]
    rows, backing, total = build_issuers(coins)
    chains = build_chains(get_json(f"{API}/stablecoinchains"))

    history = {}
    for row in rows[:HISTORY_COINS]:
        points = get_json(f"{API}/stablecoincharts/all", {"stablecoin": row["id"]})
        history[row["symbol"]] = month_ends(points, today)

    shown = rows[:TOP_ISSUERS]
    rest = rows[TOP_ISSUERS:]
    metadata = {
        "as_of": today.isoformat(),
        "total_usd_bn": total,
        "coin_count": len(rows),
        "issuers": shown,
        "other_issuers": {"count": len(rest), "supply_usd_bn": round(sum(r["supply_usd_bn"] for r in rest), 3)},
        "backing": backing,
        "chains": chains[:TOP_CHAINS],
        "other_chains": {"count": len(chains) - TOP_CHAINS if len(chains) > TOP_CHAINS else 0,
                         "supply_usd_bn": round(sum(c[1] for c in chains[TOP_CHAINS:]), 3)},
        "issuer_history": history,
        "source": SOURCE_URL,
    }
    return total, metadata


def describe(m: dict) -> str:
    lead = m["issuers"][0]
    return (f"${m['total_usd_bn']:.1f}B across {m['coin_count']} coins; {lead['symbol']} "
            f"{lead['supply_usd_bn'] / m['total_usd_bn']:.0%}; {len(m['chains'])} chains; "
            f"history for {', '.join(m['issuer_history'])}")


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
