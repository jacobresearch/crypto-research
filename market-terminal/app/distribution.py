"""The distribution agent (Agent 13 in PROJECT_VISION.md): Substack and X drafts for approved pieces.

    python -m app.run app.distribution

For every article or newsletter the user has approved that has no drafts yet:
- a Substack article, built by code from the approved piece word for word
  (title, subtitle, body and sources, and a line saying where it was first
  published). No model rewrites it, so it can contain nothing the user did not
  approve;
- an X thread, drafted by Claude Code from the approved text alone. Code checks
  every post fits in X_LIMIT characters and flags any number the approved piece
  does not contain.

Both wait in the terminal's queue and need the user's own approval. NOTHING IS
EVER POSTED BY THIS SYSTEM: there is no connection to Substack or X. Once a
draft is approved, the terminal shows it ready to copy, and the user posts it
themselves and marks it published.
"""
import sys
from datetime import date, timedelta
from typing import Optional

from app import drafts

X_LIMIT = 280
LINK_PLACEHOLDER = "[link to the piece]"
SITE = "https://www.jacobjoseph.net"

SYSTEM = f"""You turn an approved research piece into an X thread for an independent
cross-sector research analyst. British English. Lead with the single most
interesting finding, stated specifically; no hype, no emojis, no hashtags, no
engagement bait, no investment advice.

Rules:
- Use only the approved piece. Do not add facts, figures or claims.
- Every number must appear in the piece.
- Where the piece credits a source, keep the credit.
- End the last post with {LINK_PLACEHOLDER} where the link to the piece goes.
- A thread of 3 to 6 posts, each up to {X_LIMIT} characters, the first one
  standing on its own."""

SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["x_thread"],
    "properties": {"x_thread": {"type": "array", "minItems": 1, "maxItems": 6, "items": {"type": "string"}}},
}


def substack_version(title: str, body: str, slug: Optional[str]) -> str:
    """The approved piece as a Substack article, word for word, with where it was first published."""
    where = f"[jacobjoseph.net]({SITE}/research/{slug})" if slug else "jacobjoseph.net"
    return f"{body.rstrip()}\n\n---\n\n*First published on {where}.*"


def next_slot(start: date) -> date:
    """The first Tuesday or Thursday on or after `start`."""
    day = start
    while day.weekday() not in (1, 3):
        day += timedelta(days=1)
    return day


def waiting(conn) -> list:
    with conn.cursor() as cur:
        cur.execute("""
            SELECT d.id, d.kind, d.title, d.body, d.scheduled_for, d.metadata->>'slug' FROM drafts d
            WHERE d.kind IN ('article', 'newsletter', 'report') AND d.status IN ('approved', 'scheduled')
              AND NOT EXISTS (SELECT 1 FROM drafts c WHERE c.parent_id = d.id)
            ORDER BY d.reviewed_at;
        """)
        return cur.fetchall()


def check(answer: dict, piece: str) -> tuple:
    """(x posts, problems): over-long posts and new numbers are flagged, not cut."""
    from app.briefing import unsupported_numbers

    posts = [p.strip() for p in answer.get("x_thread", []) if p.strip()]
    problems = []
    for n, post in enumerate(posts, 1):
        if len(post) > X_LIMIT:
            problems.append(f"X post {n} is {len(post)} characters (limit {X_LIMIT})")
        missing = unsupported_numbers(post, [piece])
        if missing:
            problems.append(f"X post {n}: {', '.join(sorted(missing))} not in the approved piece")
    return posts, problems


def draft_social(conn, draft_id: int, kind: str, title: str, body: str, scheduled: Optional[date],
                 slug: Optional[str] = None) -> list:
    from app.llm import call_trusted, untrusted

    day = scheduled or next_slot(date.today() + timedelta(days=1))
    substack_id = drafts.create(conn, "substack_post", title, substack_version(title, body, slug), [], "code (approved text, unchanged)",
                                parent_id=draft_id, channel="Substack", metadata={"flagged": [], "verbatim_of": draft_id})
    result = call_trusted(f"Approved {kind}: {title}\n\n{untrusted('piece', body)}\n\nReturn the thread as JSON.", SYSTEM, schema=SCHEMA)
    posts, problems = check(result.data or {}, body)
    if not posts:
        raise RuntimeError("the model returned no posts")
    thread = "\n\n---\n\n".join(f"{n}/{len(posts)} {p}" if len(posts) > 1 else p for n, p in enumerate(posts, 1))
    x_id = drafts.create(conn, "x_thread", f"X thread: {title}", thread, [], f"{result.provider} ({result.model})",
                         parent_id=draft_id, channel="X",
                         metadata={"flagged": problems, "posts": posts, "cost_usd_equivalent": result.cost_usd_equivalent})
    with conn.cursor() as cur:
        cur.execute("UPDATE drafts SET scheduled_for = %s WHERE id = ANY(%s);", (day, [substack_id, x_id]))
    conn.commit()
    made = [substack_id, x_id]
    if kind == "article":
        from app.production import draft_video
        made.append(draft_video(conn, draft_id))  # a script for review; nothing is filmed or posted
    return made


def main() -> None:
    from app.ingestion.agentic import connect

    conn = connect()
    made = failed = 0
    try:
        drafts.ensure_schema(conn)
        for draft_id, kind, title, body, scheduled, slug in waiting(conn):
            try:
                ids = draft_social(conn, draft_id, kind, title, body, scheduled, slug)
                made += len(ids)
                print(f"Draft {draft_id} ({title[:60]}): social drafts {', '.join(map(str, ids))}")
            except Exception as exc:  # noqa: BLE001 - one piece must not stop the rest
                conn.rollback()
                failed += 1
                print(f"Warning: social drafts for draft {draft_id} failed: {exc}", file=sys.stderr)
    finally:
        conn.close()
    print(f"Done: {made} Substack and X drafts written for review, {failed} failed. Nothing was posted.")
    if failed and not made:
        sys.exit(1)


if __name__ == "__main__":
    main()
