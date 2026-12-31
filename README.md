# crypto-research

The data pipelines, market terminal and website behind [jacobjoseph.net](https://jacobjoseph.net):
cross-sector market intelligence on the technologies, companies and economic forces
reshaping global markets, from AI and robotics to payments, tokenization and digital assets.

Start with [PROJECT_VISION.md](PROJECT_VISION.md) for where the project is going and
[ROADMAP.md](ROADMAP.md) for what exists and what comes next.

## Layout

| Folder | What it holds |
|---|---|
| `market-terminal/` | Python importers (`app/ingestion`), signal calculators (`app/signals`), checks (`app/checks`), the FastAPI service (`app/api`) and database migrations. |
| `website/` | The Next.js site. Pages read the market terminal API. |
| `pipeline/` | Local work on the Mac mini (podcasts and transcription). Media, transcripts and secrets stay out of git. |
| `.github/workflows/` | Scheduled imports: daily at 06:00 UTC, plus weekly jobs. |

## Running an import

From `market-terminal/`, run any import, signal or check through the run logger, which
records each run in the `agent_runs` table:

```
python -m app.run app.ingestion.fred
```

Running a module directly (`python -m app.ingestion.fred`) still works, but isn't logged.

Tests:

```
python -m unittest tests.test_run tests.test_freshness   # or any tests.test_* module
```
