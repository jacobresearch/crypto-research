"""Daily record of AI model token prices from Models.dev, building our own price history.

Models.dev (https://models.dev, MIT licence) lists each provider's current price
per million tokens, context window and other details, but keeps no history.
This import keeps one: a row per listing (provider + model) for each stretch of
days its details stayed the same. `valid_from` is the first day seen with those
details and `last_seen` the latest, so any day's prices can be rebuilt without
storing ten thousand identical rows a day. A listing that disappears simply
stops being seen.

These are list prices to customers, not the providers' own cost of running
the models. Many providers resell the same model; `first_party` marks a lab's
own API, which is the price to use when comparing models.

    python -m app.ingestion.models_dev                      # record today's prices
    python -m app.ingestion.models_dev --preview out.json   # write a summary, no database
"""
import argparse
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import requests

API_URL = "https://models.dev/api.json"
TIMEOUT_SECONDS = 60
ENV_PATH = Path(__file__).resolve().parents[2] / ".env"

# Providers that are the lab behind the models they list.
FIRST_PARTY = {
    "openai", "anthropic", "google", "xai", "mistral", "deepseek", "alibaba", "moonshotai",
    "zhipuai", "zai", "meta", "cohere", "minimax", "perplexity",
}

# Limits outside which the download must be wrong.
MIN_PRICED_LISTINGS = 3_000
MIN_FIRST_PARTY_PROVIDERS = 8
MAX_PRICE_PER_MILLION = 10_000
# Losing more than this share of yesterday's listings means a broken file.
MAX_SHRINKAGE = 0.30

SCHEMA_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS model_price_history (
        id SERIAL PRIMARY KEY,
        provider TEXT NOT NULL,
        model_id TEXT NOT NULL,
        model_name TEXT,
        family TEXT,
        first_party BOOLEAN NOT NULL,
        input_per_million NUMERIC,
        output_per_million NUMERIC,
        cost JSONB,
        context_window BIGINT,
        output_limit BIGINT,
        reasoning BOOLEAN,
        open_weights BOOLEAN,
        release_date TEXT,
        status TEXT,
        fingerprint TEXT NOT NULL,
        valid_from DATE NOT NULL,
        last_seen DATE NOT NULL,
        ingested_at TIMESTAMP DEFAULT NOW(),
        UNIQUE (provider, model_id, valid_from)
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS model_price_history_latest
        ON model_price_history (provider, model_id, valid_from DESC);
    """,
]

LATEST_SQL = """
    SELECT DISTINCT ON (provider, model_id) id, provider, model_id, fingerprint, last_seen
    FROM model_price_history
    ORDER BY provider, model_id, valid_from DESC;
"""

INSERT_SQL = """
    INSERT INTO model_price_history (
        provider, model_id, model_name, family, first_party, input_per_million,
        output_per_million, cost, context_window, output_limit, reasoning, open_weights,
        release_date, status, fingerprint, valid_from, last_seen
    )
    VALUES %s
    ON CONFLICT (provider, model_id, valid_from) DO UPDATE SET
        model_name = EXCLUDED.model_name,
        family = EXCLUDED.family,
        first_party = EXCLUDED.first_party,
        input_per_million = EXCLUDED.input_per_million,
        output_per_million = EXCLUDED.output_per_million,
        cost = EXCLUDED.cost,
        context_window = EXCLUDED.context_window,
        output_limit = EXCLUDED.output_limit,
        reasoning = EXCLUDED.reasoning,
        open_weights = EXCLUDED.open_weights,
        release_date = EXCLUDED.release_date,
        status = EXCLUDED.status,
        fingerprint = EXCLUDED.fingerprint,
        last_seen = EXCLUDED.last_seen,
        ingested_at = NOW();
"""

FIELDS = (
    "provider", "model_id", "model_name", "family", "first_party", "input_per_million",
    "output_per_million", "cost", "context_window", "output_limit", "reasoning",
    "open_weights", "release_date", "status",
)


def fetch() -> dict:
    response = requests.get(API_URL, timeout=TIMEOUT_SECONDS)
    response.raise_for_status()
    return response.json()


def price(cost: dict, key: str) -> Optional[float]:
    value = cost.get(key)
    return float(value) if isinstance(value, (int, float)) else None


def build_listings(data: dict) -> list:
    """One listing per provider and model that has a price, with its fingerprint."""
    listings = []
    for provider_id, provider in data.items():
        for model_id, model in (provider.get("models") or {}).items():
            cost = model.get("cost")
            if not isinstance(cost, dict) or price(cost, "input") is None:
                continue
            limit = model.get("limit") or {}
            listing = {
                "provider": provider_id,
                "model_id": model_id,
                "model_name": model.get("name"),
                "family": model.get("family"),
                "first_party": provider_id in FIRST_PARTY,
                "input_per_million": price(cost, "input"),
                "output_per_million": price(cost, "output"),
                "cost": cost,
                "context_window": limit.get("context"),
                "output_limit": limit.get("output"),
                "reasoning": model.get("reasoning"),
                "open_weights": model.get("open_weights"),
                "release_date": model.get("release_date"),
                "status": model.get("status"),
            }
            # Any change to these details starts a new stretch.
            canonical = json.dumps({k: listing[k] for k in FIELDS}, sort_keys=True, default=str)
            listing["fingerprint"] = hashlib.sha256(canonical.encode()).hexdigest()[:16]
            listings.append(listing)
    return listings


def find_problems(listings: list, seen_yesterday: Optional[int]) -> list:
    """Every reason not to store this data. Empty means it is safe."""
    problems = []
    if len(listings) < MIN_PRICED_LISTINGS:
        problems.append(f"only {len(listings)} priced listings")
    first_party = {l["provider"] for l in listings if l["first_party"]}
    if len(first_party) < MIN_FIRST_PARTY_PROVIDERS:
        problems.append(f"only {len(first_party)} first-party providers: {sorted(first_party)}")
    for l in listings:
        for key in ("input_per_million", "output_per_million"):
            value = l[key]
            if value is not None and not 0 <= value <= MAX_PRICE_PER_MILLION:
                problems.append(f"{l['provider']}/{l['model_id']}: {key} {value} is out of range")
    if seen_yesterday and len(listings) < seen_yesterday * (1 - MAX_SHRINKAGE):
        problems.append(f"dropped from {seen_yesterday} to {len(listings)} listings")
    return problems


def plan(listings: list, latest: dict, today) -> tuple:
    """(rows to insert, ids whose last_seen moves to today), against each listing's
    latest stored stretch: keyed by (provider, model_id) as (id, fingerprint)."""
    inserts, unchanged = [], []
    for l in listings:
        held = latest.get((l["provider"], l["model_id"]))
        if held and held[1] == l["fingerprint"]:
            unchanged.append(held[0])
        else:
            inserts.append(l)
    return inserts, unchanged


def store(conn, listings: list, today) -> dict:
    from psycopg2.extras import Json, execute_values

    with conn.cursor() as cur:
        for statement in SCHEMA_STATEMENTS:
            cur.execute(statement)
        cur.execute(LATEST_SQL)
        stored = cur.fetchall()
        latest = {(p, m): (i, f) for i, p, m, f, _ in stored}
        yesterday = max((seen for *_, seen in stored), default=None)
        seen_yesterday = sum(1 for *_, seen in stored if seen == yesterday) if yesterday else None

        problems = find_problems(listings, seen_yesterday)
        if problems:
            raise SystemExit("Models.dev data failed checks, nothing stored:\n  " + "\n  ".join(problems))

        inserts, unchanged = plan(listings, latest, today)
        if unchanged:
            cur.execute(
                "UPDATE model_price_history SET last_seen = %s WHERE id = ANY(%s);",
                (today, unchanged),
            )
        if inserts:
            rows = [
                tuple(Json(l[k]) if k == "cost" else l[k] for k in FIELDS)
                + (l["fingerprint"], today, today)
                for l in inserts
            ]
            execute_values(cur, INSERT_SQL, rows)
    conn.commit()
    return {"unchanged": len(unchanged), "new_or_changed": len(inserts), "first_run": not stored}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--preview", metavar="FILE", help="write a summary to FILE instead of the database")
    args = parser.parse_args()

    # UTC, to line up with the UTC-scheduled daily GitHub Actions run.
    today = datetime.now(timezone.utc).date()
    listings = build_listings(fetch())
    first_party = [l for l in listings if l["first_party"]]

    if args.preview:
        problems = find_problems(listings, None)
        summary = {
            "date": today.isoformat(),
            "listings": len(listings),
            "first_party": len(first_party),
            "providers": len({l["provider"] for l in listings}),
            "problems": problems,
            "sample": first_party[:5],
        }
        Path(args.preview).write_text(json.dumps(summary, indent=2, default=str))
        result = {"preview": args.preview}
    else:
        import psycopg2
        from dotenv import load_dotenv

        load_dotenv(ENV_PATH)
        conn = psycopg2.connect(os.environ["DATABASE_URL"])
        try:
            result = store(conn, listings, today)
        finally:
            conn.close()

    print(f"Models.dev {today}: {len(listings)} priced listings, {len(first_party)} first party")
    print(f"  {result}")


if __name__ == "__main__":
    main()
