"""How people work with Claude, by month, from the Anthropic Economic Index.

Anthropic classifies a sample of conversations each month and publishes the
shares by product: Claude chat and Cowork (claude_ai), Claude Code, and its
first-party API. This import keeps the global figures for each month:

- automation (Claude does the task: directive or feedback-loop use) against
  augmentation (the person works with Claude: task iteration, learning or
  validation), and the five patterns behind them;
- the mean AI autonomy score (1 to 5) and the share of use that is for work.

Only those rows are read, through Hugging Face's dataset server, instead of
downloading the files (the chat file alone is about 2 GB). Each release holds
the full history, so the newest versioned config is the only one needed.

Values are shares of sampled use within each product and month. They do not
measure how much Claude is used, and Anthropic notes changes in sampling that
shift them between months (see KNOWN_BREAKS).

Data: Anthropic Economic Index, CC BY (https://huggingface.co/datasets/Anthropic/EconomicIndex).

    python -m app.ingestion.anthropic_economic_index                      # upsert into signals
    python -m app.ingestion.anthropic_economic_index --preview out.json   # write a file, no database
"""
import re
from datetime import date
from typing import Optional

from app.ingestion.agentic import get_json, run

DATASET = "Anthropic/EconomicIndex"
SPLITS_URL = "https://datasets-server.huggingface.co/splits"
FILTER_URL = "https://datasets-server.huggingface.co/filter"
FILE_URL = f"https://huggingface.co/datasets/{DATASET}/resolve/main"
SOURCE_URL = "https://www.anthropic.com/economic-index"
SIGNAL_NAME = "anthropic_economic_index"
SOURCES = ("claude_ai", "claude_code", "1p_api")
PAGE_SIZE = 100

METRICS = {
    "collaboration_bucket_automation_pct": "automation",
    "collaboration_bucket_augmentation_pct": "augmentation",
    "collaboration_directive_pct": "directive",
    "collaboration_feedback_loop_pct": "feedback_loop",
    "collaboration_task_iteration_pct": "task_iteration",
    "collaboration_learning_pct": "learning",
    "collaboration_validation_pct": "validation",
    "collaboration_none_pct": "none",
    "ai_autonomy_mean": "ai_autonomy",
    "use_case_work_pct": "work",
}

# Anthropic's known issues: months from which a source's values shift for reasons other than use.
KNOWN_BREAKS = {
    "claude_ai": {
        "2026-04": "New sampling method and transcript format",
        "2026-09": "Long sessions that cross midnight UTC are added",
        "2026-10": "Chat and Cowork are sampled together",
    },
    "1p_api": {"2026-08": "Some automated background calls by Anthropic's systems are excluded"},
    "claude_code": {"2026-09": "Long sessions that cross midnight UTC are added"},
}

# Limits outside which the data must be wrong.
MIN_MONTHS = 3
# Automation and augmentation exclude "none", so they should add up to 100.
MAX_BUCKET_GAP = 2.0


def latest_config() -> str:
    """The newest versioned config, such as v1.0."""
    configs = {s["config"] for s in get_json(SPLITS_URL, {"dataset": DATASET})["splits"]}
    versions = [c for c in configs if re.fullmatch(r"v\d+(\.\d+)*", c)]
    if not versions:
        raise SystemExit(f"No versioned config in {DATASET}: {sorted(configs)}")
    return max(versions, key=lambda v: [int(p) for p in v[1:].split(".")])


def fetch_rows(config: str, split: str) -> list:
    # The filter accepts no IN list, so every overall metric is read and by_month keeps METRICS.
    where = "\"geo_id\"='GLOBAL' AND \"category_name\"='overall'"
    rows, offset = [], 0
    while True:
        # The server answers with an error while it builds its index, which can take minutes.
        page = get_json(FILTER_URL, {"dataset": DATASET, "config": config, "split": split, "where": where,
                                     "offset": offset, "length": PAGE_SIZE}, attempts=6, wait=20)
        rows += [r["row"] for r in page.get("rows", [])]
        offset += PAGE_SIZE
        if offset >= page.get("num_rows_total", 0):
            return rows


def by_month(rows: list) -> dict:
    """Month (YYYY-MM) to {short metric name: value}."""
    months = {}
    for r in rows:
        name = METRICS.get(r["metric_id"])
        if name and r.get("value") is not None:
            months.setdefault(r["date_start"][:7], {})[name] = r["value"]
    return dict(sorted(months.items()))


def build_metadata(manifest: dict, config: str, sources: dict, carried: list, today: date) -> dict:
    return {
        "as_of": today.isoformat(),
        "release": manifest.get("release"),
        "version": manifest.get("version", config.lstrip("v")),
        "data_through": manifest.get("data_through"),
        "sources": sources,
        "known_breaks": KNOWN_BREAKS,
        # Sources the dataset server could not serve today, kept from the last import.
        "carried_forward": carried,
        "source": SOURCE_URL,
    }


def find_problems(metadata: dict, stored: Optional[dict]) -> list:
    problems = []
    for source in SOURCES:
        months = metadata["sources"].get(source) or {}
        if len(months) < MIN_MONTHS:
            problems.append(f"{source}: only {len(months)} months")
        for month, m in months.items():
            for name, value in m.items():
                if name != "ai_autonomy" and not 0 <= value <= 100:
                    problems.append(f"{source} {month} {name}: {value}% is not a percentage")
            if "automation" in m and "augmentation" in m and abs(m["automation"] + m["augmentation"] - 100) > MAX_BUCKET_GAP:
                problems.append(f"{source} {month}: automation and augmentation add up to {m['automation'] + m['augmentation']}")
    if stored and stored.get("data_through") and (metadata.get("data_through") or "") < stored["data_through"]:
        problems.append(f"data ends {metadata.get('data_through')}, before the {stored['data_through']} stored")
    return problems


def build(today: date, stored: Optional[dict], conn) -> tuple:
    config = latest_config()
    manifest = get_json(f"{FILE_URL}/{config}/manifest.json")
    sources, carried = {}, []
    for source in SOURCES:
        try:
            sources[source] = by_month(fetch_rows(config, source))
        except Exception as error:  # noqa: BLE001 - any failure falls back to the stored copy
            kept = ((stored or {}).get("sources") or {}).get(source)
            if not kept:
                raise
            print(f"::warning title=Economic Index {source} kept from last import::{error}")
            sources[source], carried = kept, carried + [source]
    metadata = build_metadata(manifest, config, sources, carried, today)
    code = metadata["sources"]["claude_code"]
    return code[max(code)].get("automation") if code else None, metadata


def describe(m: dict) -> str:
    latest = {s: (max(ms), ms[max(ms)].get("automation")) for s, ms in m["sources"].items() if ms}
    return f"release {m['release']} v{m['version']} through {m['data_through']}; automation share {latest}"


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
