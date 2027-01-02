"""The morning readiness check: is everything the day depends on in place?

Shown at the top of the terminal's Briefing and Health pages, worked out when the page opens,
so it always reflects the latest state. Each check is ok, warn or fail with a short detail:

- news: stories stored in the last 12 hours
- failed jobs: latest run of each agent in the last 26 hours (the briefing's own health check)
- data freshness: signals that have stopped updating
- models: Codex and Gemini calls left today under their daily caps
- briefing: today's private briefing, and the website version
- audio: today's private and public audio briefs
- library export: written today
- reviews: drafts waiting for approval, and deck figures in the data review queue
"""
import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent


def check(name: str, status: str, detail: str, href: str = "") -> dict:
    return {"name": name, "status": status, "detail": detail, "href": href}


def run_checks(conn, today: date = None) -> list:
    from app import llm
    from app.briefing import load_health
    today = today or date.today()
    out = []
    with conn.cursor() as cur:
        cur.execute("SELECT count(*), max(created_at) FROM documents WHERE kind = 'news_article' AND created_at > NOW() - INTERVAL '12 hours';")
        n, latest = cur.fetchone()
        out.append(check("News", "ok" if n else "fail", f"{n} stories in the last 12 hours" if n else "no stories stored in 12 hours"))
        cur.execute("SELECT briefing_date FROM briefings ORDER BY briefing_date DESC LIMIT 1;")
        row = cur.fetchone()
        cur.execute("SELECT count(*) FROM drafts WHERE status = 'draft';")
        drafts_waiting = cur.fetchone()[0]
    health = load_health(conn)
    failed = health["failed_runs"]
    out.append(check("Jobs", "ok" if not failed else "warn",
                     "all latest runs succeeded" if not failed else f"{len(failed)} failed: " + ", ".join(f["agent"] for f in failed[:4]),
                     "/health"))
    stopped = health["stopped_signals"]
    out.append(check("Data", "ok" if not stopped else "warn",
                     f"{health['current_signals']} signals current" + (f"; {len(stopped)} stopped updating" if stopped else ""), "/health"))
    codex_left = max(0, llm.CODEX_DAILY_CALL_CAP - llm._codex_calls_today())
    gemini_left = max(0, llm.GEMINI_DAILY_CALL_CAP - llm._calls_today(llm.GEMINI_USAGE_FILE))
    out.append(check("Models", "ok" if codex_left and gemini_left else "warn",
                     f"Codex {codex_left} and Gemini {gemini_left} calls left today"))
    briefed = row and row[0] == today
    public = (REPO / f"website/content/briefings/{today.isoformat()}.json").exists()
    out.append(check("Briefing", "ok" if briefed and public else ("warn" if briefed else "fail"),
                     ("written" if briefed else "not written yet") + ("; on the website" if public else "; not on the website yet"), "/"))
    private_audio = (REPO / f"pipeline/audio_out/briefs/{today.isoformat()}.mp3").exists()
    public_audio = (REPO / f"website/public/audio/briefings/{today.isoformat()}.mp3").exists()
    out.append(check("Audio", "ok" if private_audio and public_audio else "warn",
                     f"private {'ready' if private_audio else 'missing'}, website {'ready' if public_audio else 'missing'}"))
    meta = ROOT / "data/library/meta.json"
    written = None
    if meta.exists():
        try:
            written = datetime.fromisoformat(json.loads(meta.read_text())["written"])
        except (ValueError, KeyError):
            written = None
    fresh = written and written > datetime.now(timezone.utc) - timedelta(hours=26)
    out.append(check("Library export", "ok" if fresh else "warn",
                     f"written {written:%d %b %H:%M} UTC" if written else "not written yet"))
    exceptions = 0
    try:
        from app import data_ops, decks
        from app.ingestion.agentic import latest_metadata
        view = data_ops.build(latest_metadata(conn, "company_deck_metrics"), latest_metadata(conn, "company_sec_financials"),
                              decks.load_config(), decks.DECKS_DIR)
        exceptions = len(view["exceptions"])
    except Exception:  # noqa: BLE001 - the rest of the check still shows
        pass
    out.append(check("Reviews", "ok" if not (drafts_waiting or exceptions) else "warn",
                     f"{drafts_waiting} drafts waiting; {exceptions} deck figures to check", "/queue"))
    return out


def summary(checks: list) -> str:
    bad = [c for c in checks if c["status"] != "ok"]
    if not bad:
        return "Everything is ready."
    fails = [c["name"] for c in bad if c["status"] == "fail"]
    return (f"Not ready: {', '.join(fails)}." if fails else "Ready, with things to look at: " + ", ".join(c["name"] for c in bad) + ".")
