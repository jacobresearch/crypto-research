"""Epoch AI's frontier AI data centres, stored as one signal for the capacity chart.

Capacity is IT power: what the chips and servers draw, not counting cooling and
other overheads. The whole facility's power is stored too, for today only. Epoch dates each change from satellite images, permits and
company statements, and its timelines run past today with projected openings.

    python -m app.ingestion.epoch_data_centers                      # upsert into signals
    python -m app.ingestion.epoch_data_centers --preview out.json   # write a file, no database
"""
from datetime import date

from app.ingestion import epoch

TIMELINES_URL = "https://epoch.ai/data/data_centers/data_center_timelines.csv"
CENTRES_URL = "https://epoch.ai/data/data_centers/data_centers.csv"
SIGNAL_NAME = "ai_data_center_capacity"

# Limits outside which the download must be wrong. IT power in MW.
MIN_CENTRES = 60
POWER_RANGE = (0, 20_000)
MIN_TOTAL_TODAY = 1_000
MAX_DAYS_SINCE_LAST_UPDATE = 180

# Owners with their own colour. Epoch lists xAI's sites under SpaceXSI.
OWNERS = {
    "Google": "Google",
    "Meta": "Meta",
    "Microsoft": "Microsoft",
    "Amazon": "Amazon",
    "Oracle": "Oracle",
    "SpaceXSI": "xAI",
    "CoreWeave": "CoreWeave",
}
ORG_NAMES = {"SpaceXSI": "xAI (SpaceX)"}
MAX_USERS = 4


def names(cell: str) -> list:
    """"Oracle #confident, OpenAI #likely" as ["Oracle", "OpenAI"]."""
    return [part.split("#")[0].strip() for part in cell.split(",") if part.split("#")[0].strip()]


def build_points(rows: list, column: str = "IT power (MW)") -> list:
    """[date, MW] at each change in `column`, from the first time it is above zero."""
    points = []
    for row in sorted(rows, key=lambda r: r["Date"]):
        mw = epoch.number(row.get(column) or "")
        if mw is None or (not points and mw == 0):
            continue
        if points and points[-1][0] == row["Date"]:
            points[-1][1] = mw
        elif not points or points[-1][1] != mw:
            points.append([row["Date"], mw])
    return points


def power_on(points: list, day: str) -> float:
    """IT power at the end of `day`: the last change on or before it."""
    past = [mw for d, mw in points if d <= day]
    return past[-1] if past else 0.0


def build_metadata(timelines_text: str, centres_text: str, today: date) -> dict:
    timelines = {}
    for row in epoch.read_rows(timelines_text):
        timelines.setdefault(row["Data center"], []).append(row)

    centres = []
    for row in epoch.read_rows(centres_text):
        rows = timelines.get(row["Name"], [])
        points = build_points(rows)
        if not points:
            continue
        owner = (names(row["Owner"]) or ["Unknown"])[0]
        centre = epoch.drop_blanks(
            {
                "name": row["Name"],
                "org": ORG_NAMES.get(owner, owner),
                "group": OWNERS.get(owner, "Other"),
                "users": [ORG_NAMES.get(u, u) for u in names(row["Users"])][:MAX_USERS] or None,
                "country": row["Country"],
                "points": points,
            }
        )
        # Set apart from drop_blanks, which would drop a centre not yet running (0 MW).
        centre["power"] = power_on(points, today.isoformat())
        centre["facility"] = power_on(build_points(rows, "Power (MW)"), today.isoformat())
        centres.append(centre)
    centres.sort(key=lambda c: -c["power"])
    return {"as_of": today.isoformat(), "centres": centres}


def find_problems(metadata: dict, today: date) -> list:
    """Every reason not to store this data. Empty means it is safe."""
    centres = metadata["centres"]
    if len(centres) < MIN_CENTRES:
        return [f"only {len(centres)} data centres"]
    problems = []
    for c in centres:
        for d, mw in c["points"]:
            if not POWER_RANGE[0] <= mw <= POWER_RANGE[1]:
                problems.append(f"{c['name']}: {mw} MW on {d} is out of range")
            try:
                date.fromisoformat(d)
            except ValueError:
                problems.append(f"{c['name']}: bad date {d!r}")
    total = sum(c["power"] for c in centres)
    if total < MIN_TOTAL_TODAY:
        problems.append(f"only {total:.0f} MW operational today")
    past = [d for c in centres for d, _ in c["points"] if d <= today.isoformat()]
    if not past or (today - date.fromisoformat(max(past))).days > MAX_DAYS_SINCE_LAST_UPDATE:
        problems.append(f"newest change is from {max(past, default='never')}")
    return problems


if __name__ == "__main__":
    epoch.run(
        [TIMELINES_URL, CENTRES_URL], SIGNAL_NAME, "centres", "power", build_metadata, find_problems
    )
