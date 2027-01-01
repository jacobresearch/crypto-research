"""What changed in the website's dashboards since the last briefing.

Most dashboards are built from a signal's metadata (a month-by-month table, a
list of companies), which the briefing's numeric move detector cannot see. This
module reads the headline figure behind each dashboard chart, compares it with
what the last briefing saw, and writes each change as a sentence in code: every
number here is calculated, never written by the model.

A change is reported when a dataset has a new period (a new month or quarter),
or when a daily figure has moved by more than its threshold. It is marked
notable when it sets a record, changes sign, or is the largest move in a while.

    snapshot(conn)          -> {fact key: fact}, stored with the briefing
    changes(previous, now)  -> [change], for the briefing's data section
"""
from typing import Optional

SITE = "https://www.jacobjoseph.net"

# How much a daily figure must move between briefings to be reported.
DAILY_THRESHOLD = 0.02


def _fact(key: str, label: str, value: float, unit: str, period: str, href: str, sector: str,
          history: Optional[list] = None, daily: bool = False, threshold: float = DAILY_THRESHOLD,
          history_label: str = "periods") -> dict:
    """One headline figure. `history` is the series it comes from, oldest first, latest included,
    and `history_label` names its steps ("months", "quarters") for sentences about records."""
    fact = {"key": key, "label": label, "value": float(value), "unit": unit, "period": period,
            "href": f"{SITE}{href}", "sector": sector, "daily": daily, "threshold": threshold,
            "history_label": history_label}
    if history and len(history) >= 3:
        values = [float(v) for v in history]
        latest, earlier = values[-1], values[:-1]
        fact["record"] = "high" if latest > max(earlier) else "low" if latest < min(earlier) else None
        fact["history_points"] = len(values)
        moves = [b - a for a, b in zip(values[:-1], values[1:])]
        last_move = moves[-1]
        bigger_before = [i for i, m in enumerate(moves[:-1]) if abs(m) >= abs(last_move)]
        # Periods since a move at least this large, in either direction.
        fact["largest_move_in"] = len(moves) - 1 - bigger_before[-1] if bigger_before else len(moves)
        fact["previous_period_value"] = earlier[-1]
    return fact


def _sorted(d: dict) -> list:
    return [d[k] for k in sorted(d)]


def _month(ym: str) -> str:
    from datetime import date
    y, m = ym.split("-")[:2]
    return date(int(y), int(m), 1).strftime("%b %Y")


def _quarter(day: str) -> str:
    return f"Q{(int(day[5:7]) - 1) // 3 + 1} {day[:4]}"


# --- One reader per dataset: metadata -> headline facts --------------------------

def hyperscaler_fcf(m: dict) -> list:
    quarters = sorted(m["total"])
    q = quarters[-1]
    fcf = [m["total"][x]["fcf"] for x in quarters]
    href = "/dashboards/ai/financials#hyperscaler-free-cash-flow"
    return [
        _fact("hyperscaler_fcf", "Hyperscaler free cash flow (five companies)", fcf[-1], "usd_bn", _quarter(q), href, "AI", fcf, history_label="quarters"),
        _fact("hyperscaler_capex", "Hyperscaler capex (five companies)", m["total"][q]["capex"], "usd_bn", _quarter(q), href, "AI",
              [m["total"][x]["capex"] for x in quarters], history_label="quarters"),
    ]


def cloud_revenue(m: dict) -> list:
    href = "/dashboards/ai/financials#aws-and-google-cloud-revenue"
    out = []
    for ticker, c in m["companies"].items():
        values = [v / 1000 for v in _sorted(c["quarters"])]
        out.append(_fact(f"{ticker.lower()}_cloud_revenue", f"{c['name']} revenue", values[-1], "usd_bn",
                         _quarter(max(c["quarters"])), href, "AI", values, history_label="quarters"))
    return out


def data_centre_construction(m: dict) -> list:
    months = sorted(m["months"])
    values = [m["months"][x]["data_centers"] for x in months]
    return [_fact("dc_construction", "US data centre construction (annual rate)", values[-1], "usd_bn", _month(months[-1]),
                  "/dashboards/ai/data-centres#us-data-centre-construction-spending", "AI", values, history_label="months")]


def stablecoin_supply(m: dict) -> list:
    totals = [sum(v.values()) for v in _sorted(m["months"])]
    return [_fact("stablecoin_supply", "Stablecoins in circulation", m["latest_total"], "usd_bn", m["latest_day"],
                  "/dashboards/stablecoins/charts#stablecoins-in-circulation", "Stablecoins", totals[:-1] + [m["latest_total"]],
                  daily=True, threshold=0.01, history_label="month-end readings")]


def tokenized_assets(m: dict) -> list:
    daily = _sorted(m.get("daily_totals") or {})
    return [_fact("tokenized_assets", "Tokenized real-world assets", m["total_usd_bn"], "usd_bn", m["as_of"],
                  "/dashboards/tokenization/charts#tokenized-assets-on-chain", "Tokenization", daily or None, daily=True,
                  history_label="daily readings")]


def erc8004_agents(m: dict) -> list:
    return [_fact("erc8004_agents", "AI agents registered on-chain (ERC-8004)", m["agents"], "count", m["as_of"],
                  "/dashboards/ai/agentic-economy#ai-agents-registered-on-chain", "AI", daily=True)]


def mcp_servers(m: dict) -> list:
    return [_fact("mcp_servers", "MCP servers in the official registry", m["servers"], "count", m["as_of"],
                  "/dashboards/ai/agentic-economy#mcp-servers-in-the-official-registry", "AI", daily=True, threshold=0.03)]


def x402_calls(m: dict) -> list:
    return [_fact("x402_calls", "Paid x402 API calls, last 30 days", m["calls_30d"], "count", m["as_of"],
                  "/dashboards/ai/agentic-economy#paid-apis-for-agents-x402-calls", "AI", daily=True, threshold=0.10)]


def jara_orders(m: dict) -> list:
    quarters = sorted(m["quarters"])
    orders = [m["quarters"][q]["orders_units"] for q in quarters]
    q = m["latest"]
    return [_fact("jara_orders", "Japanese robot orders (units)", m["quarters"][q]["orders_units"], "count",
                  f"{q[5:]} {q[:4]}", "/dashboards/robotics/charts#japanese-robot-orders-and-production", "Robotics", orders,
                  history_label="quarters")]


def crypto_market(m: dict) -> list:
    g = m["global"]
    href = "/dashboards/crypto/charts#bitcoin-and-the-market"
    btc_months = _sorted(m.get("btc_month_end_usd") or {})
    return [
        _fact("crypto_market_cap", "Crypto market value", g["market_cap_usd_bn"], "usd_bn", m["as_of"], href, "Crypto",
              daily=True, threshold=0.05),
        _fact("btc_price", "Bitcoin price", g["btc_price_usd"], "usd", m["as_of"], href, "Crypto",
              (btc_months + [g["btc_price_usd"]]) if btc_months else None, daily=True, threshold=0.05,
              history_label="month-end prices"),
        _fact("btc_share", "Bitcoin's share of crypto market value", g["btc_share_pct"], "pct", m["as_of"], href, "Crypto",
              daily=True, threshold=0.02),
    ]


def crypto_inference(m: dict) -> list:
    totals = [sum(v.values()) for v in _sorted(m["days"])]
    return [_fact("crypto_inference", "Crypto AI inference tokens served in a day", m["latest_total"], "tokens", m["latest_day"],
                  "/dashboards/crypto/charts#crypto-ai-inference-tokens-served-each-day", "Crypto", totals,
                  daily=True, threshold=0.15, history_label="days")]


def bank_incidents(m: dict) -> list:
    months = [x for x in sorted(m["months"]) if x != m.get("partial_month")]
    if not months:
        return []
    values = [m["months"][x] for x in months]
    return [_fact("bank_incidents", "Cyber incidents disclosed at banks (last full month)", values[-1], "count",
                  _month(months[-1]), "/dashboards/cybersecurity/charts#cyber-incidents-at-banks", "Cybersecurity", values,
                  history_label="months")]


def chipmaker_decks(m: dict) -> list:
    """Data centre revenue and next-quarter outlook from NVIDIA's and AMD's investor presentations."""
    out = []
    for ticker, c in (m.get("companies") or {}).items():
        quarters = sorted(c["quarters"])

        def dc(q):
            row = c["quarters"][q]
            if "data_center_revenue" in row:
                return row["data_center_revenue"]["value"]
            for a, b in (("dc_hyperscale", "dc_acie"), ("dc_compute", "dc_networking")):
                if a in row and b in row:
                    return row[a]["value"] + row[b]["value"]
            return None
        reported = [q for q in quarters if c["quarters"][q].get("revenue", {}).get("own") and dc(q) is not None]
        if reported:
            q = reported[-1]
            out.append(_fact(f"{ticker.lower()}_dc_revenue", f"{c['name']} data centre revenue", dc(q), "usd_bn",
                             f"Q{q[-1]} {q[:4]}", "/dashboards/ai/semiconductors#nvidia-and-amd-in-data-centres", "AI",
                             [dc(x) for x in reported], history_label="quarters"))
        guided = [q for q in quarters if "guide_revenue" in c["quarters"][q] and not c["quarters"][q].get("revenue", {}).get("own")]
        if guided:
            q = guided[-1]
            out.append(_fact(f"{ticker.lower()}_revenue_outlook", f"{c['name']} revenue outlook", c["quarters"][q]["guide_revenue"]["value"],
                             "usd_bn", f"Q{q[-1]} {q[:4]}", "/dashboards/ai/financials#guidance-against-results", "AI"))
    return out


READERS: dict = {
    "hyperscaler_free_cash_flow": hyperscaler_fcf,
    "cloud_revenue": cloud_revenue,
    "us_data_center_construction": data_centre_construction,
    "stablecoin_supply": stablecoin_supply,
    "tokenized_assets": tokenized_assets,
    "erc8004_agents": erc8004_agents,
    "mcp_registry_servers": mcp_servers,
    "x402_bazaar": x402_calls,
    "jara_robot_statistics": jara_orders,
    "crypto_market": crypto_market,
    "crypto_inference_tokens": crypto_inference,
    "bank_incidents": bank_incidents,
    "company_deck_metrics": chipmaker_decks,
}


def snapshot_from(metadata: dict, readers: Optional[dict] = None) -> tuple:
    """({fact key: fact}, [datasets that could not be read]) from {signal: metadata}."""
    facts, unreadable = {}, []
    for signal, read in (readers or READERS).items():
        meta = metadata.get(signal)
        if not meta:
            continue
        try:
            for fact in read(meta):
                facts[fact["key"]] = fact
        except (KeyError, TypeError, ValueError, IndexError, ZeroDivisionError) as exc:
            unreadable.append(f"{signal}: {type(exc).__name__} {exc}")
    return facts, unreadable


def snapshot(conn) -> tuple:
    with conn.cursor() as cur:
        cur.execute("""
            SELECT DISTINCT ON (signal_name) signal_name, metadata FROM signals
            WHERE signal_name = ANY(%s) ORDER BY signal_name, date DESC;
        """, (list(READERS),))
        return snapshot_from({name: meta for name, meta in cur.fetchall()})


# --- Comparing with the last briefing ----------------------------------------------

def format_value(value: float, unit: str) -> str:
    if unit == "usd_bn":
        sign = "−" if value < 0 else ""
        v = abs(value)
        return f"{sign}${v / 1000:.2f}T" if v >= 1000 else f"{sign}${v:.1f}B"
    if unit == "usd":
        return f"${value:,.0f}"
    if unit == "pct":
        return f"{value:.1f}%"
    if unit in ("count", "tokens"):
        for size, suffix in ((1e12, "T"), (1e9, "B"), (1e6, "M")):
            if abs(value) >= size:
                return f"{value / size:.2f}{suffix}"
        return f"{value:,.0f}"
    return f"{value:,.2f}"


def _change(now: float, before: float, unit: str) -> str:
    if unit == "pct":
        return f"{now - before:+.1f} points"
    if before == 0 or (before < 0) != (now < 0):
        return f"{'up' if now > before else 'down'} {format_value(abs(now - before), unit)}"
    return f"{(now / before - 1) * 100:+.1f}%"


def changes(previous: dict, now: dict) -> list:
    """Changes worth reporting, notable ones first. Empty on the first run (no previous snapshot)."""
    out = []
    if not previous:
        return out
    for key, fact in now.items():
        seen = previous.get(key)
        if not seen:
            continue
        value, unit = fact["value"], fact["unit"]
        new_period = fact["period"] != seen["period"]
        moved = abs(value - seen["value"]) > fact["threshold"] * max(abs(seen["value"]), 1e-9)
        if fact["daily"]:
            if not moved and not (fact.get("record") and new_period):
                continue
        elif not new_period:
            if abs(value - seen["value"]) <= 1e-9 * max(1, abs(seen["value"])):
                continue
            out.append({"sector": fact["sector"], "href": fact["href"], "notable": [],
                        "text": f"{fact['label']}: {fact['period']} revised from {format_value(seen['value'], unit)} "
                                f"to {format_value(value, unit)}."})
            continue

        text = (f"{fact['label']}: {format_value(value, unit)} for {fact['period']}, "
                f"against {format_value(seen['value'], unit)} for {seen['period']} ({_change(value, seen['value'], unit)})")
        notable = []
        span = f"{fact.get('history_points')} {fact['history_label']}"
        if fact.get("record") == "high" and new_period:
            notable.append(f"the highest of the {span} on record" if not fact["daily"]
                           else f"above all of the previous {fact['history_points'] - 1} {fact['history_label']}")
        elif fact.get("record") == "low" and new_period:
            notable.append(f"the lowest of the {span} on record" if not fact["daily"]
                           else f"below all of the previous {fact['history_points'] - 1} {fact['history_label']}")
        if (seen["value"] < 0) != (value < 0) and unit not in ("count", "tokens"):
            notable.append("turned negative" if value < 0 else "turned positive")
        if new_period and not fact["daily"] and fact.get("largest_move_in", 0) >= 12:
            notable.append(f"the largest change in {fact['largest_move_in']} {fact['history_label']}")
        text += "." if not notable else f"; {', '.join(notable)}."
        out.append({"sector": fact["sector"], "href": fact["href"], "notable": notable, "text": text})
    return sorted(out, key=lambda c: (not c["notable"], c["sector"]))


def stored(fact: dict) -> dict:
    """The part of a fact the next briefing compares against."""
    return {k: fact[k] for k in ("value", "unit", "period")}
