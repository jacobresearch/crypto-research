"""Global AI inference price index: what each provider charges for the same open model.

OpenRouter routes requests to many inference providers and publishes, for each model,
every provider serving it with its price per token, context length, quantisation and
recent uptime, through a public API that needs no key. This import records one
observation per model and provider a day (inference_price_observations, never updated
or deleted), so price changes, providers that drop a model and models that disappear
stay in the history.

Models: the open-weight families in FAMILIES, as OpenRouter lists them today (open
models are served by many providers, so the same model can be compared across them).
Providers: app/config/inference_providers.yaml says which are crypto-native
(decentralised networks) and which are traditional; unlisted providers are traditional.

Prices are list prices per million tokens; time to first token and speed are not
measured here (they would need paid test calls).

    python -m app.ingestion.inference_prices                     # record today's observations
    python -m app.ingestion.inference_prices --preview out.json  # no database
"""
import statistics
from datetime import date
from pathlib import Path
from typing import Optional

import requests

from app.ingestion.agentic import get_json, run

SIGNAL_NAME = "inference_price_index"
MODELS_URL = "https://openrouter.ai/api/v1/models"
ENDPOINTS_URL = "https://openrouter.ai/api/v1/models/{id}/endpoints"
PROVIDERS = Path(__file__).resolve().parents[1] / "config" / "inference_providers.yaml"
FAMILIES = ("deepseek/", "meta-llama/", "qwen/", "mistralai/", "moonshotai/", "z-ai/", "openai/gpt-oss")
MAX_MODELS = 80
PER_MILLION = 1_000_000

SCHEMA = """
CREATE TABLE IF NOT EXISTS inference_price_observations (
    observed DATE NOT NULL,
    model_id TEXT NOT NULL,
    provider TEXT NOT NULL,
    input_usd_per_m NUMERIC,
    output_usd_per_m NUMERIC,
    context_length INTEGER,
    quantization TEXT,
    uptime_1d NUMERIC,
    crypto_native BOOLEAN NOT NULL DEFAULT FALSE,
    PRIMARY KEY (observed, model_id, provider)
);
"""


def per_million(value) -> Optional[float]:
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    return round(v * PER_MILLION, 4) if v >= 0 else None  # -1 marks a variable price


def models_to_read(listing: dict) -> list:
    ids = [m["id"] for m in (listing or {}).get("data") or [] if m.get("id", "").startswith(FAMILIES) and ":free" not in m["id"]]
    return sorted(ids)[:MAX_MODELS]


def observations(model_id: str, answer: dict, today: str, crypto: set) -> list:
    rows = []
    for e in ((answer or {}).get("data") or {}).get("endpoints") or []:
        p = e.get("pricing") or {}
        provider = e.get("provider_name")
        if not provider:
            continue
        rows.append({"observed": today, "model_id": model_id, "provider": provider,
                     "input_usd_per_m": per_million(p.get("prompt")), "output_usd_per_m": per_million(p.get("completion")),
                     "context_length": e.get("context_length"), "quantization": e.get("quantization"),
                     "uptime_1d": e.get("uptime_last_1d"), "crypto_native": provider in crypto})
    return rows


def summarise(rows: list) -> dict:
    """model -> cheapest and median output price, provider count, crypto-native providers' prices."""
    out: dict = {}
    for model in sorted({r["model_id"] for r in rows}):
        rs = [r for r in rows if r["model_id"] == model and r["output_usd_per_m"] is not None]
        if not rs:
            continue
        prices = sorted(r["output_usd_per_m"] for r in rs)
        out[model] = {"providers": len(rs), "cheapest_output": prices[0], "median_output": statistics.median(prices),
                      "crypto_native": {r["provider"]: [r["input_usd_per_m"], r["output_usd_per_m"]] for r in rs if r["crypto_native"]}}
    return out


def build(today: date, stored: Optional[dict], conn) -> tuple:
    import yaml
    t = today.isoformat()
    crypto = set((yaml.safe_load(PROVIDERS.read_text()) or {}).get("crypto_native") or {})
    rows = []
    for model_id in models_to_read(get_json(MODELS_URL)):
        try:
            rows += observations(model_id, get_json(ENDPOINTS_URL.format(id=model_id), attempts=2, wait=3), t, crypto)
        except (requests.RequestException, ValueError):
            continue  # a model withdrawn between the two calls, or a passing error
    if conn:
        with conn.cursor() as cur:
            cur.execute(SCHEMA)
            for r in rows:
                cur.execute("""INSERT INTO inference_price_observations (observed, model_id, provider, input_usd_per_m,
                               output_usd_per_m, context_length, quantization, uptime_1d, crypto_native)
                               VALUES (%(observed)s, %(model_id)s, %(provider)s, %(input_usd_per_m)s, %(output_usd_per_m)s,
                               %(context_length)s, %(quantization)s, %(uptime_1d)s, %(crypto_native)s) ON CONFLICT DO NOTHING;""", r)
    summary = summarise(rows)
    history = dict((stored or {}).get("history") or {})
    history[t] = {m: s["median_output"] for m, s in summary.items()}
    metadata = {"as_of": t, "models": summary, "history": dict(sorted(history.items())),
                "observations_today": len(rows), "providers": sorted({r["provider"] for r in rows})}
    return len(rows), metadata


def find_problems(metadata: dict, stored: Optional[dict]) -> list:
    problems = []
    if len(metadata["models"]) < 10:
        problems.append(f"only {len(metadata['models'])} models priced")
    return problems


def describe(metadata: dict) -> str:
    return (f"{SIGNAL_NAME}: {metadata['observations_today']} prices for {len(metadata['models'])} models "
            f"from {len(metadata['providers'])} providers")


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
