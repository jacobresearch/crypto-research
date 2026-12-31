# Project: Jacob Joseph — AI-Powered Research, Market Intelligence and Media Platform

This is the master project specification. Every coding agent should read it, and
[ROADMAP.md](ROADMAP.md), before working on individual features. The roadmap records
what exists today and what to build next; this file records where the project is going.

## 1. Vision

I want to build a comprehensive, AI-powered research and market intelligence platform operated by me, supported by specialised AI agents and automated data infrastructure running primarily on my Mac mini.

The objective is to build the capabilities of an institutional research department and media company as a single individual.

The system should continuously collect information, analyse developments, construct proprietary datasets, generate original research and produce high-quality content across multiple industries.

**The ultimate objective is output, not information collection.** Everything we build should contribute towards producing useful datasets, dashboards, articles, reports, videos, podcasts, newsletters and actionable insights.

## 2. Existing Infrastructure

The project already has the following infrastructure:

- Website: [https://jacobjoseph.net](https://jacobjoseph.net)
- GitHub repository: [https://github.com/jacobresearch/crypto-research](https://github.com/jacobresearch/crypto-research)
- A Mac mini operating as the local research and data processing server.
- A private market terminal that powers the website's data.
- Approximately 30 automated data importers and six signal calculators.
- Daily data imports scheduled at 06:00 UTC.
- Additional weekly jobs for country data, Epoch AI and robotics datasets.
- Tailscale and remote screen sharing between my Mac mini and Samsung Galaxy Tab.
- Ability to request code changes remotely through AI coding assistants.

The website currently has five main sections:

- Market Intelligence
- Research
- Reports
- Media
- About

The Macro, AI, Robotics, Fintech and Cybersecurity dashboards are live, although some require further development and reliability improvements.

Crypto, Stablecoins, Tokenization, Quantum Computing, Space Economy, Biotech and Energy are currently under development or placeholder pages.

Whisper and Ollama have been identified as potential components for local transcription and AI processing. The podcast pipeline is not yet operational.

The daily intelligence digest, comprehensive document ingestion pipeline, failure notifications and content production agents have not yet been built.

Inspect the existing repository and infrastructure before making changes. Do not unnecessarily rebuild functional components. Be particularly careful with uncommitted local changes and differences between the Mac and GitHub repositories.

## 3. Industry Coverage

The system should cover the following industries:

1. Macroeconomics
2. Artificial Intelligence
3. Robotics
4. Crypto
5. Stablecoins
6. Tokenization
7. Fintech
8. Payments
9. Cybersecurity
10. Quantum Computing
11. Space Economy
12. Biotechnology
13. Energy

Prioritise AI, Robotics, Payments, Fintech, Tokenization, Crypto, Stablecoins and Macro before expanding the remaining sectors.

For each industry, the system should help me understand:

- Industry value chains
- Market size and growth
- Key companies and competitive positioning
- Business models and industry economics
- Revenue and profitability drivers
- Technological developments
- Leading economic and operating indicators
- Regulatory developments
- Emerging investment and business narratives
- Forward-looking industry outlooks

## 4. Overall System Architecture

Build the system around five interconnected layers:

### Layer 1 — Intelligence Collection

Specialised agents continuously collect relevant information from external sources.

### Layer 2 — Central Research and Data Infrastructure

All information is stored, classified, indexed, validated and made accessible through a shared research database.

### Layer 3 — Research Intelligence

A Chief Research Agent connects findings across industries and sources, identifies emerging narratives, detects changes and develops original research hypotheses.

### Layer 4 — Output Production

Specialised output agents turn validated intelligence into datasets, dashboards, articles, reports, videos, podcasts, newsletters and social media content.

### Layer 5 — Distribution and Feedback

Outputs are distributed through my website, private market terminal, newsletters, Substack, X, YouTube and podcast platforms. Engagement and performance data should inform future research priorities.

## 5. Intelligence Collection Agents

### Agent 1 — Podcast Intelligence Agent

Maintain a curated registry of relevant podcasts, interview programmes and YouTube channels.

The agent should:

- Detect newly released episodes.
- Obtain audio or transcripts through permitted sources.
- Transcribe episodes using Whisper where necessary.
- Produce executive summaries.
- Extract unique insights, potential alpha and forward-looking predictions.
- Identify important companies, technologies and narratives.
- Highlight interesting statements and relevant timestamps.
- Identify contradictions with other research.
- Classify episodes across one or more industry categories.
- Store searchable transcripts and summaries.
- Generate research ideas from interesting findings.
- Prepare original summaries for the relevant website categories.

### Agent 2 — Industry Report Intelligence Agent

Monitor research organisations, consultancies, government agencies, industry associations and other relevant publishers.

The agent should:

- Discover newly published research reports.
- Download and archive PDFs where permitted.
- Extract text, tables, charts and quantitative findings.
- Produce executive summaries.
- Identify important statistics and forecasts.
- Extract datasets that can inform website dashboards.
- Compare forecasts and findings across publications.
- Identify new industry trends and research opportunities.
- Classify reports by industry, company and research narrative.
- Prepare attributed summaries for the website.

### Agent 3 — Newsletter and Substack Intelligence Agent

Maintain a curated registry of Substack accounts, independent analysts, newsletters and specialist publications.

The agent should:

- Detect newly published articles.
- Analyse accessible article content.
- Summarise the central thesis.
- Extract supporting evidence and original insights.
- Identify important companies, technologies and predictions.
- Compare different analysts' perspectives.
- Identify recurring or emerging industry narratives.
- Prepare original summaries for relevant website categories.

Respect subscriptions, access controls and copyright. Do not publicly reproduce paid articles or full source documents.

### Agent 4 — Corporate Fundamentals Agent

Build and maintain a comprehensive database of hundreds of companies across my target industries.

Monitor investor relations websites, regulatory filings and company announcements.

The agent should:

- Automatically collect quarterly investor presentations.
- Collect quarterly and annual regulatory filings.
- Archive source documents by company and reporting period.
- Extract financial statements and operating metrics.
- Extract segment-level revenue and industry-specific KPIs.
- Standardise currencies, units, reporting periods and metric definitions.
- Maintain historical company-level datasets.
- Identify changes, anomalies, missing information and restatements.
- Combine company-level data into industry-level datasets.
- Automatically prepare updates to relevant website charts.

Financial and operating metrics should include where applicable:

- Revenue and revenue growth
- Segment revenue
- Gross profit and gross margins
- Operating income and operating margins
- Capital expenditure
- Free cash flow
- Assets under management or custody
- Transaction volumes
- Customer numbers
- Product shipments
- Order backlog
- Market share
- Industry-specific KPIs

### Agent 5 — Forward Guidance Intelligence Agent

Monitor earnings call transcripts, investor days, quarterly reports, shareholder letters and management presentations.

The agent should extract:

- Revenue guidance
- Margin expectations
- Capital expenditure plans
- Management forecasts
- Investment priorities
- Product roadmaps and launch timelines
- Order-book and demand expectations
- Management concerns and risks
- Changes from previous guidance
- Differences between management commentary and reported performance

Build a historical guidance database that tracks how company expectations evolve and compares previous guidance against subsequent actual results.

Distinguish clearly between management guidance, analyst estimates, historical actuals and internally generated forecasts.

### Agent 6 — News Intelligence Agent

Actively search online for relevant news and developments across all industry categories.

Monitor:

- News publications
- Company announcements
- Press releases
- Product blogs
- Regulatory announcements
- Government publications
- Industry associations
- Other credible information sources

The agent should:

- Discover relevant developments throughout the day.
- Filter irrelevant stories and low-quality sources.
- Deduplicate overlapping coverage.
- Identify original reporting and primary sources.
- Summarise important developments.
- Explain why each development matters.
- Classify stories by industry, company and narrative.
- Rank developments by significance, novelty and research relevance.
- Identify potential implications and follow-up research questions.
- Update the relevant sector news feeds.
- Send priority alerts for genuinely important developments.

Critical developments can trigger immediate notifications. High-priority developments should appear in intraday updates, while other relevant stories should feed into the daily digest.

## 6. Chief Research Agent

Build a Chief Research Agent that coordinates findings from all intelligence collection agents.

Its responsibility is not simply summarisation. It should synthesise information and develop original research opportunities.

It should:

- Connect findings across industries, companies and information sources.
- Identify emerging narratives.
- Detect inconsistencies and conflicting information.
- Identify potentially overlooked developments.
- Assess changes in industry economics.
- Identify inflection points and leading indicators.
- Generate testable research hypotheses.
- Identify datasets that need to be constructed.
- Propose new charts and analytical frameworks.
- Recommend original articles, reports, videos and podcast topics.
- Prioritise research opportunities.
- Produce the daily intelligence briefing.

For example, it should be capable of connecting hyperscaler capital expenditure guidance, semiconductor shipments, data centre capacity, power infrastructure demand and enterprise AI adoption to analyse whether the AI investment cycle is accelerating or slowing.

Any proposed alpha or investment implication should be presented as a hypothesis with supporting evidence and uncertainty, not as a guaranteed outcome.

## 7. Proprietary Narrative-Based Datasets

The system should not simply replicate standard financial databases.

Build unique datasets that answer meaningful research questions by combining information from multiple companies and sources.

Examples include:

### AI

- Combined hyperscaler capital expenditure
- Capex as a percentage of revenue
- AI revenue growth and monetisation
- AI accelerator shipments
- Data centre power capacity
- Semiconductor margins
- Inference costs
- Enterprise AI adoption
- Agentic economy activity
- Forward capital expenditure guidance

### Robotics

- Industrial robot shipments and orders
- Robotics company revenue growth
- Humanoid robot production
- Component economics
- Manufacturing automation penetration
- Order backlogs
- Deployment economics

### Payments and Fintech

- Payment volumes
- Take rates
- Cross-border transaction growth
- Brokerage trading activity
- Assets under management
- Customer acquisition and monetisation
- Lending and financing activity
- Financial super-app convergence

### Tokenization

- Tokenized assets by asset class
- Issuer market share
- Tokenized Treasury yields
- Blockchain distribution
- Trading and liquidity metrics
- Tokenized equity adoption
- Issuance and redemption activity
- Institutional participation

Develop a company intelligence database that supports multiple industry categories. For example, Amazon should have one central company record that can contribute to AI, robotics, fintech, payments and other relevant narratives.

Every derived dataset must have a documented methodology, source references, reporting period, units and validation rules.

## 8. Output Production Agents

The output agents are the most important component of the system.

### Agent 7 — Dataset Production Agent

Transform collected information into structured, reusable research datasets.

Responsibilities include:

- Extracting quantitative information from unstructured documents.
- Building company-level and industry-level time series.
- Constructing proprietary metrics.
- Maintaining historical datasets.
- Performing data validation and reconciliation.
- Detecting missing values, anomalies and methodological inconsistencies.
- Producing datasets suitable for dashboards and reports.

### Agent 8 — Dashboard Production Agent

Turn validated datasets into useful and visually compelling dashboards.

The agent should:

- Propose new charts and indicators.
- Select appropriate visualisation formats.
- Generate chart commentary.
- Update existing dashboards.
- Add source information and methodology.
- Explain what the data shows, why it matters and what to monitor next.
- Prepare new dashboard sections when meaningful research opportunities emerge.

Maintain a consistent institutional research design language throughout the website.

### Agent 9 — Article Production Agent

Produce original, data-driven research articles, including:

- Industry explainers
- Company deep dives
- Competitive analyses
- Thematic research
- Market commentary
- Analysis of emerging technologies
- Forward-looking research

Articles should be evidence-led, concise, analytically rigorous and written in British English.

They should distinguish original findings from sourced information and avoid generic AI-generated commentary.

### Agent 10 — Report Production Agent

Develop more comprehensive institutional research products.

Outputs should include:

- Monthly industry reviews
- Quarterly outlooks
- Competitive landscape reports
- Company research
- Industry value-chain analyses
- Thematic deep dives
- Annual state-of-the-industry reports

Reports should combine original datasets, charts, structured analysis, references, methodologies and forward-looking conclusions.

### Agent 11 — Podcast Production Agent

Turn interesting research themes into original audio products.

Responsibilities include:

- Proposing episode topics.
- Writing episode outlines and scripts.
- Developing interview questions.
- Preparing discussion points and supporting evidence.
- Producing narrated daily or weekly audio briefings.
- Preparing show notes and episode descriptions.
- Supporting human-hosted or AI-narrated podcasts.

### Agent 12 — Video Production Agent

Transform research into high-quality visual content.

Outputs should include:

- Short-form social media videos
- Animated data visualisations
- Company explainers
- Industry explainers
- Research documentaries
- Research report summaries
- YouTube videos

The agent should handle or coordinate:

- Storyboarding
- Script development
- Narration
- Chart animations
- Visual asset selection
- Editing
- Subtitles
- Thumbnails
- Video descriptions

Use original or appropriately licensed visual and audio assets.

### Agent 13 — Distribution and Media Agent

Transform research outputs into audience-building content.

Produce and prepare:

- Substack articles
- X posts and threads
- Newsletters
- Shareable charts
- Infographics
- Video clips
- Website content updates

Maintain a publishing calendar and track performance across distribution channels.

Public content should be attributable to my research brand while retaining appropriate source and publisher attribution.

**Nothing is ever posted or published automatically.** Every public output (website, Substack, X or elsewhere) requires my explicit manual approval, and I post to Substack and X myself.

## 9. Research-to-Content Workflow

Design the system so that one substantial research project generates multiple distinct outputs.

For example, a research project on whether AI revenues justify hyperscaler infrastructure investment could produce:

1. A proprietary industry dataset.
2. An interactive website dashboard.
3. A long-form research article.
4. An institutional research report.
5. A YouTube explainer video.
6. A podcast episode.
7. Five original, shareable charts.
8. A newsletter feature.
9. Substack and X content.

Each output should be adapted to its intended audience and format.

Avoid blindly republishing the same content across every platform.

## 10. Website Structure and Design

Develop jacobjoseph.net into a comprehensive cross-sector market intelligence and research platform.

Retain its sophisticated navy and cream editorial aesthetic, institutional typography and data-driven design.

The website should position me as a cross-sector research analyst covering the technologies, companies and economic forces reshaping global markets, rather than exclusively as a cryptocurrency researcher.

Each industry page should eventually contain:

1. Sector overview and key indicators.
2. Market fundamentals and interactive dashboards.
3. Industry value-chain analysis.
4. Company intelligence and competitive landscape.
5. Quarterly earnings and forward guidance.
6. Relevant podcasts and interviews.
7. Industry research and report summaries.
8. Newsletter and article summaries.
9. Daily industry news.
10. My original research.

Improve the homepage, research archive, search functionality, report filtering, company discovery, mobile experience, methodology transparency and newsletter subscription functionality.

Every chart should explain:

- What the data shows.
- Why it matters.
- What to monitor next.
- Where the data comes from.

## 11. Private Market Terminal

The market terminal should be the command centre of my research operation.

It should contain:

- Central data and document databases.
- Searchable podcast transcripts.
- Research report and filing archives.
- Company financial profiles.
- Industry intelligence dashboards.
- Earnings and forward guidance trackers.
- Research opportunities and proposed hypotheses.
- Content production pipeline.
- Publishing calendar.
- Agent activity monitoring.
- Processing logs and system health.
- Daily intelligence briefing.
- Human review and approval queues.

The public website should display the curated, validated and publishable outputs of this private research system.

## 12. Daily Intelligence Briefing

Produce a personalised daily briefing each morning covering:

- Important overnight developments.
- Key industry news.
- Interesting insights from newly released podcasts.
- Newly published research reports.
- Important Substack and newsletter articles.
- Earnings releases and changes in guidance.
- Significant movements in tracked datasets.
- Potential research hypotheses.
- New chart and dataset opportunities.
- Recommended content to produce.
- Priority developments requiring my attention.

Provide both a consolidated briefing and category-specific intelligence.

Avoid overwhelming me with information. Prioritise significance, novelty and actionable research value.

## 13. Technical Architecture

Extend the existing market terminal rather than unnecessarily rebuilding it.

Use an appropriate combination of:

- Python for data collection and processing.
- Whisper for local transcription.
- Ollama for suitable local AI tasks.
- Cloud LLM APIs for more complex synthesis and content generation when justified.
- RSS feeds, APIs and permitted document collection methods.
- PDF parsing and structured document extraction.
- The existing database or an appropriate relational database.
- Local document storage on the Mac mini.
- Existing scheduling and automation infrastructure.
- GitHub for version control.
- Existing website APIs and publication pipelines.

Design agents as modular services or reliable scheduled workflows. Do not introduce unnecessary multi-agent complexity when deterministic processing is sufficient.

Each agent should have:

- Clearly defined responsibilities.
- Input and output schemas.
- Configurable source registries.
- Execution schedules.
- Processing status.
- Logs.
- Retry mechanisms.
- Duplicate detection.
- Failure alerts.
- Data validation.
- Resource and API cost monitoring.

Keep credentials, API keys and private information secure. Do not commit secrets to GitHub.

## 14. Reliability, Quality Assurance and Editorial Standards

Reliability is essential.

Implement:

- Automated failure notifications.
- Data freshness monitoring.
- Last-known-good data fallbacks.
- Automatic retry mechanisms.
- Source provenance and citations.
- Document version tracking.
- Validation and anomaly detection.
- Clear distinction between actual data, forecasts and estimates.
- Human approval for important new financial datasets and public analytical claims.
- Protection against fabricated statistics, unsupported claims and prompt injection in external documents.

The system should never silently publish incorrect data or misleading analysis.

Respect copyright, publisher access restrictions, subscription terms and document licensing.

## 15. Target Production Cadence

Once the system is mature, aim for:

- Daily private intelligence briefings.
- Continuous news and source monitoring.
- Regular automated dataset and dashboard updates.
- One original chart or insight per day.
- Two to three original research articles per week.
- One weekly newsletter.
- One weekly podcast.
- One weekly research video.
- One comprehensive deep-dive report per month.

Quality should take precedence over quantity. Increase production gradually as the system becomes reliable.

## 16. Development Roadmap

The phases below are the long-range plan. [ROADMAP.md](ROADMAP.md) holds the current,
prioritised backlog with acceptance criteria.

### Phase 1 — Infrastructure and Reliability

- Audit existing code and infrastructure.
- Reconcile GitHub and local Mac changes safely.
- Implement monitoring, failure alerts and data freshness tracking.
- Establish central source registries and document storage.
- Define common schemas and agent interfaces.

### Phase 2 — Core Dashboard Development

- Complete Crypto, Stablecoins and Tokenization dashboards.
- Develop Payments as a distinct category.
- Expand Fintech and Robotics.
- Resolve existing data-loading issues.
- Improve website navigation and chart methodology.

### Phase 3 — Intelligence Collection

- Build the news monitoring agent.
- Build the podcast transcription pipeline.
- Build Substack and newsletter monitoring.
- Build industry report ingestion.
- Produce the first automated daily intelligence briefing.

### Phase 4 — Corporate Intelligence Infrastructure

- Establish the company registry.
- Collect quarterly presentations and regulatory filings.
- Extract company-level financial and operational data.
- Build the earnings transcript and guidance database.
- Construct cross-company and narrative-based datasets.

### Phase 5 — Output Production

- Build the Dataset Production Agent.
- Build the Dashboard Production Agent.
- Build the Article Production Agent.
- Build the Distribution Agent.
- Build the Podcast and Video Production Agents.
- Build the comprehensive Report Production Agent.

### Phase 6 — Research Coordination and Scale

- Develop the Chief Research Agent.
- Connect intelligence and production workflows.
- Build cross-industry research synthesis.
- Introduce editorial approval workflows.
- Expand industry coverage.
- Improve audience distribution and commercial opportunities.

## 17. Success Metrics

Measure success based on outputs and outcomes, rather than the volume of collected information.

Track:

- Number of validated proprietary datasets.
- Number of companies and industry indicators covered.
- Original research articles published.
- Research reports produced.
- Videos and podcasts published.
- Dashboard usage.
- Website traffic and returning visitors.
- Newsletter subscribers.
- Social media engagement.
- Hours of manual research work saved.
- Inbound commercial and professional opportunities.
- Revenue generated from research and media products.

## 18. Instructions for Working on This Project

Act as my technical architect, research infrastructure engineer and development partner.

Before beginning implementation:

1. Inspect the current repository, architecture, files, databases and automated jobs available to you.
2. Identify what has already been built and what remains.
3. Document the proposed architecture and dependencies.
4. Develop a prioritised implementation backlog with measurable acceptance criteria.
5. Identify technical risks, resource requirements and estimated operating costs.
6. Recommend the smallest useful end-to-end workflow we can build first.
7. Preserve existing working functionality.
8. Ask before destructive changes, public publishing, significant infrastructure expenditure or actions that could overwrite existing work.

Maintain a central project roadmap ([ROADMAP.md](ROADMAP.md)) and update it as development progresses.

Do not treat this specification as an instruction to implement the entire platform simultaneously. Build incrementally, validate each component and ensure every new feature contributes towards a functioning research or content production workflow.

The ultimate goal is to transform my existing website and market terminal into a one-person, AI-powered institutional research and media company, where I direct the research agenda, develop original theses and maintain editorial quality while AI agents handle information collection, data processing and content production.
