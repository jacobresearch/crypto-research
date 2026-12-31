"""Trade in goods and services as a share of GDP, the world and its largest economies.

Exports plus imports, divided by GDP, each year from 1970. A falling world
share is the simplest sign of deglobalisation, though it can also fall when
commodity prices drop or when services, which trade less, grow as a share of
output.

The World Bank builds each world figure from the countries that have reported,
so a new year can be wrong until most have: in December 2026 its world figure
for 2025 was 69.7%, though world exports and imports added up to 58.2%. A year
whose trade share is more than MAX_PARTS_GAP points from exports plus imports
is left out and listed in the metadata.

Data: World Bank, World Development Indicators, NE.TRD.GNFS.ZS, with exports
(NE.EXP.GNFS.ZS) and imports (NE.IMP.GNFS.ZS) as a check. Free, no key.

    python -m app.ingestion.world_trade                      # upsert into signals
    python -m app.ingestion.world_trade --preview out.json   # write a file, no database
"""
from datetime import date
from typing import Optional

from app.ingestion.agentic import get_json, run

INDICATOR = "NE.TRD.GNFS.ZS"
PARTS = ("NE.EXP.GNFS.ZS", "NE.IMP.GNFS.ZS")
URL = "https://api.worldbank.org/v2/country/{countries}/indicator/{indicators}"
SOURCE_URL = f"https://data.worldbank.org/indicator/{INDICATOR}"
SIGNAL_NAME = "world_trade_gdp"

COUNTRIES = {
    "WLD": "World",
    "USA": "United States",
    "CHN": "China",
    "JPN": "Japan",
    "IND": "India",
}

# Limits outside which the download must be wrong.
MIN_WORLD_YEARS = 50
MAX_AGE_YEARS = 3
MAX_VALUE = 200
# Points in a year. Single economies move more: China's share fell 12 points in 2009.
MAX_WORLD_CHANGE = 10
MAX_COUNTRY_CHANGE = 15
# Points between the trade share and exports plus imports beyond which a year is wrong.
# Normal differences, from changes in which countries report, are up to about 3.5.
MAX_PARTS_GAP = 5
# More dropped years than this means something bigger is wrong.
MAX_DROPPED = 2


def parse(payload) -> tuple:
    """Return ({iso3: {year: value}}, {iso3: [dropped years]}, source_updated)."""
    if not isinstance(payload, list) or len(payload) != 2 or not payload[1]:
        raise ValueError(f"Unexpected World Bank response: {str(payload)[:300]}")
    header, rows = payload
    if header["pages"] != 1:
        raise ValueError(f"Expected one page of results, got {header['pages']}")
    found = {}
    for row in rows:
        if row["value"] is not None:
            years = found.setdefault(row["countryiso3code"], {})
            years.setdefault(str(row["date"]), {})[row["indicator"]["id"]] = float(row["value"])
    series, dropped = {}, {}
    for country, years in found.items():
        for year, values in years.items():
            if INDICATOR not in values:
                continue
            parts = [values.get(p) for p in PARTS]
            if None not in parts and abs(values[INDICATOR] - sum(parts)) > MAX_PARTS_GAP:
                dropped.setdefault(country, []).append(year)
                continue
            series.setdefault(country, {})[year] = round(values[INDICATOR], 2)
    return series, {c: sorted(y) for c, y in dropped.items()}, header.get("lastupdated")


def build_metadata(series: dict, dropped: dict, source_updated: Optional[str], today: date) -> dict:
    return {
        "as_of": today.isoformat(),
        "series": {c: dict(sorted(series.get(c, {}).items())) for c in COUNTRIES},
        "dropped": {c: dropped[c] for c in COUNTRIES if c in dropped},
        "countries": COUNTRIES,
        "source_updated": source_updated,
        "indicator": INDICATOR,
        "source": SOURCE_URL,
    }


def find_problems(metadata: dict, stored: Optional[dict], today: Optional[date] = None) -> list:
    today = today or date.today()
    problems = []
    for code, years in metadata.get("dropped", {}).items():
        if len(years) > MAX_DROPPED:
            problems.append(f"{code}: trade disagrees with exports plus imports in {', '.join(years)}")
    for code, values in metadata["series"].items():
        years = sorted(int(y) for y in values)
        if not years:
            problems.append(f"{code}: no data")
            continue
        if code == "WLD" and len(years) < MIN_WORLD_YEARS:
            problems.append(f"World: only {len(years)} years of data")
        if years[-1] < today.year - MAX_AGE_YEARS:
            problems.append(f"{code}: latest year is {years[-1]}")
        for year in years:
            if not 0 < values[str(year)] < MAX_VALUE:
                problems.append(f"{code} {year}: value {values[str(year)]} is out of range")
        for previous, year in zip(years, years[1:]):
            limit = MAX_WORLD_CHANGE if code == "WLD" else MAX_COUNTRY_CHANGE
            if year == previous + 1 and abs(values[str(year)] - values[str(previous)]) > limit:
                problems.append(f"{code} {year}: jumped from {values[str(previous)]} to {values[str(year)]}")
    if stored:
        old_last = max(stored["series"]["WLD"], default="")
        new_last = max(metadata["series"]["WLD"], default="")
        if new_last < old_last:
            problems.append(f"World now ends in {new_last}, but {old_last} is already stored")
    return problems


def latest_world(metadata: dict) -> tuple:
    world = metadata["series"]["WLD"]
    year = max(world)
    return year, world[year]


def build(today: date, stored: Optional[dict], conn) -> tuple:
    url = URL.format(countries=";".join(COUNTRIES), indicators=";".join((INDICATOR,) + PARTS))
    # Several indicators at once need the source named: 2 is World Development Indicators.
    payload = get_json(url, {"format": "json", "per_page": 20000, "source": 2})
    metadata = build_metadata(*parse(payload), today)
    return latest_world(metadata)[1] if metadata["series"]["WLD"] else None, metadata


def describe(m: dict) -> str:
    year, value = latest_world(m)
    dropped = "".join(f"; left out {c} {', '.join(y)}" for c, y in m.get("dropped", {}).items())
    return f"world trade {value:.1f}% of GDP in {year}, {len(m['series']['WLD'])} years{dropped}"


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
