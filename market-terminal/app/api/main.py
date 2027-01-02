import os
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path
from typing import List, Optional

import psycopg2
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

ENV_PATH = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(ENV_PATH)

DATABASE_URL = os.environ["DATABASE_URL"]

app = FastAPI(title="Market Terminal API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://www.jacobjoseph.net",
        "https://jacobjoseph.net",
        "http://localhost:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@contextmanager
def get_db_connection():
    conn = psycopg2.connect(DATABASE_URL)
    try:
        yield conn
    finally:
        conn.close()


class SignalPoint(BaseModel):
    signal_name: str
    date: date
    value: Optional[float] = None
    metadata: dict = Field(default_factory=dict)


def signal_exists(conn, signal_name: str) -> bool:
    with conn.cursor() as cur:
        cur.execute("SELECT 1 FROM signals WHERE signal_name = %s LIMIT 1;", (signal_name,))
        return cur.fetchone() is not None


@app.get("/health")
def health():
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1;")
                cur.fetchone()
    except psycopg2.OperationalError as exc:
        raise HTTPException(status_code=503, detail=f"database unavailable: {exc}")
    return {"status": "ok"}


@app.get("/signals/latest", response_model=List[SignalPoint])
def latest_signals():
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT DISTINCT ON (signal_name) signal_name, date, value, metadata
                FROM signals
                ORDER BY signal_name, date DESC;
            """)
            rows = cur.fetchall()

    return [
        SignalPoint(signal_name=signal_name, date=date_, value=value, metadata=metadata or {})
        for signal_name, date_, value, metadata in rows
    ]


@app.get("/signals/{signal_name}", response_model=List[SignalPoint])
def signal_series(
    signal_name: str,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
):
    with get_db_connection() as conn:
        if not signal_exists(conn, signal_name):
            raise HTTPException(status_code=404, detail=f"signal_name '{signal_name}' not found")

        query = "SELECT date, value, metadata FROM signals WHERE signal_name = %s"
        params = [signal_name]

        if start_date is not None:
            query += " AND date >= %s"
            params.append(start_date)
        if end_date is not None:
            query += " AND date <= %s"
            params.append(end_date)

        query += " ORDER BY date ASC;"

        with conn.cursor() as cur:
            cur.execute(query, params)
            rows = cur.fetchall()

    return [
        SignalPoint(signal_name=signal_name, date=date_, value=value, metadata=metadata or {})
        for date_, value, metadata in rows
    ]


@app.get("/signals/{signal_name}/latest", response_model=SignalPoint)
def signal_latest(signal_name: str):
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT date, value, metadata
                FROM signals
                WHERE signal_name = %s
                ORDER BY date DESC
                LIMIT 1;
                """,
                (signal_name,),
            )
            row = cur.fetchone()

    if row is None:
        raise HTTPException(status_code=404, detail=f"signal_name '{signal_name}' not found")

    date_, value, metadata = row
    return SignalPoint(signal_name=signal_name, date=date_, value=value, metadata=metadata or {})


# --- Library: what the agents read, as public links ------------------------------
#
# Titles, sources, dates and links, and for free sources up to five summary points
# in the agents' own words. Transcripts, post text and quotes never leave the
# database; nor does anything summarised by the local model, a paid post's
# preview, or a news story (headline and link only). See the source configs.

LIBRARY_KINDS = ("podcast_episode", "newsletter_post", "news_article", "report")
NEWS_MIN_SCORE = 3
SUMMARY_POINTS = 5
# Which extracted items make a kind's public summary points, in order of preference.
POINT_KINDS = {
    "podcast_episode": ["insight", "data", "contrarian", "prediction"],
    "newsletter_post": ["thesis", "insight", "prediction"],
    "report": ["finding", "statistic"],
}


SOURCES_DIR = Path(__file__).resolve().parents[1] / "config" / "sources"
SOURCE_FILES = {"podcast_episode": ("podcasts.yaml", "podcasts"),
                "newsletter_post": ("newsletters.yaml", "newsletters"),
                "report": ("reports.yaml", "publishers")}


def source_categories() -> dict:
    """{kind: {source name: the categories it is listed under}} from the source configs."""
    import yaml
    out = {}
    for kind, (filename, key) in SOURCE_FILES.items():
        try:
            entries = yaml.safe_load((SOURCES_DIR / filename).read_text())[key]
        except (OSError, KeyError, TypeError):
            entries = []
        out[kind] = {e["name"]: set(e.get("categories") or []) for e in entries if e.get("name")}
    return out


SOURCE_CATEGORIES = source_categories()


class LibraryItem(BaseModel):
    kind: str
    source: str
    title: str
    url: Optional[str] = None
    published_at: Optional[datetime] = None
    categories: List[str] = Field(default_factory=list)
    # True when the source itself covers the category (a listed AI podcast), false
    # when the episode or post was only tagged with it for what it discussed.
    source_match: bool = False
    # Up to five summary points in the agent's own words; empty when none may be shown.
    points: List[str] = Field(default_factory=list)


def is_source_match(kind: str, source: str, category: str, categories: list, score_category: Optional[str],
                    listed: Optional[list] = None) -> bool:
    if kind == "news_article":
        return score_category == category or (not score_category and category in categories)
    # A Substack added by its profile link gets its name on the Mac, so the config can't
    # match it by name: the categories it was listed under travel with the post instead.
    return category in SOURCE_CATEGORIES.get(kind, {}).get(source, set(listed or []))


MAX_CATEGORIES_FOR_OTHERS = 2
MIN_TAG_RELEVANCE = 3


def counts_for_category(category: str, categories: list, tags: Optional[dict]) -> bool:
    """Whether an item its source doesn't list under the category still belongs on its page.
    With sector tags (app.tagging): tagged with it, about few sectors, and useful enough.
    Without: about few sectors by its stored categories."""
    if tags and isinstance(tags.get("sectors"), list):
        return (category in tags["sectors"] and len(tags["sectors"]) <= MAX_CATEGORIES_FOR_OTHERS
                and (tags.get("relevance") or 0) >= MIN_TAG_RELEVANCE)
    return len(categories) <= MAX_CATEGORIES_FOR_OTHERS


SHAREABLE_SQL = """(metadata->'summary'->>'provider') IN ('claude', 'codex', 'gemini')
               AND COALESCE((metadata->>'preview_only')::boolean, false) = false"""
MAX_SEARCH_WORDS = 8


def search_words(q: str) -> list:
    """The words of a search, lower-cased, without LIKE wildcards, at most MAX_SEARCH_WORDS."""
    words = [w.strip().lower().replace("%", "").replace("_", "").replace("\\", "") for w in q.split()]
    return [w for w in words if len(w) >= 2][:MAX_SEARCH_WORDS]


def library_query(category: Optional[str], kind: str, limit: int, days: int, words: Optional[list] = None) -> tuple:
    """SQL and parameters for one kind's latest items, in a category or across all, matching every word."""
    sql = """
        SELECT kind, source, title, url, published_at, categories, metadata->>'score_category', id,
               metadata->'listed_categories',
               """ + SHAREABLE_SQL + """ AS shareable,
               metadata->'tags'
        FROM documents
        WHERE kind = %s
          AND url IS NOT NULL
          AND status NOT IN ('failed', 'skipped')
          AND published_at > NOW() - make_interval(days => %s)
    """
    params: list = [kind, days]
    if kind == "news_article":
        # Stories the news agent scored as significant, in the category it chose.
        sql += " AND (metadata->>'score')::int >= %s"
        params.append(NEWS_MIN_SCORE)
        if category:
            sql += " AND (metadata->>'score_category' = %s OR %s = ANY(categories) OR metadata->'tags'->'sectors' ? %s)"
            params += [category, category, category]
    elif category:
        # Listed under the category by its source, or tagged with it by app.tagging.
        sql += " AND (%s = ANY(categories) OR metadata->'tags'->'sectors' ? %s)"
        params += [category, category]
    point_kinds = POINT_KINDS.get(kind, [])
    for word in words or []:
        # Each word in the title or source, or in a summary point that may be shown.
        like = f"%{word}%"
        sql += " AND (title ILIKE %s OR source ILIKE %s"
        params += [like, like]
        if point_kinds:
            sql += f""" OR (({SHAREABLE_SQL}) AND EXISTS (
                SELECT 1 FROM items i WHERE i.document_id = documents.id AND i.kind = ANY(%s) AND i.text ILIKE %s))"""
            params += [point_kinds, like]
        sql += ")"
    sql += " ORDER BY published_at DESC LIMIT %s;"
    params.append(limit)
    return sql, params


def summary_points(cur, kind: str, doc_ids: list) -> dict:
    """{document id: up to SUMMARY_POINTS points}, from the items the agent extracted, quotes left out."""
    kinds = POINT_KINDS.get(kind)
    if not kinds or not doc_ids:
        return {}
    cur.execute("""
        SELECT document_id, kind, text FROM items
        WHERE document_id = ANY(%s) AND kind = ANY(%s) AND text <> ''
        ORDER BY document_id, id;
    """, (doc_ids, kinds))
    by_doc: dict = {}
    for doc_id, item_kind, text in cur.fetchall():
        by_doc.setdefault(doc_id, []).append((kinds.index(item_kind), text.strip()))
    return {doc_id: [t for _, t in sorted(entries, key=lambda e: e[0])][:SUMMARY_POINTS]
            for doc_id, entries in by_doc.items()}


@app.get("/library", response_model=List[LibraryItem])
def library(
    category: str,
    kinds: str = ",".join(LIBRARY_KINDS),
    limit: int = Query(12, ge=1, le=50),
    days: int = Query(60, ge=1, le=365),
):
    wanted = [k for k in kinds.split(",") if k in LIBRARY_KINDS]
    if not wanted:
        raise HTTPException(status_code=400, detail=f"kinds must be among {', '.join(LIBRARY_KINDS)}")
    items: List[LibraryItem] = []
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            for kind in wanted:
                cur.execute(*library_query(category, kind, limit * 4, days))
                rows = cur.fetchall()
                points = summary_points(cur, kind, [row[7] for row in rows if row[9]])
                found = [
                    (LibraryItem(kind=k, source=src, title=t, url=u, published_at=p, categories=c or [],
                                 source_match=is_source_match(k, src, category, c or [], sc, listed),
                                 points=points.get(doc_id, [])), tags)
                    for k, src, t, u, p, c, sc, doc_id, listed, _, tags in rows
                ]
                # Sources that cover the category first, then items only tagged with it. An item from
                # elsewhere counts only if it is about few sectors: one tagged with many (a healthcare-AI
                # episode also tagged fintech, say) is too loosely related to list under each.
                found = [i for i, tags in found if i.source_match or counts_for_category(category, i.categories, tags)]
                items += sorted(found, key=lambda i: not i.source_match)[:limit]
    return items


@app.get("/library/search", response_model=List[LibraryItem])
def library_search(
    q: str = "",
    kinds: str = ",".join(LIBRARY_KINDS),
    limit: int = Query(10, ge=1, le=50),
    days: int = Query(120, ge=1, le=365),
):
    """Across every sector: the latest items of each kind, or those matching every word of q."""
    wanted = [k for k in kinds.split(",") if k in LIBRARY_KINDS]
    if not wanted:
        raise HTTPException(status_code=400, detail=f"kinds must be among {', '.join(LIBRARY_KINDS)}")
    words = search_words(q)
    items: List[LibraryItem] = []
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            for kind in wanted:
                cur.execute(*library_query(None, kind, limit, days, words))
                rows = cur.fetchall()
                points = summary_points(cur, kind, [row[7] for row in rows if row[9]])
                items += [
                    LibraryItem(kind=k, source=src, title=t, url=u, published_at=p, categories=c or [],
                                source_match=True, points=points.get(doc_id, []))
                    for k, src, t, u, p, c, sc, doc_id, listed, _, _tags in rows
                ]
    return items
