"""Physical AI adoption: robots installed and in use, from the organisations that count them.

Reads app/config/physical_ai_figures.yaml, a hand-entered list of headline figures, each with
the page it came from (IFR's World Robotics releases, company announcements), checks it and
stores it as one signal for the website. No network calls and no estimates: a year the source
doesn't give stays missing, and forecasts are kept apart from reported figures.

    python -m app.ingestion.physical_ai_adoption                     # update the signal
    python -m app.ingestion.physical_ai_adoption --preview out.json  # no database
"""
import re
from datetime import date
from pathlib import Path
from typing import Optional

import yaml

from app.ingestion.agentic import run

SIGNAL_NAME = "physical_ai_adoption"
CONFIG = Path(__file__).resolve().parents[1] / "config" / "physical_ai_figures.yaml"
SERIES = {
    "robot_installations": "Industrial robots installed in the year (IFR)",
    "robot_stock": "Industrial robots in operation at year end (IFR)",
    "company_robot_fleet": "Robots a company says it operates",
    "robotaxi_weekly_rides": "Robotaxi rides in a week, as the operator reports them",
    "robotaxi_fleet": "Robotaxis in an operator's fleet",
    "robotaxi_cities": "Cities an operator serves",
    "driverless_rides_quarter": "Fully driverless rides in the quarter ending that month",
    "humanoid_shipments_ytd": "Humanoid robots shipped worldwide in the year to that month (Counterpoint)",
    "humanoid_shipments": "Humanoid robots shipped worldwide in the year",
    "company_robot_sales_ytd": "Robots a company says it sold in the year to that month",
}
REQUIRED = ("series", "region", "period", "value", "kind", "class", "source", "url", "published")
KINDS = ("reported", "forecast")
CLASSES = ("A", "B", "C", "F")


def problems_in(figures: list) -> list:
    out, seen = [], set()
    for i, f in enumerate(figures):
        label = f"figure {i + 1} ({f.get('series')} {f.get('region')} {f.get('period')})"
        missing = [k for k in REQUIRED if f.get(k) in (None, "")]
        if missing:
            out.append(f"{label}: missing {', '.join(missing)}")
            continue
        if f["series"] not in SERIES:
            out.append(f"{label}: unknown series")
        if f["kind"] not in KINDS or f["class"] not in CLASSES:
            out.append(f"{label}: kind or class not recognised")
        if f["kind"] == "forecast" and f["class"] != "F":
            out.append(f"{label}: a forecast must be class F")
        if not re.fullmatch(r"\d{4}(-\d{2})?", str(f["period"])):
            out.append(f"{label}: period must be YYYY or YYYY-MM")
        if not str(f["url"]).startswith("https://"):
            out.append(f"{label}: source needs an https address")
        key = (f["series"], f["region"], str(f["period"]), f["kind"])
        if key in seen:
            out.append(f"{label}: entered twice")
        seen.add(key)
    return out


def build(today: date, stored: Optional[dict], conn, config: Path = CONFIG) -> tuple:
    figures = (yaml.safe_load(config.read_text()) or {}).get("figures") or []
    series: dict = {}
    for f in figures:
        row = {k: f[k] for k in ("value", "kind", "class", "source", "url", "published") if k in f}
        row.update({k: f[k] for k in ("approximate", "stated") if k in f})
        series.setdefault(f["series"], {}).setdefault(f["region"], {})[str(f["period"])] = row
    world = series.get("robot_stock", {}).get("World", {})
    latest = max((p for p, r in world.items() if r["kind"] == "reported"), default=None)
    metadata = {
        "as_of": today.isoformat(),
        "series_names": SERIES,
        "series": series,
        "problems": problems_in(figures),
        "count": len(figures),
        "notes": "Headline figures as published, each with its source page. Forecasts are class F and kept apart.",
    }
    return float(world[latest]["value"]) if latest else 0.0, metadata


def find_problems(metadata: dict, stored: Optional[dict]) -> list:
    problems = list(metadata["problems"])
    if not metadata["count"]:
        problems.append("no figures in physical_ai_figures.yaml")
    return problems


def describe(m: dict) -> str:
    return f"{SIGNAL_NAME}: {m['count']} sourced figures across {len(m['series'])} series"


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
