"""The news agent (Agent 6 in PROJECT_VISION.md).

    python -m app.run app.news            # fetch, store, score and alert
    python -m app.news --no-score         # fetch and store only

Twice a day on the Mac mini, at 03:00 and 15:00:
1. Reads the feeds in app/config/sources/news.yaml (as the briefing does).
2. Merges stories that share a link or most of their headline words, including
   with stories stored in the last MERGE_HOURS, and stores each new story once
   as a document (kind news_article). Outlets that carried the same story are
   kept in also_reported_by.
3. Scores each new story 1 to 5 for research significance with the local
   Ollama model, with a category and a one-line reason. This triage covers
   every story, so it stays local and costs no Claude usage; Claude
   makes the final choice in the morning briefing.
4. Alerts on stories that are critical: the local model nominates stories it
   scores 5, and Claude Code confirms which are truly critical from their
   headlines alone (a small call). If Claude Code is unavailable, a nominee
   needs at least MIN_OUTLETS_WITHOUT_CLAUDE outlets reporting it. Confirmed
   stories get a macOS notification and a line in pipeline/alerts/<date>.md,
   at most MAX_ALERTS_PER_RUN a run. Email alerts are paused at the user's request.

The briefing reads stored stories since the last briefing, highest score first.
"""
import argparse
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from app import documents
from app.briefing import CATEGORIES_FOR_NEWS, DEFAULT_WINDOW_HOURS, fetch_news, load_feeds, merge_duplicates, similarity, title_words

KIND = "news_article"
MERGE_HOURS = 72
SCORE_BATCH = 30
CRITICAL = 5
MAX_ALERTS_PER_RUN = 3
MAX_NOMINEES = 10
MIN_OUTLETS_WITHOUT_CLAUDE = 2
ALERTS_DIR = Path(__file__).resolve().parents[2] / "pipeline/alerts"

SYSTEM = """You triage news for an independent research analyst covering AI, robotics,
payments, fintech, tokenization, crypto, stablecoins and macro (and, less
closely, cybersecurity, quantum computing, space, biotech and energy).

Score each story for research significance:
5 = critical: a development the analyst must know about today (a major
    regulatory decision, a large acquisition, a market-moving failure or hack,
    a central bank surprise, a step change from a leading company).
4 = important: material news for an industry's economics or competition.
3 = relevant: worth a line in the daily briefing.
2 = minor: routine company news, small funding rounds, product updates.
1 = noise: opinion, price chatter, listicles, promotions, off-topic.
Never score 5 for: daily price moves or fund flows, analysis or opinion pieces,
year-in-review articles, forecasts and price predictions, interviews, or
security incidents without wide financial impact. Those are 3 at most.
Be strict: most stories are 1 to 3, and a 5 should be rare.
Base the score only on the headline and summary given. Write the reason in
British English, one short sentence."""

SCORE_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["items"],
    "properties": {
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["id", "score", "category", "why"],
                "properties": {
                    "id": {"type": "string"},
                    "score": {"type": "integer", "minimum": 1, "maximum": 5},
                    "category": {"type": "string", "enum": CATEGORIES_FOR_NEWS},
                    "why": {"type": "string"},
                },
            },
        }
    },
}


# --- Storing -------------------------------------------------------------------

def recent_titles(conn, now: datetime) -> list:
    """(id, title words, also_reported_by, source) of stories stored in the last MERGE_HOURS."""
    with conn.cursor() as cur:
        cur.execute("""
            SELECT id, title, source, metadata->'also_reported_by' FROM documents
            WHERE kind = %s AND published_at > %s;
        """, (KIND, now - timedelta(hours=MERGE_HOURS)))
        return [(i, title_words(t), list(also or []), s) for i, t, s, also in cur.fetchall()]


def store(conn, items: list, now: datetime) -> list:
    """Stores new stories; adds outlets to stories already stored. Returns the new rows' ids."""
    known = recent_titles(conn, now)
    new_ids = []
    with conn.cursor() as cur:
        for item in items:
            words = title_words(item["title"])
            match = next((k for k in known if similarity(k[1], words) >= 0.5), None)
            outlets = [item["source"]] + item.get("also_reported_by", [])
            if match:
                also = match[2]
                added = [o for o in outlets if o != match[3] and o not in also]
                if added:
                    also += added
                    cur.execute("UPDATE documents SET metadata = jsonb_set(metadata, '{also_reported_by}', %s), "
                                "updated_at = NOW() WHERE id = %s;", (json.dumps(also), match[0]))
                continue
            cur.execute("""
                INSERT INTO documents (kind, source, title, url, published_at, dedupe_key, categories, summary, metadata)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (dedupe_key) DO NOTHING RETURNING id;
            """, (KIND, item["source"], item["title"], item["link"], item["published"],
                  documents.dedupe_key(KIND, item["link"]), [item["category"]], item["summary"],
                  json.dumps({"also_reported_by": item.get("also_reported_by", [])})))
            row = cur.fetchone()
            if row:
                new_ids.append(row[0])
                known.append((row[0], words, list(item.get("also_reported_by", [])), item["source"]))
    conn.commit()
    return new_ids


# --- Scoring -------------------------------------------------------------------

def unscored(conn, limit: int = 300) -> list:
    with conn.cursor() as cur:
        cur.execute("""
            SELECT id, source, title, summary, categories, metadata->'also_reported_by'
            FROM documents WHERE kind = %s AND status = 'new' AND attempts < %s
            ORDER BY published_at DESC LIMIT %s;
        """, (KIND, documents.MAX_ATTEMPTS, limit))
        return [dict(zip(("id", "source", "title", "summary", "categories", "also"), row)) for row in cur.fetchall()]


def score_prompt(batch: list) -> str:
    from app.llm import untrusted

    lines = ["Score these stories. Return one entry per story, using its ID.", ""]
    for n, item in enumerate(batch, 1):
        others = f" Also reported by: {', '.join(item['also'])}." if item["also"] else ""
        lines.append(f"[s{n}] {item['source']} ({', '.join(item['categories'])}).{others}")
        lines.append(untrusted(f"s{n}", f"{item['title']}\n{item['summary'] or ''}"))
    return "\n".join(lines)


def apply_scores(batch: list, answer: dict) -> list:
    """(document id, score, category, why) for each story the model scored, ignoring unknown IDs."""
    by_id = {f"s{n}": item for n, item in enumerate(batch, 1)}
    scored = {}
    for entry in answer.get("items", []):
        item = by_id.get(entry.get("id"))
        score = entry.get("score")
        if item and isinstance(score, int) and 1 <= score <= 5 and item["id"] not in scored:
            category = entry.get("category") if entry.get("category") in CATEGORIES_FOR_NEWS else item["categories"][0]
            scored[item["id"]] = (item["id"], score, category, (entry.get("why") or "")[:300])
    return list(scored.values())


def score(conn) -> tuple:
    """Scores waiting stories with the local model. Returns (scored, critical rows)."""
    from app.llm import OLLAMA_MODEL, call_ollama

    waiting = unscored(conn)
    done, critical = 0, []
    for start in range(0, len(waiting), SCORE_BATCH):
        batch = waiting[start:start + SCORE_BATCH]
        try:
            result = call_ollama(score_prompt(batch), SYSTEM, schema=SCORE_SCHEMA)
        except Exception as exc:  # noqa: BLE001 - leave the batch for the next run
            with conn.cursor() as cur:
                cur.execute("UPDATE documents SET attempts = attempts + 1, error = %s WHERE id = ANY(%s);",
                            (str(exc)[:500], [b["id"] for b in batch]))
            conn.commit()
            print(f"Warning: scoring failed for {len(batch)} stories: {exc}", file=sys.stderr)
            continue
        with conn.cursor() as cur:
            for doc_id, value, category, why in apply_scores(batch, result.data or {}):
                cur.execute("""
                    UPDATE documents SET status = 'summarised', updated_at = NOW(),
                        metadata = metadata || %s WHERE id = %s;
                """, (json.dumps({"score": value, "score_category": category, "why": why, "scored_by": OLLAMA_MODEL}), doc_id))
                done += 1
                if value >= CRITICAL:
                    critical.append(doc_id)
        conn.commit()
    return done, critical


# --- Confirming critical stories -----------------------------------------------

CONFIRM_SYSTEM = """You decide which news stories justify interrupting an independent research
analyst (AI, robotics, payments, fintech, tokenization, crypto, stablecoins,
macro) with an immediate alert. Only a development that changes an industry's
economics, regulation or competitive position today qualifies: a major
regulatory or central bank decision, a large acquisition, a systemic failure
or hack, or a step change from a leading company. Analysis, forecasts,
retrospectives, routine flows and price moves never qualify. Most days none do."""

CONFIRM_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["critical"],
    "properties": {"critical": {"type": "array", "items": {"type": "string"},
                                "description": "IDs of the stories that justify an alert; often empty."}},
}


def nominees(conn, doc_ids: list) -> list:
    with conn.cursor() as cur:
        cur.execute("""
            SELECT id, source, title, metadata->'also_reported_by' FROM documents
            WHERE id = ANY(%s) AND NOT (metadata ? 'alerted_at') AND NOT (metadata ? 'alert_checked')
            ORDER BY published_at DESC LIMIT %s;
        """, (doc_ids, MAX_NOMINEES))
        return [dict(zip(("id", "source", "title", "also"), row)) for row in cur.fetchall()]


def confirm(conn, candidates: list) -> list:
    """The ids Claude Code confirms as critical; without Claude, those carried by enough outlets."""
    from app.llm import call_trusted, untrusted

    if not candidates:
        return []
    prompt = ["Which of these stories, if any, justify an immediate alert? Return their IDs.", ""]
    for n, c in enumerate(candidates, 1):
        prompt.append(f"[c{n}] {c['source']}" + (f", also {', '.join(c['also'])}" if c["also"] else ""))
        prompt.append(untrusted(f"c{n}", c["title"]))
    try:
        answer = call_trusted("\n".join(prompt), CONFIRM_SYSTEM, schema=CONFIRM_SCHEMA, public=True).data or {}
        chosen = {f"c{n}": c["id"] for n, c in enumerate(candidates, 1)}
        confirmed = [chosen[i] for i in answer.get("critical", []) if i in chosen]
        how = "claude"
    except Exception as exc:  # noqa: BLE001
        print(f"Warning: Claude Code could not confirm alerts ({exc}); using the outlet rule.", file=sys.stderr)
        confirmed = [c["id"] for c in candidates if 1 + len(c["also"] or []) >= MIN_OUTLETS_WITHOUT_CLAUDE]
        how = "outlets"
    with conn.cursor() as cur:
        for c in candidates:
            cur.execute("UPDATE documents SET metadata = metadata || %s WHERE id = %s;",
                        (json.dumps({"alert_checked": how, "alert_confirmed": c["id"] in confirmed}), c["id"]))
    conn.commit()
    return confirmed


# --- Alerts ----------------------------------------------------------------------

def notify(title: str, message: str) -> None:
    """A macOS notification. Text is passed as arguments, never built into the script."""
    script = ('on run argv\n'
              'display notification (item 2 of argv) with title (item 1 of argv) sound name "Glass"\n'
              'end run')
    subprocess.run(["/usr/bin/osascript", "-e", script, title[:120], message[:240]],
                   capture_output=True, timeout=20, check=False)


def alert(conn, doc_ids: list, now: datetime) -> int:
    if not doc_ids:
        return 0
    with conn.cursor() as cur:
        cur.execute("""
            SELECT id, source, title, url, metadata->>'why' FROM documents
            WHERE id = ANY(%s) AND NOT (metadata ? 'alerted_at')
            ORDER BY published_at DESC LIMIT %s;
        """, (doc_ids, MAX_ALERTS_PER_RUN))
        rows = cur.fetchall()
        ALERTS_DIR.mkdir(parents=True, exist_ok=True)
        log = ALERTS_DIR / f"{now.astimezone():%Y-%m-%d}.md"
        with open(log, "a") as out:
            for doc_id, source, title, url, why in rows:
                out.write(f"- {now.astimezone():%H:%M} **{title}** ({source}): {why} {url}\n")
                notify(f"Priority: {source}", f"{title} — {why}")
                cur.execute("UPDATE documents SET metadata = metadata || %s WHERE id = %s;",
                            (json.dumps({"alerted_at": now.isoformat()}), doc_id))
    conn.commit()
    return len(rows)


# --- The run ---------------------------------------------------------------------

def main(argv: Optional[list] = None) -> None:
    from app.ingestion.agentic import connect

    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--no-score", action="store_true")
    args = parser.parse_args(argv)

    now = datetime.now(timezone.utc)
    conn = connect()
    try:
        documents.ensure_schema(conn)
        raw, failures = fetch_news(load_feeds(), now - timedelta(hours=DEFAULT_WINDOW_HOURS), now)
        new_ids = store(conn, merge_duplicates(raw), now)
        print(f"Fetched {len(raw)} stories; {len(new_ids)} new.")
        for failure in failures:
            print(f"Warning: feed failed: {failure['feed']}: {failure['error']}", file=sys.stderr)
        if args.no_score:
            return
        scored, critical = score(conn)
        candidates = nominees(conn, critical)
        confirmed = confirm(conn, candidates)
        sent = alert(conn, confirmed, now)
        print(f"Scored {scored} stories; {len(candidates)} nominated as critical, {len(confirmed)} confirmed; {sent} alerts sent.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
