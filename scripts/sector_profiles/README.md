# Sector profile generators

Each script writes website/lib/sectorProfiles/<sector>.json (market size, public forecasts,
company profiles with sources). Run from anywhere: `python3 scripts/sector_profiles/ai.py`.
common.py and fin_common.py hold the shared helpers. To add a sector, copy fintech.py,
change the rows and market figures, run it, then import the JSON in lib/sectorProfiles/index.ts.

Rules: public sources only; no valuation, price targets or buy/sell; forecasts are labelled as
the named firm's view; no figures from private knowledge-base reports or from Gemini given
private material.
