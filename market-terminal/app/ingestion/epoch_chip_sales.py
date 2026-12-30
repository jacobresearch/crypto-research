"""Epoch AI's AI chip sales, stored as one signal for the accelerator shipments chart.

Each calendar quarter's new computing capacity in H100-equivalents (H100e): the
chips' peak 8-bit operations a second divided by an Nvidia H100's. Also the
chips' combined rated power (TDP) in MW, for the energy chart. Epoch's
estimates come from company filings and analyst reports, so recent quarters
fill in late, and quarters built on fiscal periods can be part-counted.

    python -m app.ingestion.epoch_chip_sales                      # upsert into signals
    python -m app.ingestion.epoch_chip_sales --preview out.json   # write a file, no database
"""
from datetime import date

from app.ingestion import epoch

CSV_URL = "https://epoch.ai/data/ai_chip_sales_timelines_by_chip.csv"
SIGNAL_NAME = "ai_chip_shipments"

# Limits outside which the download must be wrong. H100e and MW a quarter.
MIN_QUARTERS = 12
ROW_RANGE = (0, 50_000_000)
POWER_RANGE = (0, 50_000)
MIN_LATEST_FULL = 100_000
MAX_DAYS_SINCE_LAST_FULL = 365
QUARTER_STARTS = ("01-01", "04-01", "07-01", "10-01")

# Spelt as on the chip performance chart.
MAKERS = {"Nvidia": "NVIDIA"}


def quarter_name(start: str) -> str:
    """"2026-04-01" as "Q2 2026"."""
    return f"Q{int(start[5:7]) // 3 + 1} {start[:4]}"


def build_metadata(text: str, today: date) -> dict:
    quarters = {}
    for row in epoch.read_rows(text):
        h100e = epoch.number(row["Compute estimate in H100e (median)"])
        if h100e is None:
            continue
        start = row["Start date"]
        maker = MAKERS.get(row["Chip manufacturer"], row["Chip manufacturer"])
        quarter = quarters.setdefault(
            start, {"start": start, "makers": {}, "power": {}, "incomplete": False}
        )
        quarter["makers"][maker] = quarter["makers"].get(maker, 0) + h100e
        watts = epoch.number(row["Total TDP (W)"])
        if watts is not None:
            quarter["power"][maker] = quarter["power"].get(maker, 0) + watts / 1e6
        quarter["incomplete"] |= row["Incomplete"] == "True"

    ordered = [quarters[s] for s in sorted(quarters)]
    previous_makers = set()
    for q in ordered:
        # Partial: Epoch says so, or a maker in last quarter's figures has none yet.
        q["partial"] = q.pop("incomplete") or not previous_makers <= q["makers"].keys()
        previous_makers = set(q["makers"])
        q["makers"] = {m: float(f"{v:.3g}") for m, v in q["makers"].items()}
        q["total"] = float(f"{sum(q['makers'].values()):.3g}")
        q["power"] = {m: float(f"{v:.3g}") for m, v in q["power"].items()}
        q["name"] = quarter_name(q["start"])
    return {"as_of": today.isoformat(), "quarters": [epoch.drop_blanks(q) for q in ordered]}


def find_problems(metadata: dict, today: date) -> list:
    """Every reason not to store this data. Empty means it is safe."""
    quarters = metadata["quarters"]
    if len(quarters) < MIN_QUARTERS:
        return [f"only {len(quarters)} quarters"]
    problems = []
    for q in quarters:
        if q["start"][5:] not in QUARTER_STARTS:
            problems.append(f"{q['start']} is not the start of a quarter")
        for maker, h100e in q["makers"].items():
            if not ROW_RANGE[0] < h100e < ROW_RANGE[1]:
                problems.append(f"{q['name']} {maker}: {h100e} H100e is out of range")
        for maker, mw in q.get("power", {}).items():
            if not POWER_RANGE[0] < mw < POWER_RANGE[1]:
                problems.append(f"{q['name']} {maker}: {mw} MW is out of range")
    full = [q for q in quarters if not q.get("partial")]
    if not full:
        return problems + ["no complete quarters"]
    latest = full[-1]
    if latest["total"] < MIN_LATEST_FULL:
        problems.append(f"{latest['name']} has only {latest['total']:.0f} H100e")
    if (today - date.fromisoformat(latest["start"])).days > MAX_DAYS_SINCE_LAST_FULL:
        problems.append(f"newest complete quarter is {latest['name']}")
    return problems


if __name__ == "__main__":
    epoch.run(CSV_URL, SIGNAL_NAME, "quarters", "total", build_metadata, find_problems)
