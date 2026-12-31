"""Drafts: everything the output agents write, waiting for the user's decision.

Nothing an agent writes reaches the website or social media until the user
approves it in the private terminal (app.terminal). A draft moves:

    draft -> approved -> scheduled -> published      (or rejected at review)

Each draft keeps the sources it was written from (sources: [{"id", "title",
"url"}]) so every claim can be traced, the model that wrote it, and for social
posts the draft they were derived from (parent_id).
"""
import json
from typing import Optional

KINDS = ("article", "newsletter", "chart_idea", "linkedin_post", "x_thread")
STATUSES = ("draft", "approved", "rejected", "scheduled", "published")

SCHEMA_STATEMENTS = [
    f"""
    CREATE TABLE IF NOT EXISTS drafts (
        id BIGSERIAL PRIMARY KEY,
        kind TEXT NOT NULL CHECK (kind IN ({", ".join(f"'{k}'" for k in KINDS)})),
        title TEXT NOT NULL,
        body TEXT NOT NULL,
        sources JSONB NOT NULL DEFAULT '[]',
        status TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ({", ".join(f"'{s}'" for s in STATUSES)})),
        channel TEXT,
        scheduled_for DATE,
        parent_id BIGINT REFERENCES drafts(id) ON DELETE SET NULL,
        written_by TEXT,
        review_note TEXT,
        metadata JSONB NOT NULL DEFAULT '{{}}',
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        reviewed_at TIMESTAMPTZ
    );
    """,
    "CREATE INDEX IF NOT EXISTS drafts_status ON drafts (status, created_at DESC);",
]


def ensure_schema(conn) -> None:
    with conn.cursor() as cur:
        for statement in SCHEMA_STATEMENTS:
            cur.execute(statement)
    conn.commit()


def create(conn, kind: str, title: str, body: str, sources: list, written_by: str,
           parent_id: Optional[int] = None, channel: Optional[str] = None, metadata: Optional[dict] = None) -> int:
    if kind not in KINDS:
        raise ValueError(f"unknown draft kind {kind!r}")
    with conn.cursor() as cur:
        cur.execute("""
            INSERT INTO drafts (kind, title, body, sources, written_by, parent_id, channel, metadata)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING id;
        """, (kind, title, body, json.dumps(sources), written_by, parent_id, channel, json.dumps(metadata or {})))
        draft_id = cur.fetchone()[0]
    conn.commit()
    return draft_id


def set_status(conn, draft_id: int, status: str, note: Optional[str] = None, scheduled_for=None) -> None:
    if status not in STATUSES:
        raise ValueError(f"unknown status {status!r}")
    with conn.cursor() as cur:
        cur.execute("""
            UPDATE drafts SET status = %s, review_note = COALESCE(%s, review_note),
                scheduled_for = COALESCE(%s, scheduled_for), updated_at = NOW(),
                reviewed_at = CASE WHEN %s IN ('approved', 'rejected') THEN NOW() ELSE reviewed_at END
            WHERE id = %s;
        """, (status, note, scheduled_for, status, draft_id))
    conn.commit()


def update_body(conn, draft_id: int, title: str, body: str) -> None:
    with conn.cursor() as cur:
        cur.execute("UPDATE drafts SET title = %s, body = %s, updated_at = NOW(), "
                    "metadata = metadata || '{\"edited_by_user\": true}' WHERE id = %s;", (title, body, draft_id))
    conn.commit()
