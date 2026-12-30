"""World Bank old-age dependency ratio, stored as one signal per country.

Signal value: people aged 65+ per 100 people aged 15-64 (the World Bank ratio).
The working-age population for the same year travels in the signal metadata.

    python -m app.ingestion.world_bank                      # upsert into signals
    python -m app.ingestion.world_bank --preview out.json   # write a file, no database
"""
import argparse
import json
import os
import time
from datetime import date
from pathlib import Path

import requests

API_URL = "https://api.worldbank.org/v2/country/{countries}/indicator/{indicator}"
DEPENDENCY_INDICATOR = "SP.POP.DPND.OL"
WORKING_AGE_INDICATOR = "SP.POP.1564.TO"
COUNTRIES = ["WLD", "USA", "EUU", "JPN", "CHN", "KOR", "IND"]

ATTEMPTS = 3
TIMEOUT_SECONDS = 60

# Demographic ratios move slowly, so anything outside these limits is bad data.
MIN_YEARS = 60
MAX_YEARLY_CHANGE = 3.0
MAX_AGE_YEARS = 3
# A revision to the latest value bigger than this should prompt a text review.
REVIEW_THRESHOLD = 0.5

ENV_PATH = Path(__file__).resolve().parents[2] / ".env"

UPSERT_SQL = """
    INSERT INTO signals (signal_name, date, value, metadata)
    VALUES %s
    ON CONFLICT (signal_name, date)
    DO UPDATE SET
        value = EXCLUDED.value,
        metadata = EXCLUDED.metadata,
        calculated_at = NOW();
"""


def signal_name(country: str) -> str:
    return f"old_age_dependency_{country.lower()}"


def parse_response(payload) -> tuple:
    """Return ({country: {year: value}}, source_updated)."""
    if not isinstance(payload, list) or len(payload) != 2 or not payload[1]:
        raise ValueError(f"Unexpected World Bank response: {str(payload)[:300]}")
    header, rows = payload
    if header["pages"] != 1:
        raise ValueError(f"Expected one page of results, got {header['pages']}")
    series = {}
    for row in rows:
        if row["value"] is not None:
            series.setdefault(row["countryiso3code"], {})[int(row["date"])] = float(row["value"])
    return series, header["lastupdated"]


def fetch_indicator(indicator: str) -> tuple:
    url = API_URL.format(countries=";".join(COUNTRIES), indicator=indicator)
    for attempt in range(1, ATTEMPTS + 1):
        try:
            response = requests.get(
                url, params={"format": "json", "per_page": 5000}, timeout=TIMEOUT_SECONDS
            )
            response.raise_for_status()
            return parse_response(response.json())
        except (requests.RequestException, ValueError):
            if attempt == ATTEMPTS:
                raise
            time.sleep(5 * attempt)


def find_problems(dependency: dict, working_age: dict, today: date) -> list:
    """Every reason not to store this data. Empty means it is safe."""
    problems = []
    for country in COUNTRIES:
        ratios = dependency.get(country, {})
        years = sorted(ratios)
        if len(years) < MIN_YEARS:
            problems.append(f"{country}: only {len(years)} years of data")
            continue
        if years != list(range(years[0], years[-1] + 1)):
            problems.append(f"{country}: missing years in the series")
        if years[-1] < today.year - MAX_AGE_YEARS:
            problems.append(f"{country}: latest year is {years[-1]}")
        for year in years:
            if not 0 < ratios[year] < 100:
                problems.append(f"{country} {year}: ratio {ratios[year]} is out of range")
            if working_age.get(country, {}).get(year, 0) <= 0:
                problems.append(f"{country} {year}: no working-age population")
        for previous, year in zip(years, years[1:]):
            if abs(ratios[year] - ratios[previous]) > MAX_YEARLY_CHANGE:
                problems.append(f"{country} {year}: jumped from {ratios[previous]} to {ratios[year]}")
    latest_years = {max(dependency[c]) for c in COUNTRIES if dependency.get(c)}
    if len(latest_years) > 1:
        problems.append(f"countries end in different years: {sorted(latest_years)}")
    return problems


def build_rows(dependency: dict, working_age: dict, source_updated: str) -> list:
    """Rows of (signal_name, date, value, metadata). Dated mid-year, like the estimates."""
    return [
        (
            signal_name(country),
            f"{year}-07-01",
            value,
            {
                "working_age_population": working_age[country][year],
                "source_updated": source_updated,
                "indicator": DEPENDENCY_INDICATOR,
            },
        )
        for country in COUNTRIES
        for year, value in sorted(dependency[country].items())
    ]


def latest_by_signal(rows) -> dict:
    latest = {}
    for name, day, value, *_ in rows:
        if name not in latest or str(day) > latest[name][0]:
            latest[name] = (str(day), float(value))
    return latest


def review_reasons(stored: dict, new: dict) -> list:
    """What changed enough that the written commentary should be re-read."""
    reasons = []
    for name, (day, value) in new.items():
        if name not in stored:
            continue
        old_day, old_value = stored[name]
        if day < old_day:
            raise ValueError(f"{name}: source now ends at {day}, but {old_day} is already stored")
        if day > old_day:
            reasons.append(f"{name}: new data for {day[:4]}")
        elif abs(value - old_value) > REVIEW_THRESHOLD:
            reasons.append(f"{name}: {day[:4]} revised from {old_value:.1f} to {value:.1f}")
    return reasons


def store(rows: list) -> list:
    import psycopg2
    from dotenv import load_dotenv
    from psycopg2.extras import Json, execute_values

    load_dotenv(ENV_PATH)
    conn = psycopg2.connect(os.environ["DATABASE_URL"])
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT signal_name, date, value FROM signals WHERE signal_name = ANY(%s);",
                ([signal_name(c) for c in COUNTRIES],),
            )
            reasons = review_reasons(latest_by_signal(cur.fetchall()), latest_by_signal(rows))
            execute_values(cur, UPSERT_SQL, [(n, d, v, Json(m)) for n, d, v, m in rows])
        conn.commit()
    finally:
        conn.close()
    return reasons


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--preview", metavar="FILE", help="write rows to FILE instead of the database")
    args = parser.parse_args()

    dependency, source_updated = fetch_indicator(DEPENDENCY_INDICATOR)
    working_age, _ = fetch_indicator(WORKING_AGE_INDICATOR)

    problems = find_problems(dependency, working_age, date.today())
    if problems:
        raise SystemExit("World Bank data failed checks, nothing stored:\n  " + "\n  ".join(problems))

    rows = build_rows(dependency, working_age, source_updated)
    if args.preview:
        keys = ("signal_name", "date", "value", "metadata")
        Path(args.preview).write_text(json.dumps([dict(zip(keys, row)) for row in rows]))
        reasons = []
    else:
        reasons = store(rows)

    print(f"World Bank: {len(rows)} rows, source updated {source_updated}")
    for name, (day, value) in latest_by_signal(rows).items():
        print(f"  {name}: {value:.1f} ({day[:4]})")
    for reason in reasons:
        # Shows as a warning on the GitHub Actions run page.
        print(f"::warning title=Review the ageing population commentary::{reason}")


if __name__ == "__main__":
    main()
