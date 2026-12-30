"""Yearly country indicators for the Macro narrative cards, one signal per country.

Sources: the World Bank and the OECD, both free and without a key. To add an
indicator, add an entry to INDICATORS.

    python -m app.ingestion.country_indicators                      # upsert into signals
    python -m app.ingestion.country_indicators --preview out.json   # write a file, no database
"""
import argparse
import csv
import io
import json
import os
import time
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Optional

import requests

WORLD_BANK_URL = "https://api.worldbank.org/v2/country/{countries}/indicator/{code}"
OECD_URL = "https://sdmx.oecd.org/public/rest/data/{code}"

WORLD_BANK_COUNTRIES = ("WLD", "USA", "EUU", "JPN", "CHN", "KOR", "IND")

ATTEMPTS = 3
TIMEOUT_SECONDS = 60


@dataclass(frozen=True)
class Indicator:
    """What to fetch, and the limits outside which the data must be wrong."""

    source: str  # "world_bank" or "oecd"
    code: str
    signal_prefix: str
    countries: tuple
    min_years: int
    max_value: float
    max_yearly_change: float
    max_age_years: int
    # A revision to the latest value bigger than this should prompt a text review.
    review_threshold: float
    # Some sources publish each country as it reports, so end years can differ.
    same_end_year: bool = True
    # A second series stored in the metadata: (metadata key, indicator code).
    companion: Optional[tuple] = None

    def signal_name(self, country: str) -> str:
        return f"{self.signal_prefix}_{country.lower()}"


INDICATORS = [
    # People aged 65+ per 100 people aged 15-64.
    Indicator(
        source="world_bank",
        code="SP.POP.DPND.OL",
        signal_prefix="old_age_dependency",
        countries=WORLD_BANK_COUNTRIES,
        min_years=60,
        max_value=100,
        max_yearly_change=3.0,
        max_age_years=3,
        review_threshold=0.5,
        companion=("working_age_population", "SP.POP.1564.TO"),
    ),
    # Domestic general government health expenditure, % of GDP. Runs about three
    # years behind, and jumped by up to two points in 2020.
    Indicator(
        source="world_bank",
        code="SH.XPD.GHED.GD.ZS",
        signal_prefix="government_health_spending",
        countries=WORLD_BANK_COUNTRIES,
        min_years=20,
        max_value=30,
        max_yearly_change=4.0,
        max_age_years=5,
        review_threshold=0.3,
        same_end_year=False,
    ),
    # Public cash benefits for old age and survivors, % of GDP: what the OECD
    # reports as public pension spending. {countries} is filled in when fetching.
    # Updated every year or two and runs up to five years behind.
    Indicator(
        source="oecd",
        code=(
            "OECD.ELS.SPD,DSD_SOCX_AGG@DF_SOCX_AGG,/"
            "{countries}.A.SOCX.PT_B1GQ.ES10.C.TP01._Z"
        ),
        signal_prefix="public_pension_spending",
        countries=("OECD", "USA", "JPN", "KOR", "DEU", "FRA", "ITA"),
        min_years=30,
        max_value=40,
        max_yearly_change=4.0,
        max_age_years=7,
        review_threshold=0.3,
        same_end_year=False,
    ),
]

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


def parse_world_bank(payload) -> tuple:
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


def parse_oecd(text: str) -> tuple:
    """Return ({country: {year: value}}, None). The OECD gives no update date."""
    rows = list(csv.DictReader(io.StringIO(text.lstrip("\ufeff"))))
    if not rows or "OBS_VALUE" not in rows[0]:
        raise ValueError(f"Unexpected OECD response: {text[:300]}")
    series = {}
    for row in rows:
        if row["OBS_VALUE"]:
            values, year = series.setdefault(row["REF_AREA"], {}), int(row["TIME_PERIOD"])
            if year in values:
                raise ValueError(f"OECD sent two values for {row['REF_AREA']} {year}")
            values[year] = float(row["OBS_VALUE"])
    return series, None


def fetch_series(source: str, code: str, countries: tuple) -> tuple:
    if source == "world_bank":
        url = WORLD_BANK_URL.format(countries=";".join(countries), code=code)
        params = {"format": "json", "per_page": 5000}
    else:
        url = OECD_URL.format(code=code.format(countries="+".join(countries)))
        params = {"format": "csvfile", "dimensionAtObservation": "AllDimensions"}

    for attempt in range(1, ATTEMPTS + 1):
        try:
            response = requests.get(url, params=params, timeout=TIMEOUT_SECONDS)
            response.raise_for_status()
            if source == "world_bank":
                return parse_world_bank(response.json())
            return parse_oecd(response.content.decode("utf-8"))
        except (requests.RequestException, ValueError):
            if attempt == ATTEMPTS:
                raise
            time.sleep(5 * attempt)


def find_problems(ind: Indicator, series: dict, companion: Optional[dict], today: date) -> list:
    """Every reason not to store this data. Empty means it is safe."""
    problems = []
    for country in ind.countries:
        values = series.get(country, {})
        years = sorted(values)
        if len(years) < ind.min_years:
            problems.append(f"{country}: only {len(years)} years of data")
            continue
        if years != list(range(years[0], years[-1] + 1)):
            problems.append(f"{country}: missing years in the series")
        if years[-1] < today.year - ind.max_age_years:
            problems.append(f"{country}: latest year is {years[-1]}")
        for year in years:
            if not 0 < values[year] < ind.max_value:
                problems.append(f"{country} {year}: value {values[year]} is out of range")
            if companion is not None and companion.get(country, {}).get(year, 0) <= 0:
                problems.append(f"{country} {year}: no {ind.companion[0]}")
        for previous, year in zip(years, years[1:]):
            if abs(values[year] - values[previous]) > ind.max_yearly_change:
                problems.append(f"{country} {year}: jumped from {values[previous]} to {values[year]}")
    latest_years = {max(series[c]) for c in ind.countries if series.get(c)}
    if ind.same_end_year and len(latest_years) > 1:
        problems.append(f"countries end in different years: {sorted(latest_years)}")
    return problems


def build_rows(ind: Indicator, series: dict, companion: Optional[dict], source_updated: Optional[str]) -> list:
    """Rows of (signal_name, date, value, metadata), dated mid-year."""
    rows = []
    for country in ind.countries:
        for year, value in sorted(series[country].items()):
            metadata = {"source": ind.source, "indicator": ind.code}
            if source_updated:
                metadata["source_updated"] = source_updated
            if companion is not None:
                metadata[ind.companion[0]] = companion[country][year]
            rows.append((ind.signal_name(country), f"{year}-07-01", value, metadata))
    return rows


def latest_by_signal(rows) -> dict:
    latest = {}
    for name, day, value, *_ in rows:
        if name not in latest or str(day) > latest[name][0]:
            latest[name] = (str(day), float(value))
    return latest


def review_reasons(stored: dict, new: dict, threshold: float) -> list:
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
        elif abs(value - old_value) > threshold:
            reasons.append(f"{name}: {day[:4]} revised from {old_value:.1f} to {value:.1f}")
    return reasons


def store(ind: Indicator, rows: list) -> list:
    import psycopg2
    from dotenv import load_dotenv
    from psycopg2.extras import Json, execute_values

    load_dotenv(ENV_PATH)
    conn = psycopg2.connect(os.environ["DATABASE_URL"])
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT signal_name, date, value FROM signals WHERE signal_name = ANY(%s);",
                ([ind.signal_name(c) for c in ind.countries],),
            )
            reasons = review_reasons(
                latest_by_signal(cur.fetchall()), latest_by_signal(rows), ind.review_threshold
            )
            execute_values(cur, UPSERT_SQL, [(n, d, v, Json(m)) for n, d, v, m in rows])
        conn.commit()
    finally:
        conn.close()
    return reasons


def load(ind: Indicator) -> list:
    """Fetch and check one indicator, returning rows ready to store."""
    series, source_updated = fetch_series(ind.source, ind.code, ind.countries)
    companion = fetch_series(ind.source, ind.companion[1], ind.countries)[0] if ind.companion else None
    problems = find_problems(ind, series, companion, date.today())
    if problems:
        raise ValueError("data failed checks, nothing stored:\n  " + "\n  ".join(problems))
    return build_rows(ind, series, companion, source_updated)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--preview", metavar="FILE", help="write rows to FILE instead of the database")
    args = parser.parse_args()

    preview, failed = [], []
    for ind in INDICATORS:
        # One bad indicator should not stop the others from updating.
        try:
            rows = load(ind)
            reasons = [] if args.preview else store(ind, rows)
        except Exception as exc:
            print(f"{ind.signal_prefix} FAILED: {exc}")
            failed.append(ind.signal_prefix)
            continue
        preview += rows
        print(f"{ind.signal_prefix}: {len(rows)} rows from {ind.source}")
        for name, (day, value) in latest_by_signal(rows).items():
            print(f"  {name}: {value:.1f} ({day[:4]})")
        for reason in reasons:
            # Shows as a warning on the GitHub Actions run page.
            print(f"::warning title=Review the Macro narrative commentary::{reason}")

    if args.preview:
        keys = ("signal_name", "date", "value", "metadata")
        Path(args.preview).write_text(json.dumps([dict(zip(keys, row)) for row in preview]))
    if failed:
        raise SystemExit(f"Failed: {', '.join(failed)}")


if __name__ == "__main__":
    main()
