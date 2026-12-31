"""Shared by the agentic economy imports: fetch JSON with retries, check it, store one signal.

Each source is a single signal per day whose metadata holds what its charts
need. Where the source keeps no history (8004scan, the x402 Bazaar), the daily
rows build one.
"""
import argparse
import json
import os
import sys
import time
from datetime import date
from pathlib import Path
from typing import Callable, Optional

import requests

ATTEMPTS = 4
TIMEOUT_SECONDS = 90
# Seconds to wait before each further try at the database. The Mac's network can drop
# for a moment; GitHub's rarely does, and its jobs have time limits.
DB_WAITS = (5,) if os.environ.get("GITHUB_ACTIONS") == "true" else (5, 15, 30, 60)
DB_TIMEOUT_SECONDS = 15
ENV_PATH = Path(__file__).resolve().parents[2] / ".env"

UPSERT_SQL = """
    INSERT INTO signals (signal_name, date, value, metadata)
    VALUES (%s, %s, %s, %s)
    ON CONFLICT (signal_name, date)
    DO UPDATE SET
        value = EXCLUDED.value,
        metadata = EXCLUDED.metadata,
        calculated_at = NOW();
"""


def get_json(url: str, params: Optional[dict] = None, attempts: int = ATTEMPTS, wait: int = 10):
    for attempt in range(1, attempts + 1):
        try:
            response = requests.get(url, params=params, timeout=TIMEOUT_SECONDS)
            response.raise_for_status()
            return response.json()
        except (requests.RequestException, ValueError):
            if attempt == attempts:
                raise
            time.sleep(wait * attempt)


def connect(waits: tuple = DB_WAITS):
    """A database connection, trying again after each of `waits` seconds if it cannot be reached."""
    import psycopg2
    from dotenv import load_dotenv

    load_dotenv(ENV_PATH)
    for wait in waits:
        try:
            return psycopg2.connect(os.environ["DATABASE_URL"], connect_timeout=DB_TIMEOUT_SECONDS)
        except psycopg2.OperationalError as exc:
            print(f"Warning: database not reachable, trying again in {wait}s: {' '.join(str(exc).split())}", file=sys.stderr)
            time.sleep(wait)
    return psycopg2.connect(os.environ["DATABASE_URL"], connect_timeout=DB_TIMEOUT_SECONDS)


def latest_metadata(conn, signal_name: str) -> Optional[dict]:
    with conn.cursor() as cur:
        cur.execute(
            "SELECT metadata FROM signals WHERE signal_name = %s ORDER BY date DESC LIMIT 1;",
            (signal_name,),
        )
        found = cur.fetchone()
    return found[0] if found else None


def shrank(new: float, old: Optional[float], limit: float) -> bool:
    """True if `new` lost more than `limit` (a share) of `old`."""
    return bool(old) and new < old * (1 - limit)


def run(
    signal_name: str,
    build: Callable[[date, Optional[dict], object], tuple],
    find_problems: Callable[[dict, Optional[dict]], list],
    describe: Callable[[dict], str],
) -> None:
    """`build(today, stored, conn)` returns (value, metadata); `conn` is None in a preview."""
    parser = argparse.ArgumentParser(description=f"Import {signal_name}")
    parser.add_argument("--preview", metavar="FILE", help="write the row to FILE instead of the database")
    args = parser.parse_args()

    today = date.today()
    conn = None if args.preview else connect()
    try:
        stored = latest_metadata(conn, signal_name) if conn else None
        value, metadata = build(today, stored, conn)
        problems = find_problems(metadata, stored)
        if problems:
            raise SystemExit(f"{signal_name} failed checks, nothing stored:\n  " + "\n  ".join(problems))
        if conn:
            from psycopg2.extras import Json

            with conn.cursor() as cur:
                cur.execute(UPSERT_SQL, (signal_name, today, value, Json(metadata)))
            conn.commit()
        else:
            row = {"signal_name": signal_name, "date": today.isoformat(), "value": value, "metadata": metadata}
            Path(args.preview).write_text(json.dumps([row]))
    finally:
        if conn:
            conn.close()
    print(f"{signal_name}: {describe(metadata)}")
