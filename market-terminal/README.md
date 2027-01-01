# Market terminal

Imports, signals and agents behind jacobjoseph.net's dashboards. The API runs on
Railway; the agents run on the Mac mini (pipeline/scripts) and in GitHub Actions.

## Company onboarding

Company figures come from quarterly investor documents, in two steps that run each
morning in `pipeline/scripts/run_corporate.sh`:

1. `app.deck_collector` downloads presentations (and, where a quarter has none, the
   earnings release) into `data/investor_pdfs/<TICKER>/`, per
   `app/config/deck_sources.yaml`.
2. `app.decks` extracts the figures defined in `app/config/deck_metrics.yaml`, keeping
   only figures whose quote is on the page, into the `company_deck_metrics` signal.

A company's definitions can sit in `deck_metrics.yaml` with `enabled: false` while its
documents are collected; nothing is extracted until it is switched on. `enabled: sample`
reads only its three newest documents, to check by hand before the full history.

Every stored figure records its file, page and quote, the period as written and its
calendar quarter, unit and currency, reported or outlook, basis (quarter, trailing
twelve months or balance), validation status (`quote-checked` by the agent,
`spot-checked` after a person compares it with the page) and, when a later document
restates it, the earlier values in `history`. Documents before 2023 are kept.

**Rule:** a company is onboarded only if it improves an existing dashboard or enables a
new comparison. Progress is measured in companies with checked history, not PDFs.

**Order:** done: NVIDIA, AMD. Batch 1 (sampling): Microsoft, Alphabet, Amazon, Meta (AI financials).
Batch 2: TSMC, Micron (chip supply chain). Batch 3: Coinbase, Robinhood (fintech).

**Six-week programme (from 4 January 2027, about 100 public companies):**

| Week | Work |
|---|---|
| 1 | Finish and validate the first ten; SEC financials layer, sector templates, automatic checks |
| 2-3 | US-listed companies across all sectors, about 30 a week; profiles go live as batches pass |
| 4-5 | Non-US companies (ASML, SK Hynix, Samsung, FANUC, Keyence, Adyen, Wise, Siemens) and gaps |
| 6 | Cross-company indicators, final checks |

Core financials (revenue, operating and net income, cash flow, capex, balances) come from
SEC company facts (`app.sec_facts`, signal `company_sec_financials`); decks are read for
segments, KPIs and guidance, and their figures are checked against the SEC's.

**Before switching a batch on, check:**

- every quarter since 2023 has a document (`.sources.json` in each folder lists each
  file's address and reporting period); fill gaps by hand;
- no duplicates (the collector keeps one copy per content hash);
- fiscal periods map to the right calendar quarter (`periods` in deck_metrics.yaml);
- after extraction, spot-check figures against the pages quoted, at least two quarters
  per company; missing figures stay blank, never estimated;
- note the time per document that `app.decks` prints, to plan the next batches.

Run one company by hand: `./venv/bin/python -m app.decks --ticker MSFT` after setting
its `enabled` to true.
