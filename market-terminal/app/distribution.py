"""The distribution agent (Agent 13 in PROJECT_VISION.md): social drafts for approved pieces.

    python -m app.run app.distribution

For every article or newsletter the user has approved that has no social drafts
yet, Claude Code drafts a LinkedIn post and an X thread from the approved text
alone. Code checks every X post fits in X_LIMIT characters and flags any number
the approved piece does not contain. Each social draft is proposed for the
piece's publishing date (or the next Tuesday or Thursday) and waits in the
terminal's queue: nothing is ever posted automatically, and the user posts
approved drafts themselves.
"""
import json
import sys
from datetime import date, timedelta
from typing import Optional

from app import drafts

X_LIMIT = 280
LINKEDIN_LIMIT = 1300
LINK_PLACEHOLDER = "[link to the piece]"

SYSTEM = f"""You turn an approved research piece into social posts for an independent
cross-sector research analyst. British English. Lead with the single most
interesting finding, stated specifically; no hype, no emojis, no hashtags
beyond two at most on LinkedIn, no engagement bait, no investment advice.

Rules:
- Use only the approved piece. Do not add facts, figures or claims.
- Every number must appear in the piece.
- Where the piece credits a source, keep the credit.
- End with {LINK_PLACEHOLDER} where the link to the piece goes.
- LinkedIn: one post, up to {LINKEDIN_LIMIT} characters, short paragraphs.
- X: a thread of 3 to 6 posts, each up to {X_LIMIT} characters, the first one
  standing on its own."""

SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["linkedin", "x_thread"],
    "properties": {
        "linkedin": {"type": "string"},
        "x_thread": {"type": "array", "minItems": 1, "maxItems": 6, "items": {"type": "string"}},
    },
}


def next_slot(start: date) -> date:
    """The first Tuesday or Thursday on or after `start`."""
    day = start
    while day.weekday() not in (1, 3):
        day += timedelta(days=1)
    return day


def waiting(conn) -> list:
    with conn.cursor() as cur:
        cur.execute("""
            SELECT d.id, d.kind, d.title, d.body, d.scheduled_for FROM drafts d
            WHERE d.kind IN ('article', 'newsletter') AND d.status IN ('approved', 'scheduled')
              AND NOT EXISTS (SELECT 1 FROM drafts c WHERE c.parent_id = d.id)
            ORDER BY d.reviewed_at;
        """)
        return cur.fetchall()


def check(answer: dict, piece: str) -> tuple:
    """(linkedin, x posts, problems): over-long X posts are flagged, not cut."""
    from app.briefing import unsupported_numbers

    linkedin = (answer.get("linkedin") or "").strip()
    posts = [p.strip() for p in answer.get("x_thread", []) if p.strip()]
    problems = []
    if len(linkedin) > LINKEDIN_LIMIT:
        problems.append(f"LinkedIn post is {len(linkedin)} characters (limit {LINKEDIN_LIMIT})")
    for n, post in enumerate(posts, 1):
        if len(post) > X_LIMIT:
            problems.append(f"X post {n} is {len(post)} characters (limit {X_LIMIT})")
    for label, text in [("LinkedIn", linkedin)] + [(f"X post {n}", p) for n, p in enumerate(posts, 1)]:
        missing = unsupported_numbers(text, [piece])
        if missing:
            problems.append(f"{label}: {', '.join(sorted(missing))} not in the approved piece")
    return linkedin, posts, problems


def draft_social(conn, draft_id: int, kind: str, title: str, body: str, scheduled: Optional[date]) -> list:
    from app.llm import call_claude, untrusted

    result = call_claude(f"Approved {kind}: {title}\n\n{untrusted('piece', body)}\n\nReturn the posts as JSON.",
                         SYSTEM, schema=SCHEMA)
    linkedin, posts, problems = check(result.data or {}, body)
    if not linkedin or not posts:
        raise RuntimeError("the model returned no posts")
    day = scheduled or next_slot(date.today() + timedelta(days=1))
    written_by = f"{result.provider} ({result.model})"
    meta = {"flagged": problems, "cost_usd_equivalent": result.cost_usd_equivalent}
    thread = "\n\n---\n\n".join(f"{n}/{len(posts)} {p}" if len(posts) > 1 else p for n, p in enumerate(posts, 1))
    ids = [
        drafts.create(conn, "linkedin_post", f"LinkedIn: {title}", linkedin, [], written_by, parent_id=draft_id,
                      channel="LinkedIn", metadata=meta),
        drafts.create(conn, "x_thread", f"X thread: {title}", thread, [], written_by, parent_id=draft_id,
                      channel="X", metadata=dict(meta, posts=posts)),
    ]
    with conn.cursor() as cur:
        cur.execute("UPDATE drafts SET scheduled_for = %s WHERE id = ANY(%s);", (day, ids))
    conn.commit()
    return ids


def main() -> None:
    from app.ingestion.agentic import connect

    conn = connect()
    made = failed = 0
    try:
        drafts.ensure_schema(conn)
        for draft_id, kind, title, body, scheduled in waiting(conn):
            try:
                ids = draft_social(conn, draft_id, kind, title, body, scheduled)
                made += len(ids)
                print(f"Draft {draft_id} ({title[:60]}): social drafts {', '.join(map(str, ids))}")
            except Exception as exc:  # noqa: BLE001 - one piece must not stop the rest
                conn.rollback()
                failed += 1
                print(f"Warning: social drafts for draft {draft_id} failed: {exc}", file=sys.stderr)
    finally:
        conn.close()
    print(f"Done: {made} social drafts written, {failed} failed.")
    if failed and not made:
        sys.exit(1)


if __name__ == "__main__":
    main()
