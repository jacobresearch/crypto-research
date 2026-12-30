"""Shared by the Epoch AI imports: download a CSV, check it, store it as one signal.

Each dataset is a single signal whose metadata holds every item, because the
charts need all of them at once. The value is the dataset's headline number.

Data: Epoch AI, https://epoch.ai/data, free to use with credit (CC BY).
"""
import argparse
import csv
import io
import json
import os
import time
import zipfile
from datetime import date
from pathlib import Path
from typing import Callable, Optional, Sequence, Union

import requests

ATTEMPTS = 3
TIMEOUT_SECONDS = 60
# Losing more than this share of the items stored last time means a broken file.
MAX_SHRINKAGE = 0.10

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


def fetch_bytes(url: str) -> bytes:
    for attempt in range(1, ATTEMPTS + 1):
        try:
            response = requests.get(url, timeout=TIMEOUT_SECONDS)
            response.raise_for_status()
            return response.content
        except requests.RequestException:
            if attempt == ATTEMPTS:
                raise
            time.sleep(5 * attempt)


def fetch_csv(url: str, downloads: Optional[dict] = None) -> str:
    """A CSV's text. "archive.zip#file.csv" reads one file from inside a zip, and
    `downloads` keeps each zip so that several files from it cost one download."""
    url, _, member = url.partition("#")
    downloads = {} if downloads is None else downloads
    if url not in downloads:
        downloads[url] = fetch_bytes(url)
    content = downloads[url]
    if member:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            content = archive.read(member)
    return content.decode("utf-8-sig")


def read_rows(text: str) -> list:
    return list(csv.DictReader(io.StringIO(text)))


def number(text: str) -> Optional[float]:
    """Three significant figures: these are estimates, and it keeps the payload small.

    Blank for anything that is not a single number, such as two sizes in one cell.
    """
    try:
        return float(f"{float(text):.3g}")
    except ValueError:
        return None


def drop_blanks(item: dict) -> dict:
    return {key: value for key, value in item.items() if value not in (None, "", False)}


def run(
    urls: Union[str, Sequence[str]],
    signal_name: str,
    items_key: str,
    size_key: str,
    build: Callable[..., dict],
    find_problems: Callable[[dict, date], list],
) -> None:
    """Import one dataset. `build` takes each CSV's text, in the order of `urls`,
    then today's date. It returns metadata with its items under `items_key`; the
    item with the largest `size_key` gives the signal value."""
    parser = argparse.ArgumentParser(description=f"Import {signal_name} from Epoch AI")
    parser.add_argument("--preview", metavar="FILE", help="write the row to FILE instead of the database")
    args = parser.parse_args()

    def largest(metadata: dict) -> dict:
        return max(metadata[items_key], key=lambda item: item[size_key])

    today = date.today()
    downloads = {}
    texts = [fetch_csv(u, downloads) for u in ([urls] if isinstance(urls, str) else urls)]
    metadata = build(*texts, today)
    conn, stored = None, None
    if not args.preview:
        import psycopg2
        from dotenv import load_dotenv
        from psycopg2.extras import Json

        load_dotenv(ENV_PATH)
        conn = psycopg2.connect(os.environ["DATABASE_URL"])
    try:
        if conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT metadata FROM signals WHERE signal_name = %s ORDER BY date DESC LIMIT 1;",
                    (signal_name,),
                )
                found = cur.fetchone()
                stored = found[0] if found else None

        problems = find_problems(metadata, today)
        if stored:
            problems += shrinkage(len(stored[items_key]), len(metadata[items_key]))
        if problems:
            raise SystemExit(
                f"{signal_name} failed checks, nothing stored:\n  " + "\n  ".join(problems)
            )

        top = largest(metadata)
        # The value goes into a numeric column: catch a wrong size_key here, in
        # preview runs too, rather than as a database error.
        if not isinstance(top[size_key], (int, float)) or isinstance(top[size_key], bool):
            raise SystemExit(f"{signal_name}: {size_key} must be a number, got {top[size_key]!r}")
        if conn:
            with conn.cursor() as cur:
                cur.execute(UPSERT_SQL, (signal_name, today, top[size_key], Json(metadata)))
            conn.commit()
        else:
            row = {
                "signal_name": signal_name,
                "date": today.isoformat(),
                "value": top[size_key],
                "metadata": metadata,
            }
            Path(args.preview).write_text(json.dumps([row]))
    finally:
        if conn:
            conn.close()

    print(f"{signal_name}: {len(metadata[items_key])} {items_key}, largest {top['name']}")
    if stored and largest(stored)["name"] != top["name"]:
        # Shows as a warning on the GitHub Actions run page.
        print(f"::warning title=Review the AI commentary::{signal_name}: new largest, {top['name']}")


def shrinkage(before: int, after: int) -> list:
    if after < before * (1 - MAX_SHRINKAGE):
        return [f"dropped from {before} to {after} items"]
    return []
