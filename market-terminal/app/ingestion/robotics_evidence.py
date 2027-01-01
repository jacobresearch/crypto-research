"""Robotics evidence: test results for robots and robot models, and the largest disclosed deals.

Reads app/config/robotics_evidence.yaml, a hand-entered list with the page each item came from,
checks it and stores it as one signal for the website. No network calls. Each test result says
who ran it (the developer, an independent tester, or a research paper), and funding rounds come
only from the company's own announcement. Rounds are never totalled.

    python -m app.ingestion.robotics_evidence                     # update the signal
    python -m app.ingestion.robotics_evidence --preview out.json  # no database
"""
import re
from datetime import date
from pathlib import Path
from typing import Optional

import yaml

from app.ingestion.agentic import run

SIGNAL_NAME = "robotics_evidence"
CONFIG = Path(__file__).resolve().parents[1] / "config" / "robotics_evidence.yaml"
REQUIRED = {
    "results": ("system", "developer", "tested_by", "tester", "date", "test", "what", "result", "source", "url"),
    "rounds": ("company", "amount_usd", "round", "date", "what", "source", "url"),
    "exits": ("company", "kind", "venue", "amount", "date", "what", "source", "url"),
}
TESTED_BY = ("company", "independent", "paper")
EXIT_KINDS = ("ipo", "listing", "acquisition")


def problems_in(data: dict) -> list:
    out = []
    for section, fields in REQUIRED.items():
        seen = set()
        for i, item in enumerate(data.get(section) or []):
            label = f"{section} {i + 1} ({item.get('system') or item.get('company')})"
            missing = [k for k in fields if item.get(k) in (None, "")]
            if missing:
                out.append(f"{label}: missing {', '.join(missing)}")
                continue
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(item["date"])):
                out.append(f"{label}: date must be YYYY-MM-DD")
            if not str(item["url"]).startswith("https://"):
                out.append(f"{label}: source needs an https address")
            if section == "results":
                if item["tested_by"] not in TESTED_BY:
                    out.append(f"{label}: tested_by must be one of {', '.join(TESTED_BY)}")
                if ("value" in item) != ("unit" in item):
                    out.append(f"{label}: value and unit go together")
            if section == "rounds":
                amount, valuation = item["amount_usd"], item.get("valuation_usd")
                if not isinstance(amount, (int, float)) or amount <= 0:
                    out.append(f"{label}: amount_usd must be a positive number")
                elif valuation is not None and valuation < amount:
                    out.append(f"{label}: valuation is smaller than the round")
            if section == "exits" and item["kind"] not in EXIT_KINDS:
                out.append(f"{label}: kind must be one of {', '.join(EXIT_KINDS)}")
            key = (item.get("system") or item.get("company"), item.get("test") or item.get("round") or item.get("kind"))
            if key in seen:
                out.append(f"{label}: entered twice")
            seen.add(key)
    return out


def build(today: date, stored: Optional[dict], conn, config: Path = CONFIG) -> tuple:
    data = yaml.safe_load(config.read_text()) or {}
    by_date = lambda items: sorted(items or [], key=lambda x: str(x.get("date", "")), reverse=True)
    rounds = sorted(data.get("rounds") or [], key=lambda r: -float(r.get("amount_usd") or 0))
    metadata = {
        "as_of": today.isoformat(),
        "results": [{k: str(v) if k == "date" else v for k, v in r.items()} for r in by_date(data.get("results"))],
        "rounds": [{k: str(v) if k == "date" else v for k, v in r.items()} for r in rounds],
        "exits": [{k: str(v) if k == "date" else v for k, v in r.items()} for r in by_date(data.get("exits"))],
        "problems": problems_in(data),
        "notes": "Each item as published, with its source page. Rounds are the largest announced, never a sector total.",
    }
    return float(len(metadata["results"])), metadata


def find_problems(metadata: dict, stored: Optional[dict]) -> list:
    problems = list(metadata["problems"])
    if not metadata["results"]:
        problems.append("no test results in robotics_evidence.yaml")
    return problems


def describe(m: dict) -> str:
    return f"{SIGNAL_NAME}: {len(m['results'])} test results, {len(m['rounds'])} rounds, {len(m['exits'])} exits"


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
