"""Global GPU rental price index: one observation per provider, GPU and pricing model a day.

Every observation is kept (gpu_price_observations, never updated or deleted), including
offers that disappear or show no capacity, so price changes and withdrawn offers stay
in the history. The signal gpu_price_index holds the latest observation of each offer
and the daily series the website charts.

Sources, all free and public:
- Akash Console API (gpu-prices): per GPU model, the weighted average, median, lowest
  and highest price across providers, and GPUs available of those listed. Marketplace,
  no uptime commitment.
- Vast.ai public offer search: per GPU model, the median and lowest price per GPU-hour
  of rentable on-demand offers from verified hosts, and how many there are.
  Marketplace; hosts' reliability varies.
- Published list prices (app/config/gpu_list_prices.yaml): CoreWeave and AWS, as
  checked by hand. Each is observed on its checked date only, so an unchanged page is
  not recorded as a fresh daily observation.

    python -m app.ingestion.gpu_prices                     # record today's observations
    python -m app.ingestion.gpu_prices --preview out.json  # no database
"""
import json
import statistics
from datetime import date
from pathlib import Path
from typing import Optional

from app.ingestion.agentic import get_json, run

SIGNAL_NAME = "gpu_price_index"
AKASH_URL = "https://console-api.akash.network/v1/gpu-prices"
VAST_URL = "https://console.vast.ai/api/v0/bundles/"
LIST_PRICES = Path(__file__).resolve().parents[1] / "config" / "gpu_list_prices.yaml"

# Our GPU names -> (Akash model, Vast.ai gpu_name values).
GPUS = {
    "H100": ("h100", ["H100 SXM", "H100 PCIE", "H100 NVL"]),
    "H200": ("h200", ["H200", "H200 NVL"]),
    "A100": ("a100", ["A100 SXM4", "A100 PCIE", "A100X"]),
    "B200": ("b200", ["B200"]),
    "RTX 4090": ("rtx4090", ["RTX 4090"]),
    "RTX 5090": ("rtx5090", ["RTX 5090"]),
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS gpu_price_observations (
    observed DATE NOT NULL,
    provider TEXT NOT NULL,
    gpu TEXT NOT NULL,
    variant TEXT NOT NULL DEFAULT '',
    pricing_model TEXT NOT NULL,
    usd_per_gpu_hour NUMERIC,
    low NUMERIC,
    high NUMERIC,
    offers INTEGER,
    gpus_available INTEGER,
    gpus_listed INTEGER,
    gpus_per_instance INTEGER,
    region TEXT,
    terms TEXT,
    source_url TEXT NOT NULL,
    PRIMARY KEY (observed, provider, gpu, variant, pricing_model)
);
"""


def obs(observed: str, provider: str, gpu: str, pricing_model: str, price: Optional[float], source: str, **extra) -> dict:
    row = {"observed": observed, "provider": provider, "gpu": gpu, "variant": "", "pricing_model": pricing_model,
           "usd_per_gpu_hour": None if price is None else round(float(price), 4), "low": None, "high": None,
           "offers": None, "gpus_available": None, "gpus_listed": None, "gpus_per_instance": None,
           "region": None, "terms": None, "source_url": source}
    row.update(extra)
    return row


def from_akash(data: dict, today: str) -> list:
    rows = []
    wanted = {akash: ours for ours, (akash, _) in GPUS.items()}
    for m in (data or {}).get("models") or []:
        gpu = wanted.get(m.get("model"))
        if not gpu:
            continue
        p = m.get("price") or {}
        a = m.get("availability") or {}
        rows.append(obs(today, "Akash", gpu, "marketplace", p.get("weightedAverage"), "https://console.akash.network",
                        variant=f"{m.get('ram', '')} {m.get('interface', '')}".strip(), low=p.get("min"), high=p.get("max"),
                        offers=(m.get("providerAvailability") or {}).get("total"), gpus_available=a.get("available"),
                        gpus_listed=a.get("total"), terms="Marketplace; no uptime commitment; weighted average of providers' prices"))
    return rows


def vast_query(names: list) -> dict:
    return {"q": json.dumps({"gpu_name": {"in": names}, "rentable": {"eq": True}, "verified": {"eq": True},
                             "type": "on-demand", "limit": 500})}


def from_vast(offers_by_gpu: dict, today: str) -> list:
    rows = []
    for gpu, offers in offers_by_gpu.items():
        per_gpu = sorted(o["dph_total"] / o["num_gpus"] for o in offers if o.get("dph_total") and o.get("num_gpus"))
        rows.append(obs(today, "Vast.ai", gpu, "on-demand", statistics.median(per_gpu) if per_gpu else None,
                        "https://vast.ai", low=per_gpu[0] if per_gpu else None, high=per_gpu[-1] if per_gpu else None,
                        offers=len(per_gpu), gpus_available=sum(o.get("num_gpus") or 0 for o in offers),
                        terms="Marketplace; rentable on-demand offers from verified hosts; median per GPU-hour"))
    return rows


def from_list_prices(config: dict, known: set) -> list:
    """Published prices, observed on the date they were checked; ones already recorded are skipped."""
    rows = []
    for p in config.get("prices", []):
        row = obs(str(p["checked"]), p["provider"], p["gpu"], p["pricing_model"], p["instance_usd_per_hour"] / p["gpus_per_instance"],
                  p["source"], gpus_per_instance=p["gpus_per_instance"], region=p.get("region"), terms=p.get("terms"),
                  variant=p.get("variant", ""))
        if (row["observed"], row["provider"], row["gpu"], row["variant"], row["pricing_model"]) not in known:
            rows.append(row)
    return rows


def key(r: dict) -> tuple:
    return (r["provider"], r["gpu"], r["variant"], r["pricing_model"])


def build(today: date, stored: Optional[dict], conn) -> tuple:
    import yaml
    t = today.isoformat()
    rows = from_akash(get_json(AKASH_URL), t)
    offers = {gpu: (get_json(VAST_URL, vast_query(names)) or {}).get("offers") or [] for gpu, (_, names) in GPUS.items()}
    rows += from_vast(offers, t)
    known = set()
    if conn:
        with conn.cursor() as cur:
            cur.execute(SCHEMA)
            cur.execute("SELECT observed::text, provider, gpu, variant, pricing_model FROM gpu_price_observations;")
            known = set(cur.fetchall())
    rows += from_list_prices(yaml.safe_load(LIST_PRICES.read_text()), known)
    if conn:
        cols = list(rows[0]) if rows else []
        with conn.cursor() as cur:
            for r in rows:
                cur.execute(f"INSERT INTO gpu_price_observations ({', '.join(cols)}) VALUES ({', '.join(['%s'] * len(cols))}) "
                            "ON CONFLICT DO NOTHING;", [r[c] for c in cols])
    latest = {**{"|".join(key(r)): r for r in (stored or {}).get("latest", {}).values()}, **{"|".join(key(r)): r for r in rows}}
    series = dict((stored or {}).get("series") or {})
    for r in rows:
        if r["usd_per_gpu_hour"] is not None:
            series.setdefault("|".join(key(r)), {})[r["observed"]] = r["usd_per_gpu_hour"]
    metadata = {"as_of": t, "latest": latest, "series": series, "recorded_today": len(rows)}
    return len(rows), metadata


def find_problems(metadata: dict, stored: Optional[dict]) -> list:
    today = [r for r in metadata["latest"].values() if r["observed"] == metadata["as_of"]]
    problems = []
    if not any(r["provider"] == "Akash" for r in today):
        problems.append("no Akash prices today")
    if not any(r["provider"] == "Vast.ai" and r["usd_per_gpu_hour"] for r in today):
        problems.append("no Vast.ai prices today")
    return problems


def describe(metadata: dict) -> str:
    return f"{SIGNAL_NAME}: {metadata['recorded_today']} observations recorded, {len(metadata['latest'])} offers tracked"


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
