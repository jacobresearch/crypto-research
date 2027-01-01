# Energy dashboard

This is a reviewed snapshot of equipment demand and deployment. It covers GE Vernova and Tesla. There is no production database dependency.

## Quarterly updates

`python -m app.dashboard_updates` (market-terminal) runs each night with the filings job. It looks for the next quarter's results, checks them against the published figures and writes a review to market-terminal/data/review/quarterly/, which the terminal's Data page shows. It never changes the website.

To accept a review: check the values against the linked documents, run `python -m app.dashboard_updates --apply` from market-terminal, rewrite the captions it lists, build the site and publish as usual. The steps below rebuild the whole history from scratch, for checking or when a layout changes.

## Rebuild from scratch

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

## Nuclear, uranium and data centre demand

The new pages use supply.json, a separate reviewed snapshot. The original power infrastructure page remains at /dashboards/energy/charts. The full rebuild below is run by hand and does not change production tables.

### Source archive

Use the market-terminal virtual environment with the existing HTML and PDF readers (beautifulsoup4, pdfplumber and pypdfium2). Keep raw disclosures outside the repository. Set ENERGY_SUPPLY_DIR to the private working directory.

- Collect Constellation’s item 2.02 press releases using app.filings for CIK 1868275. Retain one 99.1 exhibit per quarter at `CEG/YYYY-Qn/8-K_ACCESSION_ceg-DATE991.htm`. Use the Nuclear Operations paragraph. Total output includes owned Salem output and, from Q4 2023, South Texas Project. The reported capacity factor excludes those interests.
- Save each [Cameco quarterly report page](https://www.cameco.com/invest/financial-information/quarterly-reports/2026/q3) as `CCJ-YYYY-Qn.html` and its linked management discussion PDF as `CCJ-YYYY-Qn.pdf`. Extend PAGES in app/energy_supply.py with the PDF page number for the three-month uranium table. The extractor verifies the period and the prior year comparison for both production and sales. Investigate conflicts before replacing an earlier published value.
- Save the [CSO release](https://www.cso.ie/en/releasesandpublications/ep/p-dcmec/datacentresmeteredelectricityconsumption2025/keyfindings/) as cso.html. For a new release update the CSO URL and confirm both GWh tables. Preserve the annual total and published shares. Quarterly values are independently rounded. Growth contribution is the change in data centre consumption divided by the change in metered consumption over the same years.
- Review the IEA endpoints and each US agreement in Demand.tsx against its linked announcement. Record only restored or incremental MW. Track actual output separately. Update commentary, labels, chart periods, scale checks and tests when adding new data.

From market-terminal, generate and compare the candidate before replacing the public snapshot. With both private directories set, run the complete reconciliation.

```sh
venv/bin/python -m app.energy_supply "$ENERGY_SUPPLY_DIR" > "$ENERGY_SUPPLY_DIR/candidate.json"
diff -u ../website/lib/energy/supply.json "$ENERGY_SUPPLY_DIR/candidate.json"
venv/bin/python -m pytest tests/test_energy_supply.py tests/test_energy_decks.py tests/test_decks.py tests/test_deck_collector.py -q
```
