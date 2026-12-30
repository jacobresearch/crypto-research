"""Daily snapshot of AI agents registered under ERC-8004, from 8004scan.

ERC-8004 is an Ethereum standard for agent identity: an agent registers an
on-chain identity, and other parties can leave feedback against it. 8004scan
indexes the registries on each network and publishes running totals, but no
history, so the daily rows build one.

A registration is an identity, not proof of an active agent, and the same agent
can register on several networks, so the sum across networks overstates the
number of distinct agents. Test networks are kept apart from the totals.

Data: 8004scan (https://8004scan.io), public API.

    python -m app.ingestion.erc8004                      # upsert into signals
    python -m app.ingestion.erc8004 --preview out.json   # write a file, no database
"""
from datetime import date
from typing import Optional

from app.ingestion.agentic import get_json, run, shrank

STATS_URL = "https://8004scan.io/api/v1/stats"
SOURCE_URL = "https://8004scan.io"
SIGNAL_NAME = "erc8004_agents"

# Limits outside which the download must be wrong.
MIN_NETWORKS = 10
MIN_AGENTS = 100_000
# Registrations only accumulate, so a fall of more than this means a broken response.
MAX_SHRINKAGE = 0.10


def build_metadata(stats: dict, today: date) -> dict:
    mainnets, testnet_agents = [], 0
    for c in stats.get("chain_stats") or []:
        agents = int(c.get("total_agents") or 0)
        if c.get("is_testnet"):
            testnet_agents += agents
        elif agents:
            mainnets.append({
                "chain_id": c["chain_id"],
                "name": c["name"].removesuffix(" Mainnet").removesuffix(" C-Chain"),
                "agents": agents,
                "new_agents": int(c.get("daily_new_agents") or 0),
                "feedbacks": int(c.get("total_feedbacks") or 0),
                "mcp_agents": int(c.get("mcp_agents") or 0),
                "a2a_agents": int(c.get("a2a_agents") or 0),
            })
    mainnets.sort(key=lambda c: -c["agents"])
    return {
        "as_of": today.isoformat(),
        "agents": sum(c["agents"] for c in mainnets),
        "new_agents": sum(c["new_agents"] for c in mainnets),
        "feedbacks": sum(c["feedbacks"] for c in mainnets),
        "mcp_agents": sum(c["mcp_agents"] for c in mainnets),
        "a2a_agents": sum(c["a2a_agents"] for c in mainnets),
        "testnet_agents": testnet_agents,
        "networks": len(mainnets),
        "chains": mainnets,
        "source": SOURCE_URL,
    }


def find_problems(metadata: dict, stored: Optional[dict]) -> list:
    problems = []
    if metadata["networks"] < MIN_NETWORKS:
        problems.append(f"only {metadata['networks']} networks with agents")
    if metadata["agents"] < MIN_AGENTS:
        problems.append(f"only {metadata['agents']} agents")
    if stored and shrank(metadata["agents"], stored.get("agents"), MAX_SHRINKAGE):
        problems.append(f"agents fell from {stored['agents']} to {metadata['agents']}")
    return problems


def build(today: date, stored: Optional[dict], conn) -> tuple:
    metadata = build_metadata(get_json(STATS_URL), today)
    return metadata["agents"], metadata


def describe(m: dict) -> str:
    return f"{m['agents']:,} agents on {m['networks']} networks, {m['new_agents']:,} new today, {m['testnet_agents']:,} on testnets"


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
