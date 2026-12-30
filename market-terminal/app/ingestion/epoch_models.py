"""Epoch AI's notable models, stored as one signal for the AI training chart.

The signal value is the largest training compute (FLOP) of any model. The models
themselves travel in the metadata, because the chart needs all of them at once.

Data: Epoch AI, https://epoch.ai/data/ai-models, free to use with credit (CC BY).

    python -m app.ingestion.epoch_models                      # upsert into signals
    python -m app.ingestion.epoch_models --preview out.json   # write a file, no database
"""
from datetime import date, timedelta

from app.ingestion import epoch

CSV_URL = "https://epoch.ai/data/notable_ai_models.csv"
SIGNAL_NAME = "ai_model_training_compute"
START_DATE = "2018-01-01"

# Limits outside which the download must be wrong.
MIN_MODELS = 300
COMPUTE_RANGE = (1e10, 1e30)
MAX_DAYS_SINCE_LAST_MODEL = 180

# Developers with their own colour, matched against the start of each organisation
# name so that Google Brain, DeepMind and so on count as one. The rest are "Other".
DEVELOPERS = {
    "OpenAI": ("OpenAI",),
    "Google": ("Google", "DeepMind"),
    "Meta": ("Meta AI", "Facebook"),
    "Anthropic": ("Anthropic",),
    "xAI": ("xAI",),
    "Alibaba": ("Alibaba",),
    "DeepSeek": ("DeepSeek",),
}


def developer(organization: str) -> str:
    """The first listed organisation with its own colour, else "Other"."""
    for name in organization.split(","):
        for label, prefixes in DEVELOPERS.items():
            if name.strip().startswith(prefixes):
                return label
    return "Other"


def build_model(row: dict) -> dict:
    model = {
        "name": row["Model"],
        "org": row["Organization"].split(",")[0].strip() or "Unknown",
        "developer": developer(row["Organization"]),
        "date": row["Publication date"],
        "compute": epoch.number(row["Training compute (FLOP)"]),
        "confidence": row["Confidence"],
        "parameters": epoch.number(row["Parameters"]),
        "cost": epoch.number(row["Training compute cost (2023 USD)"]),
        "dataset": epoch.number(row["Training dataset size (total)"]),
        # Dataset size is counted in tokens for language models, and in images,
        # videos and so on for others.
        "tokens": "Language" in row["Domain"],
        "hours": epoch.number(row["Training time (hours)"]),
        "frontier": row["Frontier model"] == "True",
    }
    return epoch.drop_blanks(model)


def build_metadata(text: str, today: date) -> dict:
    rows = [r for r in epoch.read_rows(text) if r["Publication date"] >= START_DATE]
    models = [build_model(r) for r in rows]
    models = sorted((m for m in models if "compute" in m), key=lambda m: m["date"])
    year_ago = (today - timedelta(days=365)).isoformat()
    recent = [r for r in rows if r["Publication date"] >= year_ago]
    return {
        "models": models,
        "recent_total": len(recent),
        "recent_with_compute": sum(m["date"] >= year_ago for m in models),
    }


def find_problems(metadata: dict, today: date) -> list:
    """Every reason not to store this data. Empty means it is safe."""
    models = metadata["models"]
    if len(models) < MIN_MODELS:
        return [f"only {len(models)} models"]
    problems = [
        f"{m['name']}: compute {m['compute']} is out of range"
        for m in models
        if not COMPUTE_RANGE[0] < m["compute"] < COMPUTE_RANGE[1]
    ]
    problems += [f"{m['name']}: released in the future" for m in models if m["date"] > today.isoformat()]
    if (today - date.fromisoformat(models[-1]["date"])).days > MAX_DAYS_SINCE_LAST_MODEL:
        problems.append(f"newest model is from {models[-1]['date']}")
    return problems


if __name__ == "__main__":
    epoch.run(CSV_URL, SIGNAL_NAME, "models", "compute", build_metadata, find_problems)
