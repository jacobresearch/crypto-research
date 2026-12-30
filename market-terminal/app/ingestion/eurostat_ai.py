"""Enterprise AI adoption in Europe from Eurostat, stored as one signal for the adoption charts.

The share of enterprises using at least one AI technology (indicator E_AI_TANY in
dataset isoc_eb_ai), by country and company size, for enterprises with 10 or more
people outside farming, mining and finance. Eurostat surveys this most years.

The technologies counted have grown: generating pictures, video and sound was
added in 2025, for example, which lifts that year's share. The import finds such
additions itself, as any technology whose figures start after the first year, so
the charts can mark the years they affect.

Data: Eurostat, free to reuse with acknowledgement of the source
(https://ec.europa.eu/eurostat/about-us/policies/copyright).

    python -m app.ingestion.eurostat_ai                      # upsert into signals
    python -m app.ingestion.eurostat_ai --preview out.json   # write a file, no database
"""
import argparse
import json
import os
import time
from datetime import date
from pathlib import Path
from typing import Optional

import requests

API_URL = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/isoc_eb_ai"
DATASET_URL = "https://ec.europa.eu/eurostat/databrowser/view/isoc_eb_ai/default/table"
SIGNAL_NAME = "eu_enterprise_ai_adoption"
HEADLINE = "E_AI_TANY"
SIZES = ("GE10", "10-49", "50-249", "GE250")
# Totals and counts of technologies, not technologies themselves.
NOT_TECHNOLOGIES = {"E_AI_TANY", "E_AI_TX", "E_AI_TGE2", "E_AI_TGE3"}
EU = "EU27_2020"

ATTEMPTS = 3
TIMEOUT_SECONDS = 120
ENV_PATH = Path(__file__).resolve().parents[2] / ".env"

# Limits outside which the download must be wrong.
MIN_COUNTRIES = 25
MIN_YEARS = 3
MAX_DAYS_SINCE_LATEST_YEAR = 2 * 365 + 200
# Losing more than this share of the values stored last time means a broken file.
MAX_SHRINKAGE = 0.10

UPSERT_SQL = """
    INSERT INTO signals (signal_name, date, value, metadata)
    VALUES (%s, %s, %s, %s)
    ON CONFLICT (signal_name, date)
    DO UPDATE SET
        value = EXCLUDED.value,
        metadata = EXCLUDED.metadata,
        calculated_at = NOW();
"""


def fetch(params: dict) -> dict:
    for attempt in range(1, ATTEMPTS + 1):
        try:
            response = requests.get(API_URL, params={"format": "JSON", "lang": "EN", **params}, timeout=TIMEOUT_SECONDS)
            response.raise_for_status()
            return response.json()
        except requests.RequestException:
            if attempt == ATTEMPTS:
                raise
            time.sleep(10 * attempt)


def cells(data: dict):
    """Each value in a JSON-stat response as ({dimension: code}, value, status flag)."""
    ids, sizes = data["id"], data["size"]
    codes = {d: {i: c for c, i in data["dimension"][d]["category"]["index"].items()} for d in ids}
    status = data.get("status") or {}
    for position, value in data["value"].items():
        p, cell = int(position), {}
        for d, n in zip(reversed(ids), reversed(sizes)):
            cell[d] = codes[d][p % n]
            p //= n
        yield cell, value, status.get(position)


def labels(data: dict, dimension: str) -> dict:
    return data["dimension"][dimension]["category"]["label"]


def build_metadata(headline: dict, technologies: dict, today: date) -> dict:
    """`headline`: E_AI_TANY by country, size and year. `technologies`: every
    indicator for the EU as a whole, to find when each technology was added."""
    shares, flags = {}, {}
    for cell, value, flag in cells(headline):
        if cell["unit"] != "PC_ENT" or cell["indic_is"] != HEADLINE or cell["size_emp"] not in SIZES:
            continue
        if value is None:
            continue
        shares.setdefault(cell["geo"], {}).setdefault(cell["size_emp"], {})[cell["time"]] = round(float(value), 2)
        if flag and cell["size_emp"] == "GE10":
            flags.setdefault(cell["geo"], {})[cell["time"]] = flag

    first_years = {}
    tech_labels = labels(technologies, "indic_is")
    for cell, value, _ in cells(technologies):
        code = cell["indic_is"]
        if value is None or not code.startswith("E_AI_T") or code in NOT_TECHNOLOGIES:
            continue
        first_years[code] = min(first_years.get(code, cell["time"]), cell["time"])
    earliest = min(first_years.values()) if first_years else None
    added = sorted(
        ({"year": y, "code": c, "technology": tech_labels[c].replace("Enterprises using AI technologies ", "")}
         for c, y in first_years.items() if y != earliest),
        key=lambda a: (a["year"], a["code"]),
    )

    geo_labels = labels(headline, "geo")
    return {
        "as_of": today.isoformat(),
        "updated": headline.get("updated"),
        "shares": shares,
        "flags": flags,
        "countries": {g: geo_labels[g] for g in shares},
        "flag_labels": (headline.get("extension") or {}).get("status", {}).get("label", {}),
        "technologies_added": added,
        "source": DATASET_URL,
    }


def years(metadata: dict) -> list:
    return sorted({y for sizes in metadata["shares"].values() for s in sizes.values() for y in s})


def count_values(metadata: dict) -> int:
    return sum(len(s) for sizes in metadata["shares"].values() for s in sizes.values())


def find_problems(metadata: dict, stored: Optional[dict], today: date) -> list:
    """Every reason not to store this data. Empty means it is safe."""
    problems = []
    countries = [g for g, sizes in metadata["shares"].items() if "GE10" in sizes]
    if len(countries) < MIN_COUNTRIES:
        problems.append(f"only {len(countries)} countries")
    if EU not in metadata["shares"]:
        problems.append("no EU total")
    all_years = years(metadata)
    if len(all_years) < MIN_YEARS:
        problems.append(f"only {len(all_years)} years")
    for g, sizes in metadata["shares"].items():
        for size, by_year in sizes.items():
            for y, v in by_year.items():
                if not 0 <= v <= 100:
                    problems.append(f"{g} {size} {y}: {v}% is not a percentage")
    if all_years and (today - date(int(all_years[-1]), 1, 1)).days > MAX_DAYS_SINCE_LATEST_YEAR:
        problems.append(f"latest year is {all_years[-1]}")
    if stored and count_values(metadata) < count_values(stored) * (1 - MAX_SHRINKAGE):
        problems.append(f"dropped from {count_values(stored)} to {count_values(metadata)} values")
    return problems


def eu_latest(metadata: dict) -> tuple:
    eu = metadata["shares"].get(EU, {}).get("GE10", {})
    year = max(eu) if eu else None
    return year, eu.get(year)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--preview", metavar="FILE", help="write the row to FILE instead of the database")
    args = parser.parse_args()

    today = date.today()
    headline = fetch({"indic_is": HEADLINE, "unit": "PC_ENT", "size_emp": list(SIZES)})
    technologies = fetch({"geo": EU, "size_emp": "GE10", "unit": "PC_ENT"})
    metadata = build_metadata(headline, technologies, today)
    year, share = eu_latest(metadata)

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
            raise SystemExit("Eurostat AI data failed checks, nothing stored:\n  " + "\n  ".join(problems))

        if conn:
            with conn.cursor() as cur:
                cur.execute(UPSERT_SQL, (SIGNAL_NAME, today, share, Json(metadata)))
            conn.commit()
        else:
            row = {"signal_name": SIGNAL_NAME, "date": today.isoformat(), "value": share, "metadata": metadata}
            Path(args.preview).write_text(json.dumps([row]))
    finally:
        if conn:
            conn.close()

    print(f"Eurostat AI: {len(metadata['shares'])} countries, years {', '.join(years(metadata))}")
    print(f"  EU, 10+ employees: {share}% in {year}; technologies added: {metadata['technologies_added']}")
    if stored and eu_latest(stored)[0] != year:
        # Shows as a warning on the GitHub Actions run page.
        print(f"::warning title=Review the AI adoption commentary::Eurostat has published {year}")


if __name__ == "__main__":
    main()
