# Space Economy operating data

The three dashboards use a reviewed quarterly snapshot. They make no live data requests. Only extracted metrics and public disclosure links belong in this directory. The local filings archive stays outside Git.

## Quarterly updates

`python -m app.dashboard_updates` (market-terminal) runs each night with the filings job. It looks for the next quarter's results, checks them against the published figures and writes a review to market-terminal/data/review/quarterly/, which the terminal's Data page shows. It never changes the website.

To accept a review: check the values against the linked documents, run `python -m app.dashboard_updates --apply` from market-terminal, rewrite the captions it lists, build the site and publish as usual. The steps below rebuild the whole history from scratch, for checking or when a layout changes.

## Rebuild from scratch

From market-terminal, set SPACE_DECK_DIR to the private archive root. The existing filings collector supplies the naming convention TICKER/YYYY-Qn/form_accession_filename.htm. The 49 files used here are in data/filings on the research machine.

- RKLB uses the backlog paragraphs in quarterly and annual management discussions from Q1 2023 to Q3 2026. Check the latest five launch figures against [the Q3 2026 presentation, slide 6](https://investors.rocketlabcorp.com/static-files/211ee3e7-2c43-4f30-bca9-f7b8969a8ff3#page=6). The initial check used the indexed slide text because a direct download was unavailable.
- IRDM and PL use the 8-K earnings exhibits. Read Planet’s fiscal close inside the release. The January 2023 release sits under 2022-Q4 in the collector’s calendar folders.
- SPCX uses the [prospectus amendment](https://www.sec.gov/Archives/edgar/data/1181412/000162828026039276/spaceexplorationtechnologi.htm) saved as SPCX/S1_spaceexplorationtechnologi.htm plus Q2 and Q3 2026 earnings exhibits. Update the explicit period and column mapping in app/space_decks.py when another release arrives. Check each comparative against the prior release.

```sh
export SPACE_DECK_DIR=data/filings
venv/bin/python -m app.space_decks "$SPACE_DECK_DIR" > "$SPACE_DECK_DIR/space-candidate.json"
diff -u ../website/lib/space/history.json "$SPACE_DECK_DIR/space-candidate.json"
SPACE_DECK_DIR="$SPACE_DECK_DIR" venv/bin/python -m pytest tests/test_space_decks.py tests/test_decks.py tests/test_deck_collector.py -q
```

Resolve any mismatches against the linked publications before replacing history.json. Preserve originals for revisions, update the coverage tests, notes, dates and source lists in the three pages, and rerun tests with the archive present. Check the selected units in CSV exports and the actual fiscal dates on mobile. There is no production database change.

## Interpretation

- Rocket Lab reports backlog in millions of US dollars. Independently rounded segments may differ from total by $0.1 million. The chart divides by the reported total.
- Annual Falcon counts classify flights by primary payload. January–September totals cover the whole fleet. Keep these windows separate.
- Starlink additions use differences of rounded subscriber counts. Direct business and personal subscriptions exclude managed enterprise and government contracts. Connectivity revenue includes both groups. Iridium reports subscriptions in thousands and monthly ARPU in US dollars.
- Planet reports backlog in thousands of US dollars. Remaining performance obligations plus cancellable contracts equal backlog. The January 2025 balance uses the April comparative. Recognition percentages are cumulative management estimates as originally published. Annual contract value measures recurring mix. Earlier missing backlog observations are omitted.
