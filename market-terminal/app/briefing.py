"""The daily intelligence briefing (Daily Briefing v0 in ROADMAP.md).

    python -m app.run app.briefing            # build, store and save today's briefing
    python -m app.briefing --dry-run          # build and print, store nothing

Runs on the Mac mini each morning after the 06:00 UTC import. It gathers:

1. System health: failed runs in agent_runs and signals that stopped updating.
   Written by code, never by the model.
2. Moves in tracked data since the last briefing: new data points, revisions and
   unusually large daily moves, and what changed in the website's dashboards
   (app.dataset_changes): new periods, big moves and records. Every number is
   calculated and written by code.
3. News from the feeds in app/config/sources/news.yaml, with duplicates merged.

The model (Claude Code, or Ollama as a fallback) only chooses and explains: it
returns JSON that cites news items and data moves by ID. Code then drops any
entry that cites an unknown ID or states a number its sources don't contain,
and renders the Markdown with links. The briefing is saved to the briefings
table and to pipeline/briefings/<date>.md.
"""
import argparse
import hashlib
import json
import re
import sys
import time
from calendar import timegm
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from statistics import pstdev
from typing import Optional

from app import frameworks

import requests

ROOT = Path(__file__).resolve().parents[1]
FEEDS_PATH = ROOT / "app/config/sources/news.yaml"
OUTPUT_DIR = ROOT.parent / "pipeline/briefings"

USER_AGENT = "Mozilla/5.0 (compatible; research-briefing/0.1)"
FEED_TIMEOUT_SECONDS = 25
DEFAULT_WINDOW_HOURS = 26
MAX_WINDOW_HOURS = 72
MAX_PER_SOURCE = 8
MAX_ITEMS_FOR_MODEL = 120
SUMMARY_CHARS = 400
DUPLICATE_SIMILARITY = 0.5
LONG_SERIES_POINTS = 250
UNUSUAL_MOVE_Z = 2.5
# Where the briefing's stored baseline keeps the dashboard figures (app.dataset_changes).
DATASETS_KEY = "__datasets__"

PRIORITY_SECTORS = "AI, Robotics, Payments, Fintech, Tokenization, Crypto, Stablecoins, Macro (including geopolitics and wars that move markets) and Energy"
CATEGORIES_FOR_NEWS = ["macro", "ai", "robotics", "crypto", "stablecoins", "tokenization", "fintech", "payments",
                       "regulation", "cybersecurity", "technology", "quantum-computing", "space-economy", "biotech",
                       "energy", "other"]
# The website's dashboard categories (website/lib/categories.ts). Each entry the briefing picks is
# tagged with one, by its subject, and the tag links to that category's dashboards.
SITE_CATEGORIES = {
    "Macro": "macro", "AI": "ai", "Robotics": "robotics", "Crypto": "crypto", "Stablecoins": "stablecoins",
    "Tokenization": "tokenization", "Fintech": "fintech", "Payments": "payments",
    "Quantum Computing": "quantum-computing", "Cybersecurity": "cybersecurity", "Space Economy": "space-economy",
    "Biotech": "biotech", "Energy": "energy",
}
SITE = "https://jacobjoseph.net"
CATEGORY_FIELD = {"type": "string", "enum": list(SITE_CATEGORIES) + ["Other"],
                  "description": "The website category this belongs to, judged by its subject rather than the "
                                 "source's usual beat (a crypto site's story on inflation is Macro). Other if none fits."}
# The briefing reads stories the news agent stored if it succeeded this recently; otherwise it fetches the feeds.
NEWS_AGENT_FRESH_HOURS = 6

SCHEMA_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS briefings (
        id BIGSERIAL PRIMARY KEY,
        briefing_date DATE NOT NULL UNIQUE,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        markdown TEXT NOT NULL,
        content JSONB NOT NULL,
        provider TEXT NOT NULL,
        model TEXT NOT NULL,
        fallback_reason TEXT,
        signal_baseline JSONB NOT NULL,
        stats JSONB NOT NULL
    );
    """,
]

STOPWORDS = set("""a an and are as at be by for from has have in into is it its of on or that the
to was were will with after over new says said amid about up out than this""".split())


# --- News -------------------------------------------------------------------

def load_feeds(path: Path = FEEDS_PATH) -> list:
    import yaml
    feeds = yaml.safe_load(path.read_text())["feeds"]
    for feed in feeds:
        missing = {"name", "url", "category"} - set(feed)
        if missing:
            raise ValueError(f"Feed {feed} is missing {', '.join(sorted(missing))}")
        feed.setdefault("access", "public")
    return feeds


def plain_text(html: str) -> str:
    from bs4 import BeautifulSoup
    text = BeautifulSoup(html or "", "html.parser").get_text(" ")
    return re.sub(r"\s+", " ", text).strip()


def entry_time(entry) -> Optional[datetime]:
    parsed = entry.get("published_parsed") or entry.get("updated_parsed")
    if not parsed:
        return None
    return datetime.fromtimestamp(timegm(parsed), tz=timezone.utc)


def parse_feed(feed: dict, content: bytes, since: datetime, now: datetime) -> list:
    import feedparser
    items = []
    for entry in feedparser.parse(content).entries:
        published = entry_time(entry)
        link = (entry.get("link") or "").strip()
        title = plain_text(entry.get("title", ""))
        # Entries without a date can't be placed in the window; future dates are clock errors.
        if not (published and link and title) or published < since or published > now + timedelta(hours=1):
            continue
        summary = "" if feed["access"] == "headlines" else plain_text(entry.get("summary", ""))[:SUMMARY_CHARS]
        items.append({
            "key": hashlib.sha256(link.encode()).hexdigest()[:16],
            "title": title,
            "link": link,
            "source": feed["name"],
            "category": feed["category"],
            "published": published.isoformat(),
            "summary": summary,
        })
    items.sort(key=lambda item: item["published"], reverse=True)
    return items[:MAX_PER_SOURCE]


def fetch_feed(feed: dict, since: datetime, now: datetime) -> tuple:
    """Returns (items, error or None). Retries once on a network error or rate limit."""
    for attempt in (1, 2):
        try:
            response = requests.get(feed["url"], headers={"User-Agent": USER_AGENT}, timeout=FEED_TIMEOUT_SECONDS)
            if response.status_code == 429 and attempt == 1:
                time.sleep(10)
                continue
            response.raise_for_status()
            return parse_feed(feed, response.content, since, now), None
        except Exception as exc:  # noqa: BLE001 - one broken feed must not stop the briefing
            if attempt == 2:
                return [], f"{type(exc).__name__}: {exc}"[:200]
            time.sleep(5)
    return [], "rate limited"


def fetch_news(feeds: list, since: datetime, now: datetime) -> tuple:
    with ThreadPoolExecutor(max_workers=10) as pool:
        results = list(pool.map(lambda feed: fetch_feed(feed, since, now), feeds))
    items, failures = [], []
    for feed, (found, error) in zip(feeds, results):
        items += found
        if error:
            failures.append({"feed": feed["name"], "error": error})
    return items, failures


def title_words(title: str) -> set:
    words = re.findall(r"[a-z0-9$€£%]+", title.lower())
    return {word for word in words if word not in STOPWORDS and len(word) > 1}


def similarity(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def merge_duplicates(items: list) -> list:
    """Groups stories that share a link or most of their headline words.

    Keeps the earliest report of each story (most likely the original) and lists
    the other outlets in also_reported_by.
    """
    merged = []
    for item in sorted(items, key=lambda item: item["published"]):
        words = title_words(item["title"])
        for kept in merged:
            if kept["link"] == item["link"] or similarity(kept["_words"], words) >= DUPLICATE_SIMILARITY:
                if item["source"] not in kept["also_reported_by"] and item["source"] != kept["source"]:
                    kept["also_reported_by"].append(item["source"])
                break
        else:
            merged.append(dict(item, _words=words, also_reported_by=[]))
    for kept in merged:
        del kept["_words"]
    merged.sort(key=lambda item: (len(item["also_reported_by"]), item["published"]), reverse=True)
    return merged


def news_agent_recent(conn) -> bool:
    with conn.cursor() as cur:
        cur.execute("SELECT to_regclass('agent_runs');")
        if not cur.fetchone()[0]:
            return False
        cur.execute("""
            SELECT 1 FROM agent_runs WHERE agent = 'app.news' AND status = 'succeeded'
            AND finished_at > NOW() - make_interval(hours => %s) LIMIT 1;
        """, (NEWS_AGENT_FRESH_HOURS,))
        return cur.fetchone() is not None


def load_stored_news(conn, since: datetime) -> list:
    """Stories the news agent stored since `since`, highest triage score first, as news items.

    Goes by when a story was stored, not published: the agent runs twice a day, so a
    story can be published before one briefing and only collected after it. Stories the
    last briefing already linked to are left out.
    """
    with conn.cursor() as cur:
        cur.execute("""
            SELECT source, title, url, published_at, categories, summary, metadata FROM documents
            WHERE kind = 'news_article' AND created_at > %s
              AND COALESCE(strpos((SELECT markdown FROM briefings ORDER BY briefing_date DESC LIMIT 1), url), 0) = 0
            ORDER BY COALESCE((metadata->>'score')::int, 3) DESC,
                     jsonb_array_length(COALESCE(metadata->'also_reported_by', '[]')) DESC, published_at DESC;
        """, (since,))
        items = []
        for source, title, url, published, categories, summary, meta in cur.fetchall():
            if (meta.get("score") or 3) <= 1:
                continue  # triaged as noise
            items.append({
                "title": title, "link": url, "source": source,
                "category": meta.get("score_category") or (categories or ["other"])[0],
                "published": published.isoformat(), "summary": summary or "",
                "also_reported_by": list(meta.get("also_reported_by") or []), "score": meta.get("score"),
            })
    return items


# --- Data moves --------------------------------------------------------------

def format_value(value: float) -> str:
    magnitude = abs(value)
    for size, suffix in ((1e12, "trillion"), (1e9, "billion"), (1e6, "million")):
        if magnitude >= size and magnitude < 1e15:
            return f"{value / size:,.2f} {suffix}"
    if magnitude >= 1e15:
        return f"{value:.3g}"
    if magnitude >= 1000:
        return f"{value:,.0f}"
    return f"{value:,.3g}" if magnitude < 1 else f"{value:,.2f}"


# Signals whose values are percentages, by name: growth rates, shares and margins.
PERCENT_SIGNAL = re.compile(r"(growth|_yoy|_pct|percent|margin|_share)")


def with_unit(name: str, value: float) -> str:
    """The value as the briefing shows it, with % for signals that are percentages."""
    return f"{value:,.2f}%" if PERCENT_SIGNAL.search(name) else format_value(value)


def find_moves(series: dict, baseline: dict) -> list:
    """Compares each signal's history with what the last briefing saw.

    series:   {signal: [(date, value), ...] oldest first}
    baseline: {signal: [latest date ISO, latest value]} from the last briefing,
              or {} on the first run, when only unusual daily moves are reported.
    """
    moves = []
    for name, points in sorted(series.items()):
        if not points:
            continue
        latest_date, latest = points[-1]
        seen = baseline.get(name)
        if seen and latest_date.isoformat() > seen[0] and len(points) >= 2:
            previous_date, previous = points[-2]
            moves.append({
                "signal": name, "kind": "new data point",
                "text": f"{name}: new data for {latest_date}: {with_unit(name, latest)}, "
                        f"against {with_unit(name, previous)} for {previous_date}.",
            })
            continue
        if seen and latest_date.isoformat() == seen[0] and seen[1] is not None and abs(latest - seen[1]) > 1e-9 * max(1, abs(seen[1])):
            moves.append({
                "signal": name, "kind": "revision",
                "text": f"{name}: the value for {latest_date} was revised from {with_unit(name, seen[1])} "
                        f"to {with_unit(name, latest)}.",
            })
            continue
        if len(points) > LONG_SERIES_POINTS and (not seen or latest_date.isoformat() > seen[0]):
            changes = [b - a for (_, a), (_, b) in zip(points[-LONG_SERIES_POINTS - 1:-1], points[-LONG_SERIES_POINTS:])]
            history, change = changes[:-1], changes[-1]
            spread = pstdev(history) if len(history) > 1 else 0
            if spread and abs(change) / spread >= UNUSUAL_MOVE_Z:
                moves.append({
                    "signal": name, "kind": "unusual move",
                    "text": f"{name}: moved {change:+.3g}{' points' if PERCENT_SIGNAL.search(name) else ''} on {latest_date} to {with_unit(name, latest)}, "
                            f"{abs(change) / spread:.1f} times its typical daily move over the last "
                            f"{LONG_SERIES_POINTS} observations.",
                })
    return moves


def load_series(conn) -> dict:
    series = {}
    with conn.cursor() as cur:
        cur.execute("SELECT signal_name, date, value FROM signals WHERE value IS NOT NULL ORDER BY signal_name, date;")
        for name, day, value in cur.fetchall():
            series.setdefault(name, []).append((day, float(value)))
    return series


def baseline_of(series: dict) -> dict:
    return {name: [points[-1][0].isoformat(), points[-1][1]] for name, points in series.items() if points}


# --- Podcasts ----------------------------------------------------------------

PODCAST_INSIGHTS_FOR_MODEL = 5
PODCAST_INSIGHTS_SHOWN = 2


# Summarised sources the briefing draws on: podcasts and newsletters, by ID prefix.
MEDIA = {
    "podcast_episode": {"prefix": "p", "field": "podcasts", "heading": "From podcasts", "noun": "PODCAST EPISODES",
                        "checked": "summaries and quotes checked against the transcripts"},
    "newsletter_post": {"prefix": "w", "field": "newsletters", "heading": "From newsletters", "noun": "NEWSLETTER POSTS",
                        "checked": "summaries and quotes checked against the posts"},
    "report": {"prefix": "r", "field": "reports", "heading": "New reports", "noun": "RESEARCH REPORTS",
               "checked": "findings and statistics checked against the PDF, with page numbers"},
}


def load_podcasts(conn, since: datetime, kind: str = "podcast_episode") -> list:
    """Episodes (or posts, for another kind) summarised since the last briefing, with their checked insights."""
    with conn.cursor() as cur:
        cur.execute("SELECT to_regclass('documents');")
        if not cur.fetchone()[0]:
            return []
        cur.execute("""
            SELECT id, source, title, url, published_at, summary,
                COALESCE((metadata->'summary'->>'provisional')::boolean, false) FROM documents
            WHERE kind = %s AND status = 'summarised' AND updated_at > %s
            ORDER BY published_at DESC;
        """, (kind, since))
        episodes = [dict(zip(("doc_id", "source", "title", "link", "published", "summary", "provisional"), row), kind=kind)
                    for row in cur.fetchall()]
        for episode in episodes:
            cur.execute("""
                SELECT kind, text, quote, location FROM items
                WHERE document_id = %s AND kind IN ('insight', 'prediction', 'data', 'contrarian', 'statistic', 'finding')
                ORDER BY kind IN ('prediction', 'contrarian', 'statistic') DESC, id;
            """, (episode["doc_id"],))
            episode["insights"] = [dict(zip(("kind", "text", "quote", "seconds"), row)) for row in cur.fetchall()]
    return episodes


OTHER_EPISODES_SHOWN = 40


def load_other_episodes(conn, since: datetime) -> list:
    """Episodes published since the last briefing that screening judged not worth transcribing:
    listed by title and link only."""
    with conn.cursor() as cur:
        cur.execute("SELECT to_regclass('documents');")
        if not cur.fetchone()[0]:
            return []
        cur.execute("""
            SELECT source, title, url FROM documents
            WHERE kind = 'podcast_episode' AND status = 'skipped' AND metadata ? 'relevance'
              AND published_at > %s AND NOT COALESCE((metadata->>'backfill')::boolean, false)
            ORDER BY published_at DESC LIMIT %s;
        """, (since, OTHER_EPISODES_SHOWN))
        return [dict(zip(("source", "title", "link"), row)) for row in cur.fetchall()]


HOUSE_VIEWS_SHOWN = 8
HOUSE_VIEW_MAX_AGE_DAYS = 7


def load_house_views(conn, since: datetime) -> list:
    """House views (banks, asset managers, consultancies) summarised since the last briefing and
    published in the past week, so the overnight backfill of older pieces doesn't crowd them out.
    Private: listed in the terminal briefing only, never sent to the website."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=HOUSE_VIEW_MAX_AGE_DAYS)
    views = [v for v in load_podcasts(conn, since, kind="house_view")
             if v["published"] and (v["published"] if v["published"].tzinfo else v["published"].replace(tzinfo=timezone.utc)) >= cutoff]
    return views[:HOUSE_VIEWS_SHOWN]


X_DIGEST_MAX_AGE_DAYS = 4   # the Grok digest comes every 3 days: show the latest until the next
X_PER_CATEGORY = 3


def load_x_posts(conn) -> list:
    """The latest X digest (app.x_digest), up to X_PER_CATEGORY posts per category, if it is
    recent. Private: listed in the terminal briefing only, never sent to the website."""
    with conn.cursor() as cur:
        cur.execute("""
            SELECT source, url, summary, metadata->>'category', metadata->>'why', metadata->>'digest_date' FROM documents
            WHERE kind = 'x_post' AND metadata->>'digest_date' = (
                SELECT max(metadata->>'digest_date') FROM documents WHERE kind = 'x_post')
              AND (metadata->>'digest_date')::date >= CURRENT_DATE - %s
            ORDER BY id;
        """, (X_DIGEST_MAX_AGE_DAYS,))
        rows = [dict(zip(("source", "link", "summary", "category", "why", "digest_date"), r)) for r in cur.fetchall()]
    counts, out = {}, []
    for row in rows:
        counts[row["category"]] = counts.get(row["category"], 0) + 1
        if counts[row["category"]] <= X_PER_CATEGORY:
            out.append(row)
    return out


def podcast_text(episode: dict) -> str:
    """Everything the model may draw numbers from for this episode."""
    parts = [episode["title"], episode["summary"] or ""]
    for insight in episode["insights"][:PODCAST_INSIGHTS_FOR_MODEL]:
        parts += [insight["text"], insight["quote"] or ""]
    return " ".join(parts)


# --- Health ------------------------------------------------------------------

def quarterly_ready() -> list:
    """Companies whose new Energy or Space Economy figures are waiting for the user's review."""
    from app.dashboard_updates import latest_review
    review = latest_review()
    return sorted({r["ticker"] for r in (review or {}).get("sources", []) if r["status"] == "ready for review"})


def load_health(conn) -> dict:
    from app.checks import freshness
    from app.run import supersedes, unrecorded_runs

    failed = []
    local = unrecorded_runs()
    cutoff = datetime.now(timezone.utc) - timedelta(hours=26)
    with conn.cursor() as cur:
        cur.execute("SELECT to_regclass('agent_runs');")
        if cur.fetchone()[0]:
            # The latest run of each agent in the last 26 hours, if it failed, counting
            # runs kept on this Mac because the database could not be reached.
            cur.execute("""
                SELECT DISTINCT ON (agent) agent, id, started_at, status, error, run_url
                FROM agent_runs
                WHERE started_at > NOW() - INTERVAL '26 hours' AND status <> 'running'
                ORDER BY agent, started_at DESC;
            """)
            latest = {agent: rest for agent, *rest in cur.fetchall()}
            for agent, run in local.items():
                row_id, row_started = latest[agent][:2] if agent in latest else (None, None)
                if run["started_at"] > cutoff and supersedes(run, row_id, row_started):
                    latest[agent] = [run["run_id"], run["started_at"], run["status"], run["error"], None]
            for agent, (_, started, status, error, url) in sorted(latest.items()):
                if status != "failed":
                    continue
                last_line = (error or "").strip().splitlines()[-1:] or ["no error recorded"]
                failed.append({"agent": agent, "started": started.isoformat(), "error": last_line[0][:200], "url": url})
        cur.execute("SELECT NOW()::timestamp;")
        now = cur.fetchone()[0]
        cur.execute(freshness.QUERY)
        stopped, _, current = freshness.classify(cur.fetchall(), now)
    return {
        "failed_runs": failed,
        "stopped_signals": [{"signal": n, "latest": str(d), "days": a} for n, d, a in stopped],
        "current_signals": len(current),
        "quarterly_ready": quarterly_ready(),
    }


# --- The model's part ----------------------------------------------------------

SYSTEM = f"""You are the research director preparing a private morning briefing for an
independent cross-sector market analyst. Priority sectors: {PRIORITY_SECTORS}.
Write in British English: concise, specific and analytical. No hype, no filler,
no investment advice. Present any implication as a hypothesis.

Rules:
- Use only the news items, podcast episodes, newsletter posts, reports and data moves provided. Cite them by their IDs.
- Do not state any number that does not appear in the items you cite.
- Write every figure with its unit. A data move marked % is a percentage: write it with %,
  rounded to one decimal place (growth fell from 32.3% to 11.8%), never as a bare number.
- Prefer primary sources and stories with real consequences for industry economics,
  regulation or competitive position. Skip opinion, listicles and price chatter.
- For data moves, say what the change means for the narrative its chart tracks, and connect it to
  news or other moves where they bear on each other. Put a notable dashboard move in "priority"
  when it matters more than the day's news.
- If little matters today, say so and return fewer entries.
- "talking_points": up to three topics from today the analyst is most likely to be asked about, each
  as a short spoken answer in one framework: PREP (Point, Reason, Example, Point) for a view to defend;
  WSN (What, So what, Now what) for news or a data move; SCQA (Situation, Complication, Question,
  Answer) for a longer story; PSB (Problem, Solution, Benefit) for a company, product or policy;
  PYRAMID (main point first, then three separate supports) for a conclusion several items point to.
  One part per label, in order, each one or two plain spoken sentences. "Now what" is what to watch
  or ask next, framed as a hypothesis, never advice."""

RESPONSE_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["headline", "priority", "talking_points", "news", "podcasts", "newsletters", "reports", "moves",
                 "research_ideas", "chart_idea"],
    "properties": {
        "headline": {"type": "string", "description": "One sentence: what matters most today."},
        "talking_points": {
            "type": "array", "maxItems": 3,
            "description": "The day's topics the analyst is most likely to be asked about, each as a short spoken "
                           "answer in one speaking framework.",
            "items": {"type": "object", "additionalProperties": False, "required": ["topic", "framework", "parts", "cites"],
                      "properties": {"topic": {"type": "string", "description": "A few words, as someone would ask it."},
                                     "framework": frameworks.TALK_SCHEMA["properties"]["framework"],
                                     "parts": frameworks.TALK_SCHEMA["properties"]["parts"],
                                     "cites": {"type": "array", "items": {"type": "string"}, "minItems": 1}}},
        },
        "priority": {
            "type": "array", "maxItems": 3,
            "description": "Developments needing the analyst's attention today.",
            "items": {"type": "object", "additionalProperties": False, "required": ["title", "detail", "cites"],
                      "properties": {"title": {"type": "string"}, "detail": {"type": "string"},
                                     "cites": {"type": "array", "items": {"type": "string"}, "minItems": 1}}},
        },
        "news": {
            "type": "array", "maxItems": 10,
            "description": "The most significant news items, most important first.",
            "items": {"type": "object", "additionalProperties": False, "required": ["id", "why_it_matters", "category"],
                      "properties": {"id": {"type": "string"}, "why_it_matters": {"type": "string"},
                                     "category": CATEGORY_FIELD}},
        },
        "podcasts": {
            "type": "array", "maxItems": 5,
            "description": "The podcast episodes most worth the analyst's time, best first.",
            "items": {"type": "object", "additionalProperties": False, "required": ["id", "takeaway", "category"],
                      "properties": {"id": {"type": "string"}, "category": CATEGORY_FIELD,
                                     "takeaway": {"type": "string", "description": "One or two sentences: why listen."}}},
        },
        "newsletters": {
            "type": "array", "maxItems": 5,
            "description": "The newsletter posts most worth the analyst's time, best first.",
            "items": {"type": "object", "additionalProperties": False, "required": ["id", "takeaway", "category"],
                      "properties": {"id": {"type": "string"}, "category": CATEGORY_FIELD,
                                     "takeaway": {"type": "string", "description": "One or two sentences: the argument and why it matters."}}},
        },
        "reports": {
            "type": "array", "maxItems": 3,
            "description": "The new research reports most worth reading, best first.",
            "items": {"type": "object", "additionalProperties": False, "required": ["id", "takeaway", "category"],
                      "properties": {"id": {"type": "string"}, "category": CATEGORY_FIELD,
                                     "takeaway": {"type": "string", "description": "One or two sentences: the finding and why it matters."}}},
        },
        "moves": {
            "type": "array",
            "description": "A short comment on each data move worth noting: what it means and what it connects to.",
            "items": {"type": "object", "additionalProperties": False, "required": ["id", "comment"],
                      "properties": {"id": {"type": "string"}, "comment": {"type": "string"}}},
        },
        "research_ideas": {
            "type": "array", "maxItems": 3,
            "items": {"type": "object", "additionalProperties": False, "required": ["idea", "cites"],
                      "properties": {"idea": {"type": "string"},
                                     "cites": {"type": "array", "items": {"type": "string"}, "minItems": 1}}},
        },
        "chart_idea": {
            "type": "object", "additionalProperties": False, "required": ["idea", "cites"],
            "properties": {"idea": {"type": "string"}, "cites": {"type": "array", "items": {"type": "string"}}},
        },
    },
}


def build_prompt(news: list, moves: list, today: date, podcasts: Optional[list] = None) -> str:
    from app.llm import untrusted

    lines = [f"Briefing for {today:%A %-d %B %Y}.", "",
             "DATA MOVES (calculated from the analyst's own database; DASHBOARD entries are the figures behind the "
             "website's charts, NOTABLE ones set a record, change sign or are the largest move in a while):"]
    lines += [f"[{move['id']}] {'DASHBOARD' if move.get('kind') == 'dashboard' else 'SIGNAL'}"
              f"{' NOTABLE' if move.get('notable') else ''} ({move['signal']}) {move['text']}" for move in moves] \
        or ["None since the last briefing."]
    lines += ["", "NEWS ITEMS (from outside feeds):"]
    for item in news:
        others = f" Also reported by: {', '.join(item['also_reported_by'])}." if item["also_reported_by"] else ""
        body = f"{item['title']}\n{item['summary']}".strip()
        triage = f" Triage score {item['score']}/5." if item.get("score") else ""
        lines.append(f"[{item['id']}] {item['source']} ({item['category']}), {item['published'][:16]}.{others}{triage}")
        lines.append(untrusted(item["id"], body))
    for kind, medium in MEDIA.items():
        group = [e for e in podcasts or [] if e.get("kind", "podcast_episode") == kind]
        lines += ["", f"{medium['noun']} ({medium['checked']}):"]
        if not group:
            lines.append("None since the last briefing.")
        for episode in group:
            body = [episode["title"], f"Summary: {episode['summary']}"]
            body += [f"- ({i['kind']}) {i['text']} Quote: \"{i['quote']}\"" for i in episode["insights"][:PODCAST_INSIGHTS_FOR_MODEL]]
            lines.append(f"[{episode['id']}] {episode['source']}, published {episode['published']:%d %B}.")
            lines.append(untrusted(episode["id"], "\n".join(body)))
    lines += ["", "Return the briefing as JSON in the required format."]
    return "\n".join(lines)


NUMBER = re.compile(r"(?<![\w.])[$€£]?\d[\d,]*(?:\.\d+)?")


def numbers_in(text: str) -> list:
    """The numbers written in `text`, as their digit strings without commas or currency signs."""
    return [match.lstrip("$€£").replace(",", "") for match in NUMBER.findall(text)]


def supported(value: str, available: list) -> bool:
    """True if a source holds `value`, allowing the model to round to fewer decimals."""
    places = len(value.split(".")[1]) if "." in value else 0
    number = float(value)
    # Within half a unit of the last decimal written, so 32.25 may be written 32.3 or 32.2.
    tolerance = 0.5 * 10 ** -places + 1e-9
    return any(abs(abs(source) - abs(number)) <= tolerance for source in available)


def unsupported_numbers(text: str, sources: list) -> set:
    """Numbers in `text` that none of `sources` contains. Years and small counts are allowed."""
    available = [float(v) for source in sources for v in numbers_in(source)]
    missing = set()
    for value in numbers_in(text):
        number = float(value)
        if (number.is_integer() and (number <= 10 or 1990 <= number <= 2100)) or supported(value, available):
            continue
        missing.add(value)
    return missing


def check_answer(answer: dict, news: list, moves: list, podcasts: Optional[list] = None) -> tuple:
    """Drops entries that cite unknown IDs or state numbers their sources lack.

    Returns (clean answer, list of reasons for each dropped entry).
    """
    texts = {item["id"]: f"{item['title']} {item['summary']}" for item in news}
    texts.update({move["id"]: move["text"] for move in moves})
    texts.update({episode["id"]: podcast_text(episode) for episode in podcasts or []})
    dropped = []

    def keep(entry, section, ids, text):
        unknown = [i for i in ids if i not in texts]
        if not ids or unknown:
            dropped.append(f"{section}: cited unknown or no IDs {unknown or ids}")
            return False
        missing = unsupported_numbers(text, [texts[i] for i in ids])
        if missing:
            dropped.append(f"{section}: stated {', '.join(sorted(missing))}, not in its sources")
            return False
        return True

    clean = {"headline": answer.get("headline", "").strip()}
    headline_missing = unsupported_numbers(clean["headline"], list(texts.values()))
    if headline_missing:
        dropped.append(f"headline: stated {', '.join(sorted(headline_missing))}, not in any source")
        clean["headline"] = ""
    clean["talking_points"] = []
    for point in answer.get("talking_points", []):
        talk, reason = frameworks.clean(point, [texts[i] for i in point.get("cites", []) if i in texts])
        if reason:
            dropped.append(f"talking point {point.get('topic', '')[:40]}: {reason}")
        elif talk and keep(point, "talking point", point.get("cites", []), point.get("topic", "")):
            clean["talking_points"].append(dict(talk, topic=point.get("topic", "").strip(), cites=point["cites"]))
    clean["priority"] = [p for p in answer.get("priority", [])
                         if keep(p, "priority", p.get("cites", []), f"{p.get('title', '')} {p.get('detail', '')}")]
    seen_news = set()
    clean["news"] = []
    for entry in answer.get("news", []):
        if entry.get("id") in seen_news or not entry.get("id", "").startswith("n"):
            continue
        if keep(entry, "news", [entry.get("id")], entry.get("why_it_matters", "")):
            seen_news.add(entry["id"])
            clean["news"].append(entry)
    for medium in MEDIA.values():
        seen = set()
        clean[medium["field"]] = []
        for entry in answer.get(medium["field"], []):
            if entry.get("id") in seen or not entry.get("id", "").startswith(medium["prefix"]):
                continue
            if keep(entry, medium["field"], [entry.get("id")], entry.get("takeaway", "")):
                seen.add(entry["id"])
                clean[medium["field"]].append(entry)
    clean["moves"] = [m for m in answer.get("moves", [])
                      if m.get("id", "").startswith("d") and keep(m, "moves", [m.get("id")], m.get("comment", ""))]
    clean["research_ideas"] = [r for r in answer.get("research_ideas", [])
                               if keep(r, "research idea", r.get("cites", []), r.get("idea", ""))]
    chart = answer.get("chart_idea") or {}
    clean["chart_idea"] = chart if chart.get("idea") and keep(chart, "chart idea", chart.get("cites", []), chart["idea"]) else None
    return clean, dropped


# --- Rendering -------------------------------------------------------------------

def md(text: str) -> str:
    """Escapes characters that would turn model or feed text into Markdown links or HTML."""
    return re.sub(r"([\[\]<>])", r"\\\1", text.strip())


def category_tag(entry: dict, fallback: str = "") -> str:
    """The entry's website category as a link to its dashboards, or plain text where it has no page."""
    name = entry.get("category") or ""
    if name in SITE_CATEGORIES:
        return f"[{name}]({SITE}/dashboards/{SITE_CATEGORIES[name]})"
    if name:
        return ""  # "Other": no tag
    # Older answers carry no category: fall back to the feed's label, matched to a site category where possible.
    for label, slug in SITE_CATEGORIES.items():
        if fallback and fallback.lower() in (slug, label.lower()):
            return f"[{label}]({SITE}/dashboards/{slug})"
    return md(fallback.replace("-", " ").capitalize()) if fallback and fallback != "other" else ""


def render(today: date, answer: dict, news: list, moves: list, health: dict, failures: list,
           written_by: str, dropped: list, podcasts: Optional[list] = None,
           other_episodes: Optional[list] = None, house_views: Optional[list] = None,
           x_posts: Optional[list] = None) -> str:
    from app.podcasts import timestamp

    items = {item["id"]: item for item in news}
    episodes = {episode["id"]: episode for episode in podcasts or []}
    move_text = {move["id"]: move["text"] for move in moves}

    def cite(ids):
        links = []
        for i in ids:
            if i in items:
                links.append(f"[{md(items[i]['source'])}]({items[i]['link']})")
            elif i in move_text:
                links.append(f"data: {md(move_text[i].split(':')[0])}")
            elif i in episodes:
                links.append(f"[{md(episodes[i]['source'])}]({episodes[i]['link']})")
        return "; ".join(links)

    out = [f"# Daily briefing — {today:%A %-d %B %Y}", "", f"*{written_by}*", ""]
    if answer["headline"]:
        out += [f"**{md(answer['headline'])}**", ""]

    if answer["priority"]:
        out += ["## Needs your attention", ""]
        out += [f"- **{md(p['title'])}** {md(p['detail'])} ({cite(p['cites'])})" for p in answer["priority"]]
        out.append("")

    if answer.get("talking_points"):
        # Private: not in public_briefing.PUBLIC_SECTIONS, so it never reaches the website.
        out += ["## How to talk about today", ""]
        for point in answer["talking_points"]:
            out.append(f"- **{md(point['topic'])}** ({cite(point['cites'])})")
            out += frameworks.markdown(point, escape=md)
        out.append("")

    out += ["## News", ""]
    if answer["news"]:
        for n, entry in enumerate(answer["news"], 1):
            item = items[entry["id"]]
            others = f" Also: {md(', '.join(item['also_reported_by']))}." if item["also_reported_by"] else ""
            tag = category_tag(entry, item["category"])
            out.append(f"{n}. **[{md(item['title'])}]({item['link']})** — {md(item['source'])}{f' · {tag}' if tag else ''}.{others}  ")
            out.append(f"   {md(entry['why_it_matters'])}")
    else:
        out.append("Nothing significant in the feeds since the last briefing.")
    out.append("")

    for kind, medium in MEDIA.items():
        group = {i: e for i, e in episodes.items() if e.get("kind", "podcast_episode") == kind}
        if not group:
            continue
        out += [f"## {medium['heading']}", ""]
        chosen = [entry for entry in answer.get(medium["field"], []) if entry["id"] in group]
        for entry in chosen:
            episode = group[entry["id"]]
            note = " *(summary by the local model; Claude will redo it)*" if episode.get("provisional") else ""
            tag = category_tag(entry)
            out.append(f"- **{md(episode['source'])}**{f' · {tag}' if tag else ''} — [{md(episode['title'])}]({episode['link']}){note}  ")
            out.append(f"  {md(entry['takeaway'])}")
            for insight in episode["insights"][:PODCAST_INSIGHTS_SHOWN]:
                where = insight["seconds"] or ""
                if where.startswith("p. "):
                    at = f" ({where})"
                elif where:
                    at = f" (at {timestamp(float(where))})"
                else:
                    at = ""
                out.append(f"  - {md(insight['text'])}{at}")
        others = [e for i, e in group.items() if i not in {c["id"] for c in chosen}]
        if others:
            out.append(f"\nAlso summarised: " + "; ".join(f"[{md(e['source'])}: {md(e['title'])}]({e['link']})" for e in others))
        out.append("")

    if house_views:
        # Private: not in public_briefing.PUBLIC_SECTIONS, so it never reaches the website.
        out += ["## House views", "", "What banks, asset managers and consultancies published since the last briefing:", ""]
        for view in house_views:
            findings = [i["text"] for i in view["insights"] if i["kind"] == "finding"][:2]
            stats = [i["text"] for i in view["insights"] if i["kind"] == "statistic"][:1]
            points = " ".join(md(t.rstrip(".")) + "." for t in findings + stats)
            out.append(f"- **{md(view['source'])}:** [{md(view['title'])}]({view['link']}). {points}".rstrip())
        out.append("")

    if x_posts:
        # Private: not in public_briefing.PUBLIC_SECTIONS, so it never reaches the website.
        out += ["## From X", "", f"From your Grok bot's digest of {x_posts[0]['digest_date']} (summaries by Grok, not checked against the posts):", ""]
        for category in dict.fromkeys(p["category"] or "Other" for p in x_posts):
            out.append(f"**{md(category)}**")
            out.append("")
            for post in [p for p in x_posts if (p["category"] or "Other") == category]:
                first = re.split(r"(?<=[.!?])\s", post["summary"] or "", maxsplit=1)[0]
                why = f" *Why it matters:* {md(post['why'])}" if post["why"] else ""
                out.append(f"- [{md(post['source'])}]({post['link']}): {md(first)}{why}")
            out.append("")

    if other_episodes:
        out += ["## Other podcast episodes", "",
                "Out since the last briefing but screened as less relevant, so not transcribed:", ""]
        out += [f"- {md(e['source'])}: [{md(e['title'])}]({e['link']})" for e in other_episodes]
        out.append("")

    comments = {m["id"]: m["comment"] for m in answer["moves"]}
    dashboard = [m for m in moves if m.get("kind") == "dashboard"]
    other = [m for m in moves if m.get("kind") != "dashboard"]

    out += ["## What changed in the dashboards", ""]
    if dashboard:
        for sector in dict.fromkeys(m["signal"] for m in dashboard):
            out.append(f"**{md(sector)}**")
            out.append("")
            for move in (m for m in dashboard if m["signal"] == sector):
                comment = f" {md(comments[move['id']])}" if move["id"] in comments else ""
                flag = "**Notable:** " if move.get("notable") else ""
                out.append(f"- {flag}{md(move['text'])}{comment} [Chart]({move['href']})")
            out.append("")
    else:
        out += ["No dashboard figures changed enough to report since the last briefing.", ""]

    out += ["## Moves in your data", ""]
    if other:
        for move in other:
            comment = f" {md(comments[move['id']])}" if move["id"] in comments else ""
            out.append(f"- {md(move['text'])}{comment}")
    else:
        out.append("No new data points, revisions or unusual moves since the last briefing.")
    out.append("")

    if answer["research_ideas"] or answer["chart_idea"]:
        out += ["## Research ideas", ""]
        out += [f"- {md(r['idea'])} ({cite(r['cites'])})" for r in answer["research_ideas"]]
        if answer["chart_idea"]:
            out.append(f"- **Chart idea:** {md(answer['chart_idea']['idea'])} ({cite(answer['chart_idea']['cites'])})")
        out.append("")

    out += ["## System health", ""]
    if health["failed_runs"]:
        out.append(f"**{len(health['failed_runs'])} failed in the last 26 hours:**")
        for run in health["failed_runs"]:
            where = f" ([run]({run['url']}))" if run["url"] else ""
            out.append(f"- `{run['agent']}`: {md(run['error'])}{where}")
    else:
        out.append("No failed runs in the last 26 hours.")
    if health["stopped_signals"]:
        out.append(f"\n**{len(health['stopped_signals'])} signals stopped updating:** "
                   + ", ".join(f"`{s['signal']}` ({s['days']} days)" for s in health["stopped_signals"]))
    if health.get("quarterly_ready"):
        out.append(f"\n**New quarterly figures to review:** {', '.join(health['quarterly_ready'])} (terminal, Data page).")
    out.append(f"\n{health['current_signals']} signals are up to date.")
    if failures:
        noun = "feed" if len(failures) == 1 else "feeds"
        out.append(f"\n**{len(failures)} {noun} could not be read:** " + ", ".join(md(f["feed"]) for f in failures))
    if dropped:
        out.append(f"\n{len(dropped)} {'point' if len(dropped) == 1 else 'points'} from the model removed by the source check: "
                   + "; ".join(md(d) for d in dropped))
    out.append("")
    return "\n".join(out)


# --- Main ------------------------------------------------------------------------------

def last_briefing(conn) -> Optional[tuple]:
    with conn.cursor() as cur:
        cur.execute("SELECT created_at, signal_baseline FROM briefings ORDER BY briefing_date DESC LIMIT 1;")
        return cur.fetchone()


def store(conn, today: date, markdown: str, answer: dict, result, baseline: dict, stats: dict) -> None:
    with conn.cursor() as cur:
        cur.execute("""
            INSERT INTO briefings (briefing_date, markdown, content, provider, model, fallback_reason, signal_baseline, stats)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (briefing_date) DO UPDATE SET
                created_at = NOW(), markdown = EXCLUDED.markdown, content = EXCLUDED.content,
                provider = EXCLUDED.provider, model = EXCLUDED.model, fallback_reason = EXCLUDED.fallback_reason,
                signal_baseline = EXCLUDED.signal_baseline, stats = EXCLUDED.stats;
        """, (today, markdown, json.dumps(answer), result.provider, result.model, result.fallback_reason,
              json.dumps(baseline), json.dumps(stats)))
    conn.commit()


def main(argv: Optional[list] = None) -> None:
    from app.ingestion.agentic import connect
    from app.llm import generate, trusted

    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--dry-run", action="store_true", help="print the briefing; store and save nothing")
    args = parser.parse_args(argv)

    now = datetime.now(timezone.utc)
    today = datetime.now().date()
    conn = connect()
    try:
        with conn.cursor() as cur:
            for statement in SCHEMA_STATEMENTS:
                cur.execute(statement)
        conn.commit()

        previous = last_briefing(conn)
        if previous:
            since = max(previous[0], now - timedelta(hours=MAX_WINDOW_HOURS))
            baseline = previous[1]
        else:
            since, baseline = now - timedelta(hours=DEFAULT_WINDOW_HOURS), {}

        from app import dataset_changes
        series = load_series(conn)
        moves = find_moves(series, baseline)
        facts, unreadable = dataset_changes.snapshot(conn)
        for change in dataset_changes.changes((baseline or {}).get(DATASETS_KEY, {}), facts):
            moves.append({"signal": change["sector"], "kind": "dashboard", **change})
        # Dashboard changes first, notable ones at the top, so the model sees them first.
        moves.sort(key=lambda m: (m.get("kind") != "dashboard", not m.get("notable")))
        for n, move in enumerate(moves, 1):
            move["id"] = f"d{n}"
        health = load_health(conn)

        if news_agent_recent(conn):
            raw, failures = load_stored_news(conn, since), []
            news = raw[:MAX_ITEMS_FOR_MODEL]
        else:
            raw, failures = fetch_news(load_feeds(), since, now)
            news = merge_duplicates(raw)[:MAX_ITEMS_FOR_MODEL]
        for n, item in enumerate(news, 1):
            item["id"] = f"n{n}"
        podcasts = []
        for kind, medium in MEDIA.items():
            group = load_podcasts(conn, since, kind)
            for n, episode in enumerate(group, 1):
                episode["id"] = f"{medium['prefix']}{n}"
            podcasts += group

        result = generate(build_prompt(news, moves, today, podcasts), system=SYSTEM, task="daily briefing",
                          schema=RESPONSE_SCHEMA, public=True)
        answer, dropped = check_answer(result.data or {}, news, moves, podcasts)
        if result.provider == "claude":
            written_by = f"Written by Claude ({result.model})."
        elif result.provider == "codex":
            written_by = f"Written by Codex ({result.model}) because Claude Code was unavailable ({result.fallback_reason})."
        elif result.provider == "gemini":
            written_by = f"Written by Gemini because Claude Code and Codex were unavailable ({result.fallback_reason})."
        else:
            written_by = (f"Written by the local model {result.model} because Claude Code was unavailable "
                          f"({result.fallback_reason}). Expect weaker judgement than usual.")
        markdown = render(today, answer, news, moves, health, failures, written_by, dropped, podcasts,
                          load_other_episodes(conn, since), load_house_views(conn, since), load_x_posts(conn))
        stats = {
            "window_start": since.isoformat(), "feeds": len(load_feeds()), "feed_failures": failures,
            "items_fetched": len(raw), "items_after_merge": len(news), "moves": len(moves),
            "dashboard_changes": sum(1 for m in moves if m.get("kind") == "dashboard"),
            "datasets_unreadable": unreadable,
            "podcasts": sum(1 for e in podcasts if e["kind"] == "podcast_episode"),
            "newsletters": sum(1 for e in podcasts if e["kind"] == "newsletter_post"),
            "reports": sum(1 for e in podcasts if e["kind"] == "report"),
            "dropped": dropped, "cost_usd_equivalent": result.cost_usd_equivalent,
        }

        if args.dry_run:
            print(markdown)
            print(json.dumps({k: v for k, v in stats.items() if k != "feed_failures"}, indent=2), file=sys.stderr)
            return
        new_baseline = baseline_of(series)
        new_baseline[DATASETS_KEY] = {k: dataset_changes.stored(f) for k, f in facts.items()}
        store(conn, today, markdown, answer, result, new_baseline, stats)
        if trusted(result):
            try:
                from app.public_briefing import publish_automatically
                print(publish_automatically(conn, today, markdown, answer["headline"], f"{result.provider} ({result.model})"))
            except Exception as exc:  # noqa: BLE001 - the private briefing must still be saved
                conn.rollback()
                print(f"Warning: the briefing was not published to the website: {exc}", file=sys.stderr)
        else:
            print("Written by the local model, so not published to the website.", file=sys.stderr)
    finally:
        conn.close()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUTPUT_DIR / f"{today.isoformat()}.md"
    path.write_text(markdown)
    print(f"Briefing saved to {path}: {len(answer['news'])} news items, {len(moves)} data moves, "
          f"written by {result.provider}.")


if __name__ == "__main__":
    main()
