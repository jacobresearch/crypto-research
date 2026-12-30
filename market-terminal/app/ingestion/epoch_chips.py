"""Epoch AI's machine learning hardware, stored as one signal for the AI chips chart.

Performance is always the 16-bit matrix figure (Tensor-FP16/BF16), so chips are
compared like for like. Epoch's own "Energy efficiency" column is not used: it
takes each chip's best precision, which mixes 16-bit, 8-bit and 4-bit results.

    python -m app.ingestion.epoch_chips                      # upsert into signals
    python -m app.ingestion.epoch_chips --preview out.json   # write a file, no database
"""
import re
from datetime import date

from app.ingestion import epoch

CSV_URL = "https://epoch.ai/data/ml_hardware.csv"
SIGNAL_NAME = "ai_chip_performance"

# Limits outside which the download must be wrong. FLOP/s, watts, FLOP/s per watt.
MIN_CHIPS = 35
PERFORMANCE_RANGE = (1e13, 1e17)
POWER_RANGE = (10, 10_000)
MAX_EFFICIENCY = 2e13
MAX_DAYS_SINCE_LAST_CHIP = 540

# Makers with their own colour. The rest are "Other".
MAKERS = {
    "NVIDIA": "NVIDIA",
    "AMD": "AMD",
    "Google": "Google",
    "Amazon AWS": "Amazon",
    "Huawei": "Huawei",
    "Meta": "Meta",
}
CONSUMER = re.compile(r"GeForce|Radeon RX", re.I)
# Epoch's notes say where a power figure is a third party's or its own estimate.
POWER_ESTIMATED = re.compile(
    r"(not officially state|no official)[^\n]*TDP|TDP[^\n]*(estimate|semianalysis)", re.I
)


def build_chip(row: dict) -> dict:
    return epoch.drop_blanks(
        {
            "name": row["Hardware name"],
            "org": row["Manufacturer"] or "Unknown",
            "maker": MAKERS.get(row["Manufacturer"], "Other"),
            "date": row["Release date"],
            "performance": epoch.number(row["Tensor-FP16/BF16 performance (FLOP/s)"]),
            "power": epoch.number(row["TDP (W)"]),
            "power_estimated": bool(POWER_ESTIMATED.search(row["Notes"])),
            "memory": epoch.number(row["Memory (bytes)"]),
            "bandwidth": epoch.number(row["Memory bandwidth (byte/s)"]),
        }
    )


def merge_variants(chips: list) -> list:
    """Keep one entry per real difference in performance, power or memory.

    Epoch lists many near-identical versions of a chip. The earliest is kept. A
    version with no memory figure counts as the same as any that matches otherwise.
    """
    kept = []
    by_date = sorted(chips, key=lambda c: c["date"])
    for chip in [c for c in by_date if "memory" in c] + [c for c in by_date if "memory" not in c]:
        twin = next(
            (
                k
                for k in kept
                if all(k.get(f) == chip.get(f) for f in ("org", "performance", "power"))
                and ("memory" not in chip or k.get("memory") == chip["memory"])
            ),
            None,
        )
        if twin is None:
            kept.append(dict(chip))
        else:
            twin["date"] = min(twin["date"], chip["date"])
    return sorted(kept, key=lambda c: c["date"])


def build_metadata(text: str, today: date) -> dict:
    chips = [build_chip(r) for r in epoch.read_rows(text) if not CONSUMER.search(r["Hardware name"])]
    return {"chips": merge_variants([c for c in chips if "performance" in c and "date" in c])}


def find_problems(metadata: dict, today: date) -> list:
    """Every reason not to store this data. Empty means it is safe."""
    chips = metadata["chips"]
    if len(chips) < MIN_CHIPS:
        return [f"only {len(chips)} chips"]
    problems = []
    for c in chips:
        if not PERFORMANCE_RANGE[0] < c["performance"] < PERFORMANCE_RANGE[1]:
            problems.append(f"{c['name']}: performance {c['performance']} is out of range")
        if "power" in c:
            if not POWER_RANGE[0] < c["power"] < POWER_RANGE[1]:
                problems.append(f"{c['name']}: power {c['power']} is out of range")
            elif c["performance"] / c["power"] > MAX_EFFICIENCY:
                problems.append(f"{c['name']}: performance per watt is implausible")
    if (today - date.fromisoformat(chips[-1]["date"])).days > MAX_DAYS_SINCE_LAST_CHIP:
        problems.append(f"newest chip is from {chips[-1]['date']}")
    return problems


if __name__ == "__main__":
    epoch.run(CSV_URL, SIGNAL_NAME, "chips", "performance", build_metadata, find_problems)
