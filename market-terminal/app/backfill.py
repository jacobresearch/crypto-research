"""The backfill: podcasts, newsletter posts and reports from before the agents started.

    python -m app.run app.backfill                 # find older items, then work through them
    python -m app.backfill --days 90 --minutes 240 # how far back, and how long this run may take
    python -m app.backfill --status                # how far each source has got

Each run, at night on the Mac (net.jacobjoseph.backfill, 22:00):
1. Looks back DAYS days: every podcast feed (which usually carries the whole back
   catalogue), every newsletter feed plus each Substack's archive of free posts (paid
   posts are skipped), and every report publisher's feed. What it finds is stored
   marked as backfill, so the regular runs never make new items wait behind old ones.
   Items already stored are skipped, so running again costs little.
2. Works through the backfill queue newest first, each kind in its share of the run
   (SHARES: reports, then newsletter posts, then podcast episodes, which need Whisper
   too), so podcasts start on the first night rather than after every post is done.
   Time a kind doesn't need passes to the next.
3. Summaries come from Claude Code, or Codex when Claude is out of usage, never the
   local model. When both are out, the run stops and the rest waits for the next night
   (an item is not marked as failed for it).

Everything goes through the same checks as the regular runs, and the same public
summary points reach the website and the Terminal.
"""
import argparse
import sys
import time
from datetime import datetime, timedelta, timezone
from typing import Callable

from app import documents

DAYS = 90
RUN_MINUTES = 240
KINDS = {"report": "Reports", "newsletter_post": "Newsletter posts", "podcast_episode": "Podcast episodes"}
SHARES = {"report": 0.15, "newsletter_post": 0.35, "podcast_episode": 0.50}


class OutOfModels(RuntimeError):
    """Neither Claude Code nor Codex can answer now."""


def models_out(exc: Exception) -> bool:
    """True when an error means no trusted model could answer, rather than a problem with the item."""
    from app.llm import LLMUnavailable
    from app.podcasts import ClaudeUnavailable
    text = str(exc)
    return isinstance(exc, (ClaudeUnavailable, LLMUnavailable)) or ("Claude Code failed" in text and "Codex failed" in text)


def discover_all(conn, since: datetime) -> dict:
    from app import newsletters, podcasts, reports

    shows = podcasts.load_shows()
    found = {
        "podcast_episode": podcasts.discover(conn, shows, since, backfill=True),
        "newsletter_post": newsletters.discover(conn, newsletters.load_newsletters(), since, backfill=True),
        "report": reports.discover(conn, reports.load_publishers(), since, backfill=True),
    }
    # Screening is local and cheap: score every new report and episode, so only relevant ones are read.
    for _ in range(50):
        if not reports.screen(conn)[0]:
            break
    scored, kept = podcasts.screen_all(conn, shows)
    print(f"Screening, podcast episodes: {kept} of {scored} relevant enough to transcribe.")
    return found


def work_through(conn, kind: str, items: list, handle: Callable, deadline: float) -> tuple:
    """Processes items until the deadline. Returns (done, failed). Raises OutOfModels."""
    from app.podcasts import record_failure

    done = failed = 0
    for doc in items:
        if time.monotonic() > deadline:
            break
        try:
            print(f"[{KINDS[kind]}] {doc['source']}: {doc['title'][:70]} — {handle(doc)}")
            done += 1
        except Exception as exc:  # noqa: BLE001 - one bad item must not stop the rest
            conn.rollback()
            if models_out(exc):
                raise OutOfModels(str(exc)) from exc
            record_failure(conn, doc["id"], str(exc))
            failed += 1
            print(f"Warning: {doc['title'][:70]} failed: {exc}", file=sys.stderr)
    return done, failed


def run(conn, days: int, minutes: int) -> dict:
    from app import newsletters, podcasts, reports

    deadline = time.monotonic() + minutes * 60
    since = datetime.now(timezone.utc) - timedelta(days=days)
    found = discover_all(conn, since)
    for kind, result in found.items():
        print(f"Discovery, {KINDS[kind].lower()}: {result['added']} older items stored.")

    queues = [
        ("report", lambda: reports.relevant_waiting(conn, 500, backfill=True), lambda d: reports.process(conn, d)),
        ("newsletter_post",
         lambda: newsletters.select(conn, f"status = 'new' AND attempts < %s AND {documents.IS_BACKFILL}",
                                    (documents.MAX_ATTEMPTS,), 2000),
         lambda d: newsletters.summarise_and_store(conn, d, allow_fallback=False)[0]),
        ("podcast_episode", lambda: podcasts.waiting(conn, 2000, backfill=True),
         lambda d: podcasts.process(conn, d, allow_fallback=False)[0]),
    ]
    totals = {}
    budget = max(0.0, deadline - time.monotonic())  # what discovery left
    share_end = time.monotonic()
    try:
        for kind, items, handle in queues:
            # Each kind's share ends at a fixed point; time an earlier kind didn't use passes on.
            share_end = min(deadline, share_end + budget * SHARES[kind])
            totals[kind] = work_through(conn, kind, items(), handle, share_end)
            share_end = max(share_end, time.monotonic())
            if time.monotonic() > deadline:
                print("Time budget used; the rest waits for the next run.")
                break
    except OutOfModels as exc:
        print(f"Claude Code and Codex are both out of usage ({exc}); the rest waits for the next run.")
    return totals


def status(conn, days: int = DAYS) -> list:
    """Per kind: backfill items done and waiting, and the oldest summarised so far."""
    from app.reports import RELEVANT
    with conn.cursor() as cur:
        cur.execute(f"""
            SELECT kind,
                   COUNT(*) FILTER (WHERE status = 'summarised'),
                   COUNT(*) FILTER (WHERE status IN ('new', 'transcribed') AND attempts < %s
                                    AND (kind <> 'report' OR (metadata->>'relevance')::int >= %s)),
                   COUNT(*) FILTER (WHERE status = 'failed' OR attempts >= %s),
                   MIN(published_at) FILTER (WHERE status = 'summarised')
            FROM documents WHERE {documents.IS_BACKFILL} AND kind = ANY(%s)
            GROUP BY kind;
        """, (documents.MAX_ATTEMPTS, RELEVANT, documents.MAX_ATTEMPTS, list(KINDS)))
        rows = {r[0]: r[1:] for r in cur.fetchall()}
    return [{"kind": k, "name": name, "summarised": rows.get(k, (0, 0, 0, None))[0], "waiting": rows.get(k, (0, 0, 0, None))[1],
             "failed": rows.get(k, (0, 0, 0, None))[2], "reached": rows.get(k, (0, 0, 0, None))[3]} for k, name in KINDS.items()]


PACE_DAYS = 7


def pace(done_recent: int, added_recent: int, waiting: int, today, days: int = PACE_DAYS) -> dict:
    """Items finished per day over the last week, net of new ones found, and when the queue empties
    at that pace. eta is None when nothing waits; "not shrinking" when new items arrive as fast."""
    from math import ceil
    per_day = done_recent / days
    net = (done_recent - added_recent) / days
    if waiting == 0:
        eta, note = None, "done"
    elif net <= 0:
        eta, note = None, "not shrinking at the current pace" if per_day else "no progress this week"
    else:
        eta = today + timedelta(days=ceil(waiting / net))
        note = ""
    return {"per_day": round(per_day, 1), "net_per_day": round(net, 1), "eta": eta, "note": note}


def progress(conn, now=None) -> list:
    """The backfill monitor for the terminal's Health page: per kind, what's done (in total, in the
    last 24 hours and the last week), what's waiting, and the estimated finish at the week's pace.
    House views have their own catch-up queue (app.house_views), shown alongside."""
    from app.house_views import KIND as HOUSE_VIEW, LOOKBACK_DAYS
    now = now or datetime.now(timezone.utc)
    day, week = now - timedelta(days=1), now - timedelta(days=PACE_DAYS)
    rows = []
    for row in status(conn):
        with conn.cursor() as cur:
            cur.execute(f"""SELECT COUNT(*) FILTER (WHERE status = 'summarised' AND updated_at > %s),
                                   COUNT(*) FILTER (WHERE status = 'summarised' AND updated_at > %s),
                                   COUNT(*) FILTER (WHERE created_at > %s)
                            FROM documents WHERE {documents.IS_BACKFILL} AND kind = %s;""", (day, week, week, row["kind"]))
            last_day, last_week, added = cur.fetchone()
        rows.append({**row, "last_day": last_day, "last_week": last_week, "added_week": added,
                     **pace(last_week, added, row["waiting"], now.date())})
    with conn.cursor() as cur:
        cur.execute("""SELECT COUNT(*) FILTER (WHERE status = 'summarised'),
                              COUNT(*) FILTER (WHERE status = 'new' AND metadata ? 'reviewed' AND attempts < %s AND published_at > %s),
                              COUNT(*) FILTER (WHERE status = 'failed' OR attempts >= %s),
                              MIN(published_at) FILTER (WHERE status = 'summarised'),
                              COUNT(*) FILTER (WHERE status = 'summarised' AND updated_at > %s),
                              COUNT(*) FILTER (WHERE status = 'summarised' AND updated_at > %s),
                              COUNT(*) FILTER (WHERE created_at > %s AND metadata ? 'reviewed' AND status <> 'skipped')
                       FROM documents WHERE kind = %s;""",
                    (documents.MAX_ATTEMPTS, now - timedelta(days=LOOKBACK_DAYS + 7), documents.MAX_ATTEMPTS, day, week, week, HOUSE_VIEW))
        s_, w, f, reached, last_day, last_week, added = cur.fetchone()
    rows.append({"kind": HOUSE_VIEW, "name": "House views", "summarised": s_, "waiting": w, "failed": f, "reached": reached,
                 "last_day": last_day, "last_week": last_week, "added_week": added, **pace(last_week, added, w, now.date())})
    return rows


def main(argv=None) -> None:
    from app.ingestion.agentic import connect

    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--days", type=int, default=DAYS)
    parser.add_argument("--minutes", type=int, default=RUN_MINUTES)
    parser.add_argument("--status", action="store_true")
    args = parser.parse_args(argv)
    conn = connect()
    try:
        documents.ensure_schema(conn)
        if not args.status:
            totals = run(conn, args.days, args.minutes)
            print("Done: " + ", ".join(f"{KINDS[k].lower()} {d} summarised, {f} failed" for k, (d, f) in totals.items()))
        for row in progress(conn):
            reached = f", back to {row['reached']:%d %b %Y}" if row["reached"] else ""
            finish = f"finish around {row['eta']:%d %b %Y}" if row["eta"] else row["note"]
            print(f"{row['name']}: {row['summarised']} summarised ({row['last_day']} in 24h, {row['per_day']}/day this week), "
                  f"{row['waiting']} waiting, {row['failed']} failed{reached}; {finish}.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
