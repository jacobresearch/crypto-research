"""Epoch AI's own GPQA Diamond runs, stored as one signal for the algorithmic progress chart.

Each model's score with its release date and training compute, so the chart can
show the least compute that has reached a given score over time. Models with no
published compute figure are left out, which leaves out most closed models.

GPQA Diamond is 198 hard multiple-choice science questions with four answers
each, so guessing scores 25%.

    python -m app.ingestion.epoch_benchmarks                      # upsert into signals
    python -m app.ingestion.epoch_benchmarks --preview out.json   # write a file, no database
"""
from datetime import date

from app.ingestion import epoch

ZIP_URL = "https://epoch.ai/data/benchmark_data.zip"
SCORES_URL = f"{ZIP_URL}#gpqa_diamond.csv"
NAMES_URL = f"{ZIP_URL}#model_metadata.csv"
SIGNAL_NAME = "ai_benchmark_gpqa_compute"

# Some fine-tuned models list only their fine-tuning compute, not the base model's.
# No model below this has scored anywhere near the chart's thresholds.
MIN_PLAUSIBLE_COMPUTE = 1e22

# Limits outside which the download must be wrong.
MIN_MODELS = 50
COMPUTE_RANGE = (MIN_PLAUSIBLE_COMPUTE, 1e30)
MAX_DAYS_SINCE_LAST_MODEL = 365


def display_names(text: str) -> dict:
    """Model version to a readable name: Epoch's display name, else the model's family."""
    return {
        row["model_version"]: row["display_name"] or row["model_group"]
        for row in epoch.read_rows(text)
        if row["display_name"] or row["model_group"]
    }


def build_metadata(scores_text: str, names_text: str, today: date) -> dict:
    names = display_names(names_text)
    models = []
    for row in epoch.read_rows(scores_text):
        compute = epoch.number(row["Training compute (FLOP)"])
        score = epoch.number(row["mean_score"])
        if compute is None or score is None or not row["Release date"]:
            continue
        if compute < MIN_PLAUSIBLE_COMPUTE:
            continue
        models.append(
            {
                "name": names.get(row["Model version"], row["Model version"]),
                "org": row["Organization"].split(",")[0].strip() or "Unknown",
                "date": row["Release date"],
                "score": score,
                "compute": compute,
            }
        )
    models.sort(key=lambda m: (m["date"], m["compute"]))
    return {"as_of": today.isoformat(), "models": models}


def find_problems(metadata: dict, today: date) -> list:
    """Every reason not to store this data. Empty means it is safe."""
    models = metadata["models"]
    if len(models) < MIN_MODELS:
        return [f"only {len(models)} models with compute"]
    problems = []
    for m in models:
        if not 0 <= m["score"] <= 1:
            problems.append(f"{m['name']}: score {m['score']} is not a fraction")
        if not COMPUTE_RANGE[0] <= m["compute"] < COMPUTE_RANGE[1]:
            problems.append(f"{m['name']}: compute {m['compute']} is out of range")
        if m["date"] > today.isoformat():
            problems.append(f"{m['name']}: released in the future")
    newest = max(m["date"] for m in models)
    if (today - date.fromisoformat(newest)).days > MAX_DAYS_SINCE_LAST_MODEL:
        problems.append(f"newest model is from {newest}")
    return problems


if __name__ == "__main__":
    epoch.run([SCORES_URL, NAMES_URL], SIGNAL_NAME, "models", "score", build_metadata, find_problems)
