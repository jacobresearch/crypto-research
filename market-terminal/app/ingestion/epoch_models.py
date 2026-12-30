"""Epoch AI's notable models, stored as one signal for the AI training chart.

The signal value is the largest training compute (FLOP) of any model. The models
themselves travel in the metadata, because the chart needs all of them at once.

Data: Epoch AI, https://epoch.ai/data/ai-models, free to use with credit (CC BY).

    python -m app.ingestion.epoch_models                      # upsert into signals
    python -m app.ingestion.epoch_models --preview out.json   # write a file, no database
"""
import argparse
import csv
import io
import json
import os
import time
from datetime import date, timedelta
from pathlib import Path
from typing import Optional

import requests

CSV_URL = "https://epoch.ai/data/notable_ai_models.csv"
SIGNAL_NAME = "ai_model_training_compute"
START_DATE = "2018-01-01"

ATTEMPTS = 3
TIMEOUT_SECONDS = 60

# Limits outside which the download must be wrong.
MIN_MODELS = 300
COMPUTE_RANGE = (1e10, 1e30)
MAX_DAYS_SINCE_LAST_MODEL = 180
MAX_SHRINKAGE = 0.10

# Developers with their own colour, matched against the start of each organisation
# name so that Google Brain, DeepMind and so on count as one. The rest are "Other".
DEVELOPERS = {
    "OpenAI": ("OpenAI",),
    "Google": ("Google", "DeepMind"),
    "Meta": ("Meta AI", "Facebook"),
    "Anthropic": ("Anthropic",),
    "xAI": ("xAI",),
    "Alibaba": ("Alibaba",),
    "DeepSeek": ("DeepSeek",),
}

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


def fetch_csv() -> str:
    for attempt in range(1, ATTEMPTS + 1):
        try:
            response = requests.get(CSV_URL, timeout=TIMEOUT_SECONDS)
            response.raise_for_status()
            return response.content.decode("utf-8-sig")
        except requests.RequestException:
            if attempt == ATTEMPTS:
                raise
            time.sleep(5 * attempt)


def developer(organization: str) -> str:
    """The first listed organisation with its own colour, else "Other"."""
    for name in organization.split(","):
        for label, prefixes in DEVELOPERS.items():
            if name.strip().startswith(prefixes):
                return label
    return "Other"


def number(text: str) -> Optional[float]:
    """Three significant figures: these are estimates, and it keeps the payload small.

    Blank for anything that is not a single number, such as two sizes in one cell.
    """
    try:
        return float(f"{float(text):.3g}")
    except ValueError:
        return None


def build_model(row: dict) -> dict:
    model = {
        "name": row["Model"],
        "org": row["Organization"].split(",")[0].strip() or "Unknown",
        "developer": developer(row["Organization"]),
        "date": row["Publication date"],
        "compute": number(row["Training compute (FLOP)"]),
        "confidence": row["Confidence"],
        "parameters": number(row["Parameters"]),
        "cost": number(row["Training compute cost (2023 USD)"]),
        "dataset": number(row["Training dataset size (total)"]),
        # Dataset size is counted in tokens for language models, and in images,
        # videos and so on for others.
        "tokens": "Language" in row["Domain"],
        "hours": number(row["Training time (hours)"]),
        "frontier": row["Frontier model"] == "True",
    }
    return {key: value for key, value in model.items() if value not in (None, "", False)}


def build_metadata(text: str, today: date) -> dict:
    rows = [r for r in csv.DictReader(io.StringIO(text)) if r["Publication date"] >= START_DATE]
    models = [build_model(r) for r in rows]
    models = sorted((m for m in models if "compute" in m), key=lambda m: m["date"])
    year_ago = (today - timedelta(days=365)).isoformat()
    recent = [r for r in rows if r["Publication date"] >= year_ago]
    return {
        "models": models,
        "recent_total": len(recent),
        "recent_with_compute": sum(m["date"] >= year_ago for m in models),
    }


def find_problems(metadata: dict, stored: Optional[dict], today: date) -> list:
    """Every reason not to store this data. Empty means it is safe."""
    models = metadata["models"]
    if len(models) < MIN_MODELS:
        return [f"only {len(models)} models"]
    problems = [
        f"{m['name']}: compute {m['compute']} is out of range"
        for m in models
        if not COMPUTE_RANGE[0] < m["compute"] < COMPUTE_RANGE[1]
    ]
    problems += [f"{m['name']}: released in the future" for m in models if m["date"] > today.isoformat()]
    if (today - date.fromisoformat(models[-1]["date"])).days > MAX_DAYS_SINCE_LAST_MODEL:
        problems.append(f"newest model is from {models[-1]['date']}")
    if stored and len(models) < len(stored["models"]) * (1 - MAX_SHRINKAGE):
        problems.append(f"dropped from {len(stored['models'])} to {len(models)} models")
    return problems


def largest(metadata: dict) -> dict:
    return max(metadata["models"], key=lambda m: m["compute"])


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--preview", metavar="FILE", help="write the row to FILE instead of the database")
    args = parser.parse_args()

    today = date.today()
    metadata = build_metadata(fetch_csv(), today)
    top = largest(metadata)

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
                    (SIGNAL_NAME,),
                )
                found = cur.fetchone()
                stored = found[0] if found else None

        problems = find_problems(metadata, stored, today)
        if problems:
            raise SystemExit("Epoch data failed checks, nothing stored:\n  " + "\n  ".join(problems))

        if conn:
            with conn.cursor() as cur:
                cur.execute(UPSERT_SQL, (SIGNAL_NAME, today, top["compute"], Json(metadata)))
            conn.commit()
        else:
            row = {
                "signal_name": SIGNAL_NAME,
                "date": today.isoformat(),
                "value": top["compute"],
                "metadata": metadata,
            }
            Path(args.preview).write_text(json.dumps([row]))
    finally:
        if conn:
            conn.close()

    print(f"Epoch: {len(metadata['models'])} models since {START_DATE[:4]}, largest {top['name']}")
    print(f"  past year: {metadata['recent_with_compute']} of {metadata['recent_total']} have compute")
    if stored and largest(stored)["name"] != top["name"]:
        # Shows as a warning on the GitHub Actions run page.
        print(f"::warning title=Review the AI training commentary::New largest model: {top['name']}")


if __name__ == "__main__":
    main()
