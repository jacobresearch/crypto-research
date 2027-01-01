"""Build the Energy snapshot from reviewed investor slides, without network or DB writes."""
import argparse
import json
import re
from pathlib import Path

from app import decks

# Disclosure date, in the issuer's filename format, and the two PDF page numbers.
GEV = {
    "04252024": (19, 18), "07242024": (21, 19), "10232024": (21, 19), "01222025": (22, 20),
    "04232025": (20, 18), "07232025": (20, 18), "10222025": (32, 30), "01282026": (22, 20),
    "04222026": (21, 18), "07222026": (19, 16), "10282026": (34, 31),
}
TESLA = {
    "2024-Q1": "0000950170-24-046895_tsla-ex99_1.htm",
    "2024-Q4": "0001628280-25-002993_exhibit991.htm",
    "2025-Q1": "0001628280-25-018851_exhbit991.htm",
    "2025-Q2": "0001628280-25-035738_exhibit991.htm",
    "2025-Q3": "0001628280-25-045861_exhibit991.htm",
    "2025-Q4": "0001628280-26-003837_exhibit991.htm",
    "2026-Q1": "0001628280-26-026551_exhibit991.htm",
    "2026-Q2": "0001628280-26-049213_exhibit991.htm",
    "2026-Q3": "0001628280-26-066738_exhibit9914.htm",
}


def required(pattern, text):
    match = re.search(pattern, text)
    if not match:
        raise ValueError(f"Review slide format: {pattern}")
    return match


def gev_rows(units, grid):
    """Extract only the first two single-quarter columns, before FY and YTD."""
    units, grid = (s.replace("’", "'") for s in (units, grid))
    columns = required(r"Unit metrics: orders and sales Orders (\d)Q'(\d\d) \1Q'(\d\d)", units)
    q, previous, current = columns.groups()
    pair = f"{q}Q'{previous} {q}Q'{current}"
    if int(current) != int(previous) + 1 or q not in "1234":
        raise ValueError(pair)
    orders, sales = units.split(" Sales " + pair)
    if not grid.startswith("Electrification: key performance metrics Orders ($M) " + pair):
        raise ValueError("Electrification quarter mismatch")
    order_table, rpo_table = grid.split(" RPO ($M) " + pair)
    metrics = {}
    for label, table in [("orders", orders), ("sales", sales)]:
        for key, name in [("gas", "Gas Turbines"), ("wind", "Wind Turbines and Repower")]:
            # Q1 2024 included only wind turbines. The Q1 2025 deck recasts Q1 2024.
            if key == "wind" and pair == "1Q'23 1Q'24":
                continue
            values = required(name + r" \(GW\) *[-a-z),]+ ([\d.]+) ([\d.]+)\b", table)
            metrics[f"{key}_{label}_gw"] = [float(v) for v in values.groups()]
    for key, table in [("orders", order_table), ("backlog", rpo_table)]:
        values = required(r" Equipment ([\d,]+) ([\d,]+) ", table)
        metrics[f"grid_{key}_m"] = [int(v.replace(",", "")) for v in values.groups()]
    for i, year in enumerate((previous, current)):
        yield f"20{year}-Q{q}", {key: values[i] for key, values in metrics.items()}


def storage_rows(text, period):
    header = required(r"((?:Q[1-4]-20\d\d ){5})YoY Model 3/Y production", text)
    quarters = [s[3:] + "-" + s[:2] for s in header[1].split()]
    values = required(r"Storage deployed \(([GM]Wh)\) ((?:[\d.,]+ ){5})", text[header.end():])
    ordinal = [int(q[:4])*4 + int(q[-1]) for q in quarters]
    if quarters[-1] != period or ordinal != list(range(ordinal[0], ordinal[0]+5)):
        raise ValueError(f"Invalid quarterly columns for {period}")
    for q, raw in zip(quarters, values[2].split()):
        yield q, float(raw.replace(",", "")) / (1000 if values[1] == "MWh" else 1), values[1]


def capacity_sites(text):
    """Annual GWh of each Megapack factory in production. Sites still being built are left out."""
    capacity = required(r"Installed Annual Manufacturing Capacity .+?Energy Generation and Storage (.+?) Robotics ", text)[1]
    sites = re.findall(r"(\w+) Megapack (?:(\d+) GWh Production|- "
                       r"(?:In development|Design development|Construction|Commissioning|Pilot production))", capacity)
    producing = {name: int(gwh) for name, gwh in sites if gwh}
    if not producing or len(dict(sites)) != len(sites) or capacity.count("Megapack") != len(sites):
        raise ValueError("Verify Megapack capacity and production status")
    return producing


def build(folder):
    gev, tesla, sources = {}, {}, {}
    for date, (unit_page, grid_page) in GEV.items():
        name = f"gev_webcast_presentation_{date}.pdf"
        pages = decks.page_texts(folder / name)
        rows = list(gev_rows(pages[unit_page-1], pages[grid_page-1]))
        prefix = "2025-04/" if date in ("04252024", "07242024", "01222025", "04232025") else ""
        sources[date] = {"url": "https://www.gevernova.com/sites/default/files/" + prefix + name,
                         "turbines": unit_page, "grid": grid_page}
        for q, values in rows:
            row = gev.setdefault(q, {})
            for key, value in values.items():
                if value < 0 or row.get(key, value) != value:
                    raise ValueError(f"Review {date} {q} {key}: {row.get(key)} vs {value}")
                row[key] = value
            # Prefer the original reporting period. Retain the recast wind source.
            row.setdefault("deck", date)
            if "wind_orders_gw" in values:
                row.setdefault("wind_deck", date)

    for period, exhibit in TESLA.items():
        name = "8-K_" + exhibit
        path = folder / name
        if not path.exists():
            path = decks.FILINGS_DIR / "TSLA" / period / name
        text = " ".join(decks.page_texts(path))
        accession, file = exhibit.split("_", 1)
        url = f"https://www.sec.gov/Archives/edgar/data/1318605/{accession.replace('-', '')}/{file}"
        for q, value, unit in storage_rows(text, period):
            if q in tesla:
                tolerance = 0.05 if unit != tesla[q]["unit"] else 0
                if abs(tesla[q]["gwh"] - value) > tolerance + 1e-9:
                    raise ValueError(f"Review deployment revision in {period} for {q}")
            elif value >= 0:
                tesla[q] = {"gwh": value, "unit": unit, "url": url}
    if set(gev) != set(tesla):
        raise ValueError("Check coverage before publishing")
    return {"sources": sources,
            "megapack": {"period": period, "annual_gwh": capacity_sites(text)},
            "quarters": [
        dict(q=q, **gev[q], storage=tesla[q]) for q in sorted(gev)
    ]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    print(json.dumps(build(parser.parse_args().folder), indent=2))
