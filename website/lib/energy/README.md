# Energy dashboard

This is a reviewed snapshot of equipment demand and deployment. It covers GE Vernova and Tesla. There is no scheduled ingestion or production database dependency.

## Refresh

1. Use the [GE Vernova earnings archive](https://www.gevernova.com/investors/reports-filings) to collect quarterly webcast presentations in a private directory. Keep original PDF filenames. Add each release date and the pages for unit metrics and Electrification to the GEV list in market-terminal/app/energy_decks.py. Check both the previous and current quarter labels.
2. Use the existing Tesla exhibits under market-terminal/data/filings/TSLA or supply the original 8-K exhibit files in the private directory. The early comparison deck is named 8-K_0000950170-24-046895_tsla-ex99_1.htm. Each source URL is in history.json. Append new investor updates to TESLA in release order.
3. From market-terminal, run the following with ENERGY_DECK_DIR set to that private directory. Review the candidate file against the slides before updating the public JSON and the coverage assertions.

```sh
venv/bin/python -m app.energy_decks "$ENERGY_DECK_DIR" > "$ENERGY_DECK_DIR/candidate.json"
diff -u ../website/lib/energy/history.json "$ENERGY_DECK_DIR/candidate.json"
venv/bin/python -m pytest tests/test_energy_decks.py tests/test_decks.py tests/test_deck_collector.py -q
```

4. Refresh commentary, slide references and dates in the Energy page. Check that the latest factory list matches Tesla's installed annual manufacturing capacity table. Run lint, TypeScript, a site build and check each chart filter and CSV. Never commit source decks.

## Interpretation

- Orders and sales are quarterly GW of equipment. GE Vernova added repowering to its wind volumes. Q1 2023 is absent for that series. The comparable Q1 2024 figure comes from Q1 2025.
- Grid charts use the Electrification segment's equipment figures, excluding services. The segment includes conversion and storage. Orders are a flow. Remaining performance obligations are a quarter-end balance. Growth uses reported values, including acquisitions.
- Tesla's deployments include both Powerwall and Megapack. Early MWh values retain precision after division by 1,000. Repeated GWh disclosures may differ by half a rounding increment. The capacity chart covers only Megapack sites in production.
- Trailing-year totals sum four consecutive quarters. Growth uses the same quarter a year earlier. Calculations use reported precision, so results can differ from annual or company-calculated figures.
