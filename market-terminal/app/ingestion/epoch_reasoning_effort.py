"""Epoch AI's own benchmark runs at different reasoning effort settings, stored as
one signal for the test-time compute chart.

Labs let a model reason for longer before it answers, through settings such as
none, low, medium and high. Epoch runs some models at several of them. Settings
are grouped into four bands so that models from different labs line up: off
(none or minimal), low, medium, and the highest setting tested (high, xhigh or
max, whichever is highest).

    python -m app.ingestion.epoch_reasoning_effort                      # upsert into signals
    python -m app.ingestion.epoch_reasoning_effort --preview out.json   # write a file, no database
"""
from datetime import date

from app.ingestion import epoch

ZIP_URL = "https://epoch.ai/data/benchmark_data.zip"
BENCHMARKS = {
    "aime": f"{ZIP_URL}#otis_mock_aime_2024_2025.csv",
    "gpqa": f"{ZIP_URL}#gpqa_diamond.csv",
}
NAMES_URL = f"{ZIP_URL}#model_metadata.csv"
SIGNAL_NAME = "ai_reasoning_effort"

# Setting to band, and to its rank within the band: the highest-ranked setting tested wins.
SETTINGS = {
    "none": ("off", 0),
    "minimal": ("off", 1),
    "low": ("low", 0),
    "medium": ("medium", 0),
    "high": ("highest", 0),
    "xhigh": ("highest", 1),
    "max": ("highest", 2),
}
MIN_BANDS = 3

# Limits outside which the download must be wrong.
MIN_MODELS = 8
MAX_DAYS_SINCE_LAST_MODEL = 365


def model_names(text: str) -> dict:
    """Model version to its family name, which is the same for every setting."""
    return {
        row["model_version"]: row["model_group"] or row["display_name"]
        for row in epoch.read_rows(text)
        if row["model_group"] or row["display_name"]
    }


def bands(text: str) -> dict:
    """Base model version to {band: [setting, score]}, plus its release date and maker."""
    found = {}
    for row in epoch.read_rows(text):
        base, _, setting = row["Model version"].rpartition("_")
        score = epoch.number(row["mean_score"])
        if not base or setting not in SETTINGS or score is None:
            continue
        band, rank = SETTINGS[setting]
        model = found.setdefault(
            base,
            {
                "version": row["Model version"],
                "date": row["Release date"],
                "org": row["Organization"].split(",")[0].strip() or "Unknown",
                "bands": {},
            },
        )
        held = model["bands"].get(band)
        if held is None or rank > SETTINGS[held[0]][1]:
            model["bands"][band] = [setting, score]
    return found


def build_metadata(aime_text: str, gpqa_text: str, names_text: str, today: date) -> dict:
    names = model_names(names_text)
    models = {}
    for benchmark, text in (("aime", aime_text), ("gpqa", gpqa_text)):
        for base, found in bands(text).items():
            if len(found["bands"]) < MIN_BANDS or not found["date"]:
                continue
            model = models.setdefault(
                base,
                {
                    "name": names.get(found["version"], base),
                    "org": found["org"],
                    "date": found["date"],
                    "scores": {},
                },
            )
            model["scores"][benchmark] = found["bands"]
    for model in models.values():
        # The signal's value: the model with the best score at any setting gives it.
        model["best"] = max(score for bands in model["scores"].values() for _, score in bands.values())
    ordered = sorted(models.values(), key=lambda m: (m["date"], m["name"]), reverse=True)
    return {"as_of": today.isoformat(), "models": ordered}


def find_problems(metadata: dict, today: date) -> list:
    """Every reason not to store this data. Empty means it is safe."""
    models = metadata["models"]
    problems = []
    for benchmark in BENCHMARKS:
        count = sum(benchmark in m["scores"] for m in models)
        if count < MIN_MODELS:
            problems.append(f"only {count} models with several settings on {benchmark}")
    for m in models:
        for benchmark, found in m["scores"].items():
            for band, (setting, score) in found.items():
                if not 0 <= score <= 1:
                    problems.append(f"{m['name']} {benchmark} {setting}: score {score} is not a fraction")
    if models:
        newest = max(m["date"] for m in models)
        if (today - date.fromisoformat(newest)).days > MAX_DAYS_SINCE_LAST_MODEL:
            problems.append(f"newest model is from {newest}")
    return problems


if __name__ == "__main__":
    epoch.run(
        [BENCHMARKS["aime"], BENCHMARKS["gpqa"], NAMES_URL],
        SIGNAL_NAME,
        "models",
        "best",
        build_metadata,
        find_problems,
    )
