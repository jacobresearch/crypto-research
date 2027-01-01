"""Shared storage for everything the agents read and what they extract from it.

A document is one source: a podcast episode, report, filing or article. Its
dedupe_key makes sure the same source is never stored twice, even when two feeds
carry it. An item is one thing extracted from a document (a summary, insight,
prediction or statistic), with where it came from (location: a timestamp in
seconds, or a page) and what kind of figure it is (value_type).

Agents move a document through status values: new -> transcribed -> summarised,
or failed after MAX_ATTEMPTS errors.
"""
import hashlib
import re

MAX_ATTEMPTS = 3
# Items found by a backfill (app.backfill) carry metadata.backfill = true. The regular runs
# leave them alone, so new items never wait behind old ones.
IS_BACKFILL = "COALESCE((metadata->>'backfill')::boolean, false)"

SCHEMA_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS documents (
        id BIGSERIAL PRIMARY KEY,
        kind TEXT NOT NULL,
        source TEXT NOT NULL,
        title TEXT NOT NULL,
        url TEXT,
        media_url TEXT,
        published_at TIMESTAMPTZ,
        dedupe_key TEXT NOT NULL UNIQUE,
        categories TEXT[] NOT NULL DEFAULT '{}',
        status TEXT NOT NULL DEFAULT 'new'
            CHECK (status IN ('new', 'transcribed', 'summarised', 'failed', 'skipped')),
        attempts INTEGER NOT NULL DEFAULT 0,
        error TEXT,
        text TEXT,
        summary TEXT,
        metadata JSONB NOT NULL DEFAULT '{}',
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    );
    """,
    "CREATE INDEX IF NOT EXISTS documents_kind_status ON documents (kind, status, published_at DESC);",
    "CREATE INDEX IF NOT EXISTS documents_kind_title ON documents (kind, lower(title));",
    """
    CREATE TABLE IF NOT EXISTS items (
        id BIGSERIAL PRIMARY KEY,
        document_id BIGINT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
        kind TEXT NOT NULL,
        text TEXT NOT NULL,
        quote TEXT,
        location TEXT,
        categories TEXT[] NOT NULL DEFAULT '{}',
        entities JSONB NOT NULL DEFAULT '[]',
        value_type TEXT NOT NULL DEFAULT 'none'
            CHECK (value_type IN ('actual', 'guidance', 'estimate', 'our_forecast', 'prediction', 'none')),
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    );
    """,
    "CREATE INDEX IF NOT EXISTS items_document ON items (document_id);",
]


def ensure_schema(conn) -> None:
    with conn.cursor() as cur:
        for statement in SCHEMA_STATEMENTS:
            cur.execute(statement)
    conn.commit()


def normalise_title(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()


def dedupe_key(kind: str, media_url: str = "", guid: str = "", title: str = "") -> str:
    """The media file's address without its query string, else the guid, else the title."""
    basis = re.sub(r"[?#].*$", "", media_url or "") or guid or normalise_title(title)
    return hashlib.sha256(f"{kind}:{basis}".encode()).hexdigest()
