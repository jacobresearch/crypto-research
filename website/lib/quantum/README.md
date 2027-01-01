# Quantum computing dashboards

These are reviewed snapshots. The four deck configurations are disabled for scheduled jobs. No API key, recurring model call, new table or live database update is required.

## Updating the figures

1. Collect the original quarterly earnings exhibit and relevant investor slides using the existing filings collector. Keep the raw files private under `market-terminal/data/filings/TICKER/YYYY-Qn/` or set `QUANTUM_FILINGS_DIR` to a directory with that layout. File names follow `8-K_ACCESSION_EXHIBIT.htm`. The company mapping in Commerce.tsx reconstructs each public EDGAR link.
2. Use the issuer's current three-month revenue column and check the period, currency and scale. For example, $4,513 thousand becomes 0.004513 in the shared USD billions format and displays as $4.513M. Keep only the reported consolidated total, including acquired businesses from consolidation. Growth compares the same quarter a year earlier. Leave unavailable periods absent. Check overlapping periods for revisions before publishing.
3. Add the reviewed figures and source file to history.json. Keep bookings (orders during the quarter), remaining performance obligations and approximate backlog (balances at quarter end) separate. Never sum them. Adjust the set of covered periods and metric-specific checks in market-terminal/tests/test_quantum_history.py. Review every date, annotation, company comparison and contract column in Commerce.tsx.
4. For production.json preserve half-year periods, US$ millions and percentages as reported. Slide 6 of D-Wave’s Q2 2026 presentation lists the percentages in reverse chronological order in extracted text. The release assigns them to their respective periods. Verify against both disclosures.
5. Run the reconciliation suite from market-terminal with the full private archive available. An explicit directory makes missing files a failure.

```sh
QUANTUM_FILINGS_DIR="$PWD/data/filings" venv/bin/python -m pytest tests/test_quantum_history.py tests/test_decks.py tests/test_deck_collector.py tests/test_fintech_history.py -q
```

## Updating hardware

Record the disclosure year, system, technology, reported unit and primary source in hardware.ts. The timeline currently selects one event per company per year. Keep forecasts in the roadmap until the issuer reports a demonstration or release. Check benchmark definitions before comparing chip generations. The Rigetti dates are announcement dates.

Run lint, TypeScript and the site build. Check the directory, both dashboards, source links and exports in light and dark themes before requesting release approval.
