# Roadmap

The working plan for [PROJECT_VISION.md](PROJECT_VISION.md). It records what exists,
what to build next and how we will know each piece works. Update it as work lands.

Last updated: 31 December 2026 (at commit `d1c64eb`).

## 1. Where things stand

### What exists

| Part | State | Notes |
|---|---|---|
| Website (`website/`) | Next.js, live at jacobjoseph.net | Market Intelligence, Research, Reports, Media, About. Pages read the terminal API through `MARKET_TERMINAL_API_URL` and refresh hourly. A failed refresh keeps the last good page. |
| Live dashboards | Macro, AI, Robotics, Crypto, Tokenization, Stablecoins, Fintech, Payments, Cybersecurity | Tokenization went live in `d1c64eb` (CoinGecko). |
| Placeholder categories | Quantum Computing, Space Economy, Biotech, Energy | Listed in `website/lib/categories.ts` with `live: false`. |
| Payments | Live since 31 December 2026 | Volume and take rates for 8 companies from earnings releases. |
| Market terminal (`market-terminal/`) | FastAPI + PostgreSQL | API has 4 routes: `/health` and three `/signals` routes. Hosted through a `Procfile`; the database is remote (`DATABASE_URL`). |
| Importers | 33 modules in `app/ingestion/` | FRED, SEC, equities, Epoch AI, Hugging Face, Models.dev, Eurostat, Comtrade, JARA, ERC-8004, x402, MCP Registry, stablecoins, tokenization, bank incidents, investor decks and PDFs, and others. |
| Signal calculators | 6 in `app/signals/` | rates, hyperscaler, margins, convergence, cross_asset, regime. |
| Schema | 7 migrations | Raw tables for SEC financials, investor decks and PDFs, model prices, MCP servers. |
| Tests | 17 test files | Unit tests for most recent importers. |
| Scheduling | GitHub Actions | Daily at 06:00 UTC, plus weekly country, Epoch AI and robotics jobs. |
| Reliability | Partial | Every daily step runs even if one fails. A freshness report goes on the run's summary page. GitHub emails a failed run to the account owner. |
| Document archive | On the Mac, ignored by git | `market-terminal/data/`: disclosures (99 MB), investor decks (88 MB), investor PDFs (84 MB). |
| Podcast pipeline | Running since 31 December 2026 | `app/podcasts.py` plus `pipeline/scripts/transcribe.py`. About 8 episodes (5.8 hours of audio) a day across 51 shows. |

### What is missing

- News, podcast, newsletter and industry report collection (Agents 1–3 and 6).
- A company registry. Company data lives inside individual importers.
- An earnings guidance database (Agent 5).
- A document store with text extraction that can be searched.
- The daily intelligence briefing.
- Every output agent (7–13), and any approval queue.
- Alerts beyond GitHub's failed-run email, such as push or chat alerts and alerts for stale data.
- Cost and run monitoring for the agents.

### Facts that change the plan

1. **The scheduled jobs run on GitHub, not on the Mac mini.** Imports run on GitHub's
   Ubuntu runners against a remote PostgreSQL database. Nothing in the repo is scheduled
   on the Mac mini today. Whisper and Ollama, and the large document archive, need the
   Mac mini. The plan below therefore uses both: **GitHub Actions for light API imports,
   and the Mac mini (launchd) for heavy local work** (transcription, PDF extraction,
   local models, the briefing). Both write to the same database.
2. **There is no shared data layer.** `app/database/models.py` and `connection.py` are
   empty. Each importer opens its own `psycopg2` connection and writes its own tables
   (most reuse `connect()` from `app/ingestion/agentic.py`). New agents need a run log and
   common schemas before we add more of them. The run log now exists (item 1.2).
3. **`pipeline/.gitignore` uses the wrong paths.** Its rules start with `pipeline/`, but
   a `.gitignore` inside `pipeline/` matches paths relative to itself. The root
   `.gitignore` keeps `config/.env` out of git, but audio and transcripts would be
   committed if someone ran `git add pipeline`. Fix this before `pipeline/` goes into git.
4. **The root `README.md` still says "Personal crypto research lab".** It is out of date
   with the cross-sector positioning.
5. **The `site-updates` branch on GitHub** holds only a temporary tokenization preview
   workflow. Everything else on it is already in `main`. It can be deleted once
   confirmed.

### Mac mini setup (31 December 2026)

Homebrew on this Mac belongs to the `admin` account, so nothing below uses it or needs `sudo`.

| Tool | Where | Notes |
|---|---|---|
| Claude Code 2.1 | `~/.local/bin/claude` (official installer) | Signed in with the claude.ai subscription, not an API key. Even a one-word call carries about 15,000 tokens of Claude Code's built-in context, so agent jobs must call it with a minimal system prompt and no tools. |
| Whisper | `pipeline/.venv` (`mlx-whisper`, model `whisper-large-v3-turbo`) | Runs on the M4's GPU. A 6-second clip took 6 seconds, including loading the model. |
| ffmpeg 7.1 | `~/.local/bin/ffmpeg`, linked to the binary bundled with `imageio-ffmpeg` in `pipeline/.venv` | Needed by Whisper to read audio. |
| Ollama 0.17 with `qwen3:8b` (and `llama3.1`, already present) | `/opt/homebrew/bin/ollama`, run by `~/Library/LaunchAgents/net.jacobjoseph.ollama.plist` | Starts at login, restarts if it stops, and listens only on 127.0.0.1. Logs go to `pipeline/logs/ollama.log`. |

`~/.zshrc` now adds `~/.local/bin` to `PATH`. Scheduled jobs use full paths and don't
rely on it.

## 2. Proposed architecture

```
 Sources (APIs, RSS, filings, podcasts, PDFs)
        │
        ▼
 ┌──────────────────────────────┐   ┌──────────────────────────────┐
 │ GitHub Actions (daily/weekly)│   │ Mac mini (launchd)           │
 │ light API importers          │   │ Whisper, PDF extraction,     │
 │ (existing 33)                │   │ Ollama, news and podcast     │
 └──────────────┬───────────────┘   │ agents, briefing             │
                │                   └──────────────┬───────────────┘
                ▼                                  ▼
 ┌─────────────────────────────────────────────────────────────────┐
 │ PostgreSQL (existing)                                            │
 │ signals · raw_* tables · NEW: sources, documents, items,         │
 │ companies, company_categories, agent_runs, briefings, approvals  │
 └──────────────┬──────────────────────────────────────────────────┘
                │                          Mac mini local disk:
                │                          audio, PDFs, transcripts
                ▼
 ┌──────────────────────────────┐
 │ FastAPI market terminal      │──► private terminal views (later)
 └──────────────┬───────────────┘
                ▼
 Website (only approved, validated outputs)
```

### Common pieces every agent uses (built in Phase 1)

- **`agent_runs` table:** agent, started, finished, status, items in and out, error,
  API cost. Every importer and agent writes one row per run.
- **`sources` registry:** a YAML file per agent in `market-terminal/app/config/sources/`
  listing feeds, podcasts, publishers and newsletters, with category tags and access
  terms (public, subscribed, do not republish).
- **`documents` and `items` tables:** a document is a source file (episode, PDF, article),
  identified by a content hash so it is never imported twice. An item is something
  extracted from it (summary, statistic, quote with timestamp, prediction), with a link
  back to the document and a type of `actual`, `guidance`, `estimate` or `our_forecast`.
- **Shared helpers:** one database connection, retries with backoff, a run logger and
  an alert sender.
- **Safety rule for LLM steps:** text from outside sources is treated as data and never
  as instructions. Every number an LLM extracts must quote the passage it came from.
  Anything without a quote is rejected.

## 3. Smallest useful end-to-end workflow: Daily Briefing v0

This is the first thing to build. It goes from collection through analysis to a
finished output, uses data the system already holds, and gives the user something to
read every morning.

**What it does (runs on the Mac mini at 07:00 UK time, after the 06:00 UTC import):**

1. Reads `agent_runs` and the freshness check. Lists failed imports and stale signals.
2. Reads the signals table. Lists significant moves since yesterday (for example over
   2 standard deviations, or a new high or low), with one line on why each matters.
3. Reads 20–40 RSS feeds for the priority sectors (AI, Robotics, Payments, Fintech,
   Tokenization, Crypto, Stablecoins, Macro). Removes duplicates and keeps the top 10.
4. Sends the material to Claude through Claude Code in headless mode (`claude -p`),
   which uses the user's Claude subscription rather than paid API credits. If Claude
   Code is out of usage or fails, it falls back to a local Ollama model, and the
   briefing says which model wrote it. Claude writes a short briefing in British
   English: priority items, moves, news, two or three research ideas and one chart idea.
5. Saves the briefing to the `briefings` table and a Markdown file, and emails it to
   the user (email paused for now).

**How the model is kept honest:** the model doesn't write the briefing directly. It
returns JSON that cites news items and data moves by ID. Code drops any entry citing an
unknown ID, or stating a number its cited sources don't contain (rounding allowed),
then writes the Markdown with real links. All data moves and system health are
written by code. Feed text is fenced as untrusted data.

**Done when:**

- It runs unattended for 7 days in a row, and any failed run sends an alert.
- Each briefing takes under 5 minutes to read, and every claim links to a source or a
  signal.
- No story appears twice in one briefing.
- It costs nothing beyond the existing Claude subscription (see section 5).

After this, the podcast pipeline (Phase 3) feeds a "From podcasts" section into the
same briefing, and so on for each new agent. Every agent has a visible output from the
day it ships.

## 4. Prioritised backlog

Each item lists what "done" means. Work top to bottom.

### Phase 1: infrastructure and reliability

| # | Item | Done when |
|---|---|---|
| 1.1 | Housekeeping: fix `pipeline/.gitignore`, update `README.md`, delete `site-updates` once confirmed | `git status` shows no audio or transcripts. README describes the cross-sector platform. **Done, except deleting `site-updates`.** |
| 1.2 | `agent_runs` table (migration 008) and run logger | All 33 importers and 6 signals write a run row. Existing tests pass. **Done:** `python -m app.run <module>` wraps any module without changing it, and every scheduled step uses it. Item counts and cost columns exist but stay empty until agents fill them. |
| 1.2a | Schedule or retire the convergence signal | The 10 `revenue_growth_yoy_*` signals (Fintech) haven't been rewritten in over 45 days because `app.signals.convergence` isn't in any workflow. It is either scheduled or its charts are retired. **Done 31 December 2026:** scheduled, with its importer (`convergence_financials`), in the daily run, and shown on the Fintech page as quarterly revenue growth for Robinhood, Coinbase, Schwab and Interactive Brokers. |
| 1.3 | Email alerts | A failed import or a signal stale for more than 2 expected intervals sends an email within 15 minutes. Mac mini jobs send through Gmail SMTP with an app password kept in `pipeline/config/.env`. GitHub Actions jobs keep GitHub's failed-run email. Tested by forcing a failure. **Paused at the user's request (31 December 2026).** |
| 1.3a | Local model setup | Install the `claude` CLI, Whisper, `ffmpeg`, and an 8B Ollama model sized for the 16 GB M4. One shared `llm.generate()` helper tries Claude Code first, then Ollama, and records which one answered and why. **Done:** `app/llm.py`. It calls Claude Code with its own short system prompt, no tools and no MCP servers, which cuts each call's overhead from about 31,000 to about 870 tokens. Supports JSON schemas for both models. |
| 1.4 | Mac mini scheduler | One launchd job that runs a Python entry point, logs to `pipeline/logs/` and writes `agent_runs`. Survives a reboot. **Done:** `pipeline/scripts/run_briefing.sh`, installed as `~/Library/LaunchAgents/net.jacobjoseph.briefing.plist` (a copy is kept in `pipeline/scripts/`). |
| 1.5 | Source registry format and `documents` / `items` tables (migration 009) | One schema reviewed and documented. Content-hash de-duplication tested. **Done:** `app/documents.py`; registries in `app/config/sources/` (news and podcasts). |
| 1.6 | **Daily Briefing v0** (section 3) | The acceptance criteria in section 3. **Built and running since 31 December 2026:** `app/briefing.py`, daily at 07:30 UK time. Saved to the `briefings` table and `pipeline/briefings/<date>.md`; no email while alerts are paused. The 7-day unattended check is still to come. |

### Phase 2: core dashboards

| # | Item | Done when |
|---|---|---|
| 2.1 | Stablecoins dashboard (reuses `stablecoin_supply`) | Live with supply by currency, issuer share and chain distribution. Methodology note on every chart. **Built 31 December 2026:** `app/ingestion/stablecoins.py` (DefiLlama, daily) and `website/app/dashboards/stablecoins/`. Charts: supply, issuer share by quarter, largest coins, backing, chains. |
| 2.1a | Tokenization data source | Checked 31 December 2026: DefiLlama's free API has no values for tokenized funds (BlackRock BUIDL and Franklin Templeton show none, Tether Gold only a market cap, and RWA-category protocols total about $2.3B against about $53B on CoinGecko). Its RWA asset data needs the paid Pro API. Tokenization stays on CoinGecko unless a paid source is approved. |
| 2.2 | Crypto dashboard | Live with exchange volumes and institutional flows. **Built 31 December 2026:** `app/ingestion/crypto_market.py` (CoinGecko and DefiLlama, daily, about 5 minutes because of CoinGecko's rate limit) and `website/app/dashboards/crypto/`. Charts: Bitcoin and the market, spot volume on trusted exchanges against on-chain exchanges, largest exchanges, largest on-chain venues, derivatives open interest, and companies holding Bitcoin and Ether. Spot ETF flows need a paid source and are not included. The exchange disclosures in `data/disclosures` are still pending review, so they aren't used on the public page. |
| 2.3 | Payments as its own category | Category in `categories.ts`. Payment volumes and take rates for at least 8 listed companies. **Built 31 December 2026:** `app/ingestion/payments.py` reads each quarter's earnings release on SEC EDGAR for PayPal, Block (Square), Affirm, Toast, Marqeta, Flywire, Payoneer and Remitly, and keeps the passage each figure came from. It checks each volume against the growth the release states, allowing for rounding, and leaves out quarters that disagree (two Payoneer quarters so far). Take rate is SEC revenue divided by volume; Block is left out of take rates. A review file goes to `market-terminal/data/review/payments_volume_review.csv`. Visa and Mastercard give only growth rates in their releases and are not included. |
| 2.4 | Chart standard | Every chart shows what the data shows, why it matters, what to watch next, and the source. Checked across all live dashboards. **Done 31 December 2026:** all 59 charts on the 9 live dashboards show what the data shows, So what, Now what, Framework and a source. Source lines were added to Macro's four yield charts, AI's five per-company capex charts and Fintech's charts. |
| 2.5 | Fix known data-loading issues | A list of failing or empty charts, with each one fixed or removed. **Done 31 December 2026:** no chart shows an unable-to-load or not-enough-history message, and the freshness check lists all 101 signals as current. |

### Phase 3: intelligence collection

| # | Item | Done when |
|---|---|---|
| 3.1 | News agent (extends the briefing's RSS step) | Runs twice a day. Removes duplicates across outlets, scores items, sends critical items as alerts and passes the rest to the briefing. **Built 31 December 2026:** `app/news.py`, at 03:00 and 15:00 (`net.jacobjoseph.news`). Stories are stored once in `documents` (kind `news_article`) with outlets merged. `qwen3:8b` triages each story 1 to 5 locally; its 5s are only nominees. Claude confirms which justify an alert (a small call), or without Claude a story needs 2 outlets. Alerts are Mac notifications plus `pipeline/alerts/<date>.md` (email paused). The briefing reads stored stories by score, and falls back to fetching if the agent hasn't succeeded in 6 hours. First run: 51 stories, 9 nominated, 3 confirmed. |
| 3.2 | Podcast pipeline | A registry of the shows the user supplies. New episodes are found, transcribed by Whisper on the Mac mini, summarised with timestamps and tagged by category. A one-hour episode is processed in under 30 minutes. **Built 31 December 2026:** `app/podcasts.py`, every 3 hours (`net.jacobjoseph.podcasts`). 51 shows. A 67-minute episode transcribes in about 3.5 minutes. If Claude Code is out of usage, `qwen3:8b` summarises at once and the summary is marked provisional; later runs redo up to 5 provisional summaries with Claude. (Tested: Qwen's summary of a 67-minute episode was usable but generic, and the quote check removed half its insights.) Every insight must quote the transcript word for word; code finds the timestamp and drops anything it can't find, or that states a number not in its quote. Summaries appear under "From podcasts" in the briefing. |
| 3.2a | Podcast registry gaps | Feeds found or confirmed for: CoinDesk Reports, The Protocol, Fundamentals, in the trenches by fomo, Mapping Out ETH 2.0, Trench Talk, UpOnly and Unlayered (not found in Apple's directory; possibly YouTube or X only). WuBlockchain's feed is empty and The Economist's lists few episodes. |
| 3.3 | Newsletter and Substack monitoring | RSS for public posts only. A summary and the main argument are stored. Paid text is never stored or published. **Built 31 December 2026:** `app/newsletters.py`, after each news run. It uses only the text a feed carries and never fetches websites; posts under 300 words are marked preview only. Claude summarises each post (thesis, evidence, predictions, companies). Every point must quote the post word for word, and Qwen is the provisional fallback. A "From newsletters" section is in the briefing. `app/config/sources/newsletters.yaml` is a **starter list of 14 for the user to replace**; Stablecoin Insider was disabled as off-topic filler. |
| 3.4 | Industry report ingestion | PDFs from a publisher registry are found, archived, text and tables extracted, and key statistics stored as items with page references. **Built 31 December 2026:** `app/reports.py`, daily at 05:20 (`net.jacobjoseph.reports`). Publishers are in `app/config/sources/reports.yaml`: BIS working papers, BIS Papers, Fed FEDS, ECB working papers and the FSB. `qwen3:8b` screens titles and abstracts, and only reports scoring 4 or more are downloaded. PDFs are archived in `market-terminal/data/reports/` and their text extracted per page. Claude gives findings and statistics with page numbers and exact quotes, marked actual, forecast or estimate; any quote not on its page (±1) is dropped. A "New reports" section is in the briefing. Tables are not yet extracted separately. IMF, WEF and most consultancies block automated readers. |
| 3.4a | House views (private) | **Built 2 January 2027:** `app/house_views.py`, daily at 07:00 (`net.jacobjoseph.house-views`). Reads new articles from 34 banks, asset managers and consultancies in `app/config/sources/house_views.yaml`, following each site's robots.txt. Index pages are left out, `qwen3:8b` keeps only research and outlooks on the sectors in `sectors.yaml`, and Claude (or Codex) summarises up to 15 a day, the year's outlooks and non-macro sectors first, each with checked quotes and a speaking framework. Shown on the terminal's House views and Talk pages only: the kind (`house_view`) is not read by the website's API, the daily briefing or the drafting agent, and only summaries, short quotes and links are stored. Vanguard, BNY, Fidelity, UBS, BCG and PwC's main site refuse automated readers; McKinsey gives only its feed's summaries. |

### Phase 4: corporate intelligence

| # | Item | Done when |
|---|---|---|
| 4.1 | Company registry | One record per company, tagged with several categories, holding tickers, CIK and investor relations URL. Existing SEC and investor deck importers use it. **Built 31 December 2026:** `app/config/companies.yaml` holds 51 companies (44 SEC filers, plus 7 that are private or listed abroad), each tagged with every category it feeds. `app/companies.py` syncs it to a `companies` table each day, checking every ticker against its CIK on EDGAR. SEC financials, fintech revenue, investor decks and payments now take their companies and CIKs from it. |
| 4.2 | Filings and investor deck archive | Stored by company and quarter in a fixed layout, with a document row for each. **Built 31 December 2026:** `app/filings.py`, daily at 04:40 on the Mac mini (`net.jacobjoseph.corporate`). It archives every SEC filer's 10-Q, 10-K and 20-F filings, plus every exhibit 99 of its earnings-release 8-Ks, to `data/filings/<TICKER>/<YYYY-Qn>/`, with a `documents` row (form, accession, period, size, SHA-256) for each. First run: 306 reports and 381 earnings exhibits for 44 companies (1.1 GB, two years). Earnings-release text is stored for 4.3. Foreign filers' 6-K releases are not yet included. |
| 4.3 | Guidance database | Guidance extracted from earnings materials with the quote and the period it covers. Each figure is compared with the actual result once reported. **Built 31 December 2026:** `app/guidance.py`, after the filings archive each morning. Code cuts each earnings release to its outlook passages (usually 1,000–9,000 characters), and Claude extracts each guided figure (metric, period, range, unit, GAAP or adjusted). Every figure must be quoted in the release, with its numbers in the quote. Revenue and GAAP EPS guidance are compared with SEC company facts once the quarter is reported. Companies that guide only on calls, such as Microsoft, have none. |
| 4.4 | Combined datasets | For example hyperscaler capex guidance compared with actual results, each with a methodology document. **First dataset built 31 December 2026:** `app/signals/capex_guidance.py` puts every full-year capex guidance figure from Alphabet, Amazon, Meta and Oracle beside actual capex from their 10-Ks (Meta including finance-lease principal, as it defines capex). It runs in the daily GitHub job. Charts for the AI dashboard are awaiting approval. |

### Phase 5: output production

| # | Item | Done when |
|---|---|---|
| 5.1 | Private terminal and approval queue | **Built 31 December 2026:** `app/terminal.py`, served by launchd (`net.jacobjoseph.terminal`) on the Mac's Tailscale address only (http://100.121.215.44:8787), so it's reachable from the user's devices but not the local network or the internet. Pages: briefing, queue (read, edit, approve, reject, set a date), calendar, alerts, health. Forms carry a token made at start-up. Drafts live in a `drafts` table: draft → approved → scheduled → published. Nothing is published without approval. |
| 5.2 | Drafting agent | **Built 31 December 2026:** `app/drafting.py` writes a newsletter on Mondays and an article on Tuesdays and Thursdays at 06:00 (`net.jacobjoseph.drafting`). It writes only from checked material (top news, podcast, newsletter and report summaries with quotes, and the capex guidance dataset). Claims cite numbered sources, and the source list is appended by code. Numbers not in the sources are flagged on the draft, not removed. |
| 5.3 | Distribution agent | **Built 31 December 2026; LinkedIn replaced by Substack at the user's request.** `app/distribution.py` runs after each news run (03:00 and 15:00). For each approved article or newsletter it creates: a Substack article, built by code from the approved text word for word, with no model involved; and an X thread drafted by Claude from the approved text only, checked against 280 characters with new numbers flagged. Both need the user's own approval. **Nothing is ever posted by the system:** there is no connection to Substack or X. Once approved, the terminal shows each draft ready to copy, and the user posts it and marks it as posted. |
| 5.4 | Publishing approved pieces | **Built 31 December 2026; manual only:** the terminal shows a "Publish to website" button on approved articles and newsletters, which needs a confirmation tick. `app/publish.py` renders the Markdown to HTML with raw HTML escaped, writes `website/content/research/<slug>.json`, commits only that file and pushes to main, and Vercel deploys it. The website lists published pieces first on Research and renders them in its own typography. Only the user's click publishes; no scheduled job does. |
| 5.4a | Daily briefing on the website | **Built 31 December 2026; manual only:** after each morning's briefing, `app/public_briefing.py` cuts a website version by code (no research ideas or system health, nothing written by the local model) and puts it in the queue. Once the user approves and publishes it, it appears at `/briefing`, with a menu link and a homepage card that stay hidden until the first one is published. |
| 5.5 | Podcast production | **Built 31 December 2026:** `app/production.py` drafts a weekly audio briefing script with show notes on Fridays (about 1,200 to 1,500 words, written for the ear, with [n] citations for checking). Once the user approves it, a terminal button narrates it on the Mac with the British English voice Daniel, at about 15 seconds per episode, and plays it in the terminal. The audio stays on the Mac, in `pipeline/audio_out/`, and is never uploaded. Spoken numbers ("87 and a half million") can be flagged as unsupported, so check flags by ear. |
| 5.6 | Video production | **Built 31 December 2026:** for every approved article, the distribution agent drafts a 3 to 5 minute explainer script: a hook, scenes with narration, a visual built from data and on-screen text, plus a description and a thumbnail idea. Drafts only; rendering video is not built. |
| 5.7 | Monthly report | **Built 31 December 2026:** a 2,000 to 3,000 word monthly review on the first Monday, with a section per sector where something material happened, connections across sectors, and an outlook. Approved reports can be published to the website from the terminal, like articles. |
| 5.8 | Chart and dataset ideas | **Built 31 December 2026:** up to four proposals every Wednesday, each with the question it answers, the chart, the data (marked already collected or to verify), the dashboard and why now. Approving one adds it to the build backlog; nothing is built automatically. |

### Phase 6: research coordination

| # | Item | Done when |
|---|---|---|
| 6.1 | Chief Research Agent | **Built 31 December 2026:** `app/research.py`, Sundays at 08:00 (`net.jacobjoseph.research`). It reads two weeks of checked material, every company guidance revision (worked out by code from the guidance database) and the hypotheses already tracked. It writes a private memo: narratives (emerging, strengthening, fading), contradictions between sources, evidence for and against tracked hypotheses, new testable hypotheses, and a ranked agenda with a suggested output for each. Entries citing unknown sources are removed, and numbers not in the sources are flagged. First memo: 6 narratives, 4 contradictions, 4 hypotheses, a 5-item agenda, nothing removed or flagged. |
| 6.2 | Hypothesis tracking | **Built 31 December 2026:** a `hypotheses` table with a running evidence log. The agent may change its confidence, but can only *suggest* supported or refuted; the user decides on the terminal's Research page. |
| 6.3 | Connecting research to production | **Built 31 December 2026:** the drafting agent takes article topics from the memo's agenda first. |
| 6.4 | Feedback from audience | Engagement data informing priorities. Needs the user's Substack and X statistics (no API is connected, by design); could be entered by hand in the terminal. Not started. |
| 6.4a | Quarterly figures for Energy and Space Economy | **Built 1 January 2027; review only:** `app/dashboard_updates.py` runs with the nightly filings job. It finds new results from GE Vernova, Tesla, Constellation, Cameco, Rocket Lab, Iridium, Planet and SpaceX, checks them against the published figures and lists them on the terminal's Data page. The user approves each update before it goes on the website. |
| 6.4b | AWS and Google Cloud revenue | **Built 1 January 2027:** `app/ingestion/cloud_revenue.py` runs with the nightly filings job and feeds the chart on the AI financials page. Microsoft is left out because it publishes no quarterly Azure figure. AI subscription revenue still has no data. |
| 6.5 | Expand industry coverage | Quantum computing, space, biotech and energy dashboards and sources. Not started. |

## 5. Risks, resources and costs

### Risks

| Risk | Mitigation |
|---|---|
| Wrong numbers reach the site | Typed items (actual, guidance, estimate, forecast), required source quotes, an approval queue and last-good fallbacks. |
| Copyright and paid content | Access terms in the registry. Only summaries and short attributed quotes are published. Paid text is never stored for publishing. |
| Prompt injection from outside documents | Documents are passed to models as data, tool access is limited in extraction steps, and outputs are checked against a schema. |
| The Mac mini goes down | launchd restarts jobs, a heartbeat alert fires if no run lands, and the light imports stay on GitHub Actions. |
| Two places running jobs (GitHub and Mac) | Both write `agent_runs`, so one view shows everything. |
| Building too much at once | Each phase ends with an output in use before the next one starts. |

### Running costs

The budget is **zero beyond the existing Claude subscription**. That means:

| Item | How it stays free |
|---|---|
| LLM work (briefing, summaries, extraction) | Claude Code in headless mode on the Mac mini, using the subscription. Ollama runs locally as a fallback when usage runs out. |
| Transcription | `whisper-cpp` runs locally on the M4. |
| News scoring and de-duplication | Rules and the local Ollama model; no cloud calls. |
| GitHub Actions | Current usage. Heavy work moves off it to the Mac mini. |
| PostgreSQL and API hosting | Current plan, unchanged. |
| Mac mini disk | About 300 MB today; audio is deleted once transcribed. Transcripts with timestamps are about 100 KB an episode (about 300 MB a year). |
| Database storage | Transcript text is about 60 KB an episode, about 175 MB a year in the hosted database. Check the plan's limit. |
| Claude usage for podcasts | About $0.10 of API-equivalent usage an episode, so about $0.80 a day at 8 episodes. |

Limits to plan around:

- Headless Claude Code draws on the same usage limits as interactive sessions. Agent
  jobs run at quiet hours (early morning) and are kept small, so they don't use up
  the usage needed for development work.
- An 8B local model on 16 GB writes noticeably weaker analysis than Claude. When it
  writes the briefing, the briefing is labelled as such. Ollama output is never
  published to the website.

## 6. Decisions

Decided on 31 December 2026:

1. **Alerts and the briefing go by email.**
2. **Heavy work runs on the Mac mini.** Light API imports stay on GitHub Actions.
3. **The budget is zero.** LLM work runs through Claude Code on the existing
   subscription, with Ollama as the fallback when usage runs out.
4. **The user supplies the podcast list.** A starter list of news feeds will be drafted
   for review.

Still open:

- The Gmail account to send from, and an app password for it, stored only in
  `pipeline/config/.env`.
