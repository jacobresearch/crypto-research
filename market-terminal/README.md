# Market terminal

Imports, signals and agents behind jacobjoseph.net's dashboards. The API runs on
Railway; the agents run on the Mac mini (pipeline/scripts) and in GitHub Actions.

## Company onboarding

Three layers of company data:

| Layer | Source | What |
|---|---|---|
| Standard financials | SEC company facts (`app.sec_facts`) | Revenue, margins, earnings, cash flow, capex, balances |
| Industry intelligence | Decks, releases (`app.decks`, templates in `sector_templates.yaml`) | Segments, operating KPIs, guidance |
| Proprietary intelligence | Our calculations (documented formulas) | Indices, market share, benchmarks |

Rules: GAAP and non-GAAP figures are never mixed (each figure records which); reported
currency is kept and any conversion is a documented derived figure; calculated values
are marked as such; restated values keep their history; nothing unverified is published.
The terminal's Data page (/data) shows coverage per company and the validation queue.

Company figures come from quarterly investor documents, in two steps that run each
morning in `pipeline/scripts/run_corporate.sh`:

1. `app.deck_collector` downloads presentations (and, where a quarter has none, the
   earnings release) into `data/investor_pdfs/<TICKER>/`, per
   `app/config/deck_sources.yaml`.
2. `app.decks` extracts the figures defined in `app/config/deck_metrics.yaml`, keeping
   only figures whose quote is on the page, into the `company_deck_metrics` signal.
   A file whose pages are pictures with no text (Microsoft's slides from fiscal Q3 2026) is
   skipped with a note, not counted as a failure.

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
Batch 2 (sampling from 2 Jan): Micron; TSMC waits on its results pages, which returned no
documents to the collector. Batch 3 (sampling from 2 Jan): Coinbase, Robinhood (fintech;
Robinhood from its SEC earnings releases). Batch 4, robotics (sampling from 2 Jan): Tesla
(update letters), Mobileye, FANUC (yen, fiscal year from April; `fy_april`, `currency: JPY`);
ABB (robotics division being sold to SoftBank) and Keyence wait on their investor pages.
Agility Robotics (Nasdaq: AGLT since November 2026), Tesla and Mobileye also get SEC facts.

**Programme to 7 February 2027 (100+ validated public companies):**

| By | Cumulative | Work |
|---|---|---|
| 10 Jan | 10 | SEC layer, templates, automatic checks; the first ten validated |
| 17 Jan | 45 | First expanded batch |
| 24 Jan | 80 | Broad US-listed coverage |
| 31 Jan | 100+ | Non-US companies |
| 7 Feb | 100+ validated | Proprietary indicators and sector dashboards |

Core financials (revenue, operating and net income, cash flow, capex, balances) come from
SEC company facts (`app.sec_facts`, signal `company_sec_financials`); decks are read for
segments, KPIs and guidance, and their figures are checked against the SEC's.

**AWS and Google Cloud revenue.** `app.ingestion.cloud_revenue` (also in `run_corporate.sh`)
reads both segments from the Amazon and Alphabet earnings releases already on this Mac,
with code rather than a model. It stores nothing if two releases disagree, Alphabet's
segments do not sum to its total, or AWS growth differs from the rate Amazon states; a
recast by either company needs a person to decide how to show the break. Signal:
`cloud_revenue`.

**DePIN disclosures.** Project blogs and updates are read like earnings releases by
`app.depin_disclosures` (after the company steps in `run_corporate.sh`): posts listed in each
project's sitemap (`app/config/depin_sources.yaml`) are archived privately in
`data/depin_disclosures/<PROJECT>/` with their publication date, then Claude extracts the
project's metrics, each kept only if its quote is in the post and its value in the quote.
Every figure carries a confidence class: A on-chain, B first-party API, C official
announcement, D independently confirmed, E our calculation, F target or unsupported claim.
Missing periods stay blank. Signal: `depin_disclosures`. Projects: Helium, GEODNET, NATIX,
Grass, Kled AI, io.net, Silencio, Auki; Akash, OVR and Slash wait on their sources.
The same collector reads humanoid makers' newsrooms (`--set humanoids`,
`app/config/humanoid_sources.yaml`, signal `humanoid_disclosures`): Figure AI, Agility
Robotics, Boston Dynamics; units built, shipped, on order and deployed, as each states them.

**Physical AI adoption.** IFR headline figures and company fleet counts, entered by hand with
their source pages in `app/config/physical_ai_figures.yaml` (`app.ingestion.physical_ai_adoption`).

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
