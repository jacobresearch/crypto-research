# Jacob Joseph | Intelligence V1

## 1 · Audit at ad79875, 29 December 2026

Local origin matches jacobresearch/crypto-research. Work on dev/intelligence-v1. Leave untracked pipeline/ alone. No production migration, workflow change, merge or deployment during development. This is a source audit. Database contents, hosting configuration, redistribution rights and production freshness remain unverified.

- migrations/001–005 cover FRED, prices, signals, model snapshots, SEC facts, exhibits and PDF inventory. Keep them intact. SEC uniqueness by ticker, concept, start, end and form loses accession history on updates. Capture versions before legacy upsert. Neither URL nor file path alone identifies document revisions.
- app/ingestion/sec_common.py handles Company Facts across four forms. sec_financials.py covers five issuers. Reuse fetch and concept aliases. investor_decks.py scans 8-K exhibits over 730 days, insufficient for 2023. investor_pdfs.py records paths and sizes. Neither is an operating metric parser. Protect all local originals, including other extensions and nested folders.
- app/signals/hyperscaler.py reconstructs discrete periods, aligns calendar ends and calculates growth. Aggregate includes MSFT, AMZN, GOOGL, META. ORCL is standalone. Correct website/app/page.tsx and test membership. Do not relabel consolidated capex as AI spend.
- app/api/main.py exposes health, latest and historical signals through psycopg2. Keep these contracts. Daily Update runs at 06:00 UTC for FRED, equities, Hugging Face, SEC, rates and hyperscalers. No document extraction, review or quality gate. Local tests directory empty.
- Next App Router with Tailwind, theme variables and ThemeToggle. Reuse nav, SignalChart, Sparkline and lib/market.ts (hourly caching, empty fallback). AI dashboard duplicates fetch logic. Research renders array order, Media contains placeholders. Preserve dashboards, reports/[slug] and research/[slug]. Reviewed website/AGENTS.md and installed Next layouts/pages guide.
- Audit verification used git status, remote and tracked files, inspected migration keys, scripts, routes and workflow. No network calls or live writes required. Next dependency is a stable identity and evidence model.

## Delivery sequence

Estimates are engineering days for one developer including tests, excluding issuer review and permission delays. Paths relative to market-terminal unless prefixed website or .github. P0 blocks release. P1 extends coverage. Under six calendar days remain before 4 January. A verified six-sector release is at risk even with reduced company depth. Assess readiness daily and withhold incomplete pages.

| Phase | Priority and dependencies | Effort | Changes and exit test |
|---|---|---|---|
| 2a | P0 after audit | 0.5–1 | app/config/coverage.json and registry.py. Deduplicate aliases, preserve multiple memberships and eight launch slots per industry. Test counts and fail closed on unverified entities. |
| 2b | P0 after 2a | 1–2 | migrations/006, app/config/metrics, tests. Load reviewed mappings separately from candidates. Run twice against disposable PostgreSQL. Check constraints, approval, replacement and lineage. |
| 3a | P0 after 2 | 2–4 | app/ingestion/{sec_common,sec_financials,investor_decks,investor_pdfs,disclosures}. Verify issuer, security, exchange, ownership, calendar, availability and rights from primary sources first. Start with existing four plus Oracle, FRED and two issuers per remaining industry. Backfill 2023 onward, reconcile samples to releases and rerun without duplicates. |
| 3b | P1 after 3a | 5–15+ | Add issuer adapters, non-US IR and 6-K discovery, manual imports, 40 slots then broader registry. Test throttling, retry limits, document changes and annual/event calendars. Expand toward 2020 only after parity. |
| 4 | P0 after validated samples | 1–2 | app/signals/{hyperscaler,fundamentals}, app/api/main.py, tests. Return approved observations and current derived series with unit, basis, evidence, freshness and coverage. Test missing peers, stale results, pagination, errors, cache and revisions. |
| 5a | P0 after audit, independent of ingestion | 1–2 | website/app/{layout,page,about,media,research,reports}, components/nav. Broaden positioning, sort dates, add filters, findings, credited covers and contact. Verify rights, slugs, theme and mobile links. Keep Binance video unpublished until authorised. |
| 5b | P0 after 4 | 2–3 | website/app/intelligence/[sector], components, lib/market.ts. Shared overview, KPIs, historical comparison, chain, economics, developments, research, outlook and methods. URL filters for company, period, metric and valid transforms. Test empty, loading, stale and outage states. |
| 5c | P1 after 5b | 1–2 | website/app/{sitemap,robots,opengraph-image,layout}, article metadata, canonical URLs, consent-aware subscriptions and aggregate analytics. Review providers, cost and privacy before enabling. |
| 6 | P0 after 3–5 | 1–2 | tests, website, .github/workflows. Reconcile every public series to sources. Run unit/API tests, npm run lint, npx tsc --noEmit, npm run build and desktop/mobile light/dark QA. Stage scheduled jobs only after replay and rate testing. |
| 7 | P0 after 6 | 0.5 | docs release notes, rollback and coverage matrix. Review preview, migration backup, secrets and freshness checks. Obtain owner approval before merge and deployment. Roll back via previous app version and disable new jobs, retain evidence. |

## Acceptance and methodology

Each sector needs three verified indicators, history, two comparable companies, a chain, introduction and linked evidence. Candidate first comparisons are consolidated capex/revenue for cloud providers, automation segment sales and orders, processor volumes and take rates, tokenized fund balances and flows, funded accounts and deposits, and FRED rates alongside retail revenues. Expand to the remaining flagship charts only with compatible definitions and sufficient history.

Keep original currency, scale, dates, fiscal labels, page or section and immutable digest. Hash private bytes locally. Store public links only where permitted. Map HTML tables or PDF cells with header and footnote evidence. Queue uncertain OCR, missing periods, mismatched scales, outliers, conflicting disclosures, acquisitions and changed definitions. Require recorded review before publication. Never interpolate. Only difference cumulative flows within the same fiscal year and basis. Keep point-in-time stocks separate. Record FX source, rate date and formula for conversions. Keep reported growth separate from calculated YoY. Use comparable periods with positive denominators. Preserve GAAP, IFRS and adjusted series separately.

Never sum transaction layers, confuse settlement with outstanding assets, combine conventional and tokenized AUM or equate active customers and accounts. Label selected-peer shares explicitly and suppress incomplete denominators. Display method, source, date and unit on every chart. Record files, checks, limitations and next dependency at every handoff.

## 2 · Foundation checkpoint

Changed market-terminal/app/config/{entities.json,coverage.json,registry.py,metrics.py}, migrations/006_intelligence.{py,sql}, tests/test_intelligence.py and .gitignore. 332 candidates, 364 category memberships including Circle in Tokenization, 40 distinct launch slots and 84 candidate concepts. Paytm and Franklin Templeton are provisional aliases for One97 Communications and Franklin Resources. Check brand versus issuer scope before activation.

From market-terminal use python -m unittest discover -s tests -v with TEST_DATABASE_URL pointing only at an empty disposable PostgreSQL database. All three tests passed locally, including running 006 twice, rejected duplicates, supersession, review and clearance gates. For a reviewed staging installation set DATABASE_URL externally and use python -m migrations.006_intelligence. Seeds are insert-only. Future renames, removals and changed definitions require separate reviewed migrations. No existing jobs read this schema.

All new candidates remain disabled. Legal identity, entity type, listing, parent history, reporting calendars, security identifiers and eligibility require verification. The concept list is not an issuer mapping. Use scope for product or segment, basis for accounting treatment and version for changed definitions. Guidance ranges, FX provenance, historical ownership and derived publication rules need further work. The publication view filters approved facts but does not replace application validation or database role restrictions. Next build a private disclosure adapter and reconcile to source evidence before API integration.

## Independent corrections from the audit

Updated market-terminal/app/signals/hyperscaler.py and tests/test_hyperscaler.py. The four-member aggregate now skips incomplete or ambiguous quarters. Fixture tests passed for membership, growth and omissions. Existing upsert-only storage can retain old partial periods. Reconcile historical signal rows in staging before release. No production records were edited.

Updated website/app/{page,layout,about/page,research/page,media/page}. Changed positioning and aggregate copy, added a typed media list, removed placeholders and sorted the archive without assigning a day to month-only publications. ESLint, tsc --noEmit and the network-enabled production build passed (134 static pages). Checked built HTML for the headline, removed placeholder and October 2025 ordering. No browser layout review yet. These corrections do not complete phases 4 or 5. Next dependency remains issuer validation and disclosure extraction in phase 3.
