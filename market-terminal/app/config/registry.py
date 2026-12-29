"""Candidate IDs are permanent. Change labels independently of category membership."""
import json
from pathlib import Path

ROOT = Path(__file__).parent
ALIASES = {"Paytm": "one97-communications", "Franklin Templeton": "franklin-resources"}
LAUNCH = {
    "ai": "microsoft alphabet amazon meta oracle nvidia broadcom tsmc",
    "robotics": "fanuc yaskawa teradyne symbotic intuitive-surgical tesla autostore rockwell-automation",
    "payments": "visa mastercard paypal adyen fiserv block wise stripe",
    "tokenization": "securitize bullish blackrock franklin-resources circle coinbase broadridge wisdomtree",
    "fintech": "revolut robinhood nu-holdings sofi chime interactive-brokers klarna affirm",
}


def unique_keys(items):
    result = dict(items)
    if len(result) != len(items):
        raise ValueError("Duplicate registry key")
    return result


def load(name):
    return json.loads((ROOT / name).read_text(encoding="utf8"), object_pairs_hook=unique_keys)


def registry():
    entities = load("entities.json")
    categories = load("coverage.json")
    rows = []
    for sector, groups in categories.items():
        priority = set(LAUNCH.get(sector, "").split())
        members = set()
        for category, ids in groups.items():
            if not ids or len(ids) != len(set(ids)):
                raise ValueError(category)
            members.update(ids)
            rows.extend((i, sector, category, i in priority) for i in ids)
        if not priority <= members or (sector in LAUNCH and len(priority) != 8):
            raise ValueError(sector)
    if set(categories) != set(LAUNCH) | {"macro"} or set(entities) != {r[0] for r in rows}:
        raise ValueError("Unmapped company or industry")
    return entities, rows
