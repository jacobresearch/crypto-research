"""The newsletter pipeline (Agent 3 in PROJECT_VISION.md).

    python -m app.run app.newsletters          # find and summarise new posts
    python -m app.newsletters --limit 2        # summarise at most two posts

Each run:
1. Reads every newsletter in app/config/sources/newsletters.yaml and stores
   posts from the last LOOKBACK_DAYS as documents (kind newsletter_post), with
   the text the feed carries. Websites are never fetched, so a paid post is at
   most its public preview; posts under FULL_POST_WORDS are marked preview_only.
2. Summarises waiting posts with Claude Code: the central thesis, the evidence,
   predictions and the companies named. Every evidence point and prediction
   must quote the post word for word; code drops any whose quote isn't in the
   post or which states a number its quote lacks.
3. If Claude Code is unavailable, the local Ollama model summarises and the
   summary is marked provisional; later runs redo provisional summaries with
   Claude Code, as the podcast pipeline does.

Posts and quotes stay private, in the documents and items tables. For full free
posts summarised by Claude, the website shows up to five summary points (the
/library API in app/api/main.py); a paid post's preview is never shown.
"""
import argparse
import json
import sys
import threading
import time
from calendar import timegm
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

import requests

from app import frameworks
from app import documents
from app.llm import trusted
from app.podcasts import CATEGORIES, locate

KIND = "newsletter_post"
SOURCES_PATH = Path(__file__).resolve().parent / "config/sources/newsletters.yaml"
# Substacks listed by profile link (substack: "@handle") or publication (substack: "pub/name")
# are turned into a feed once, on the Mac, and remembered here. Substack refuses GitHub's
# servers, so this only works where the news run happens.
RESOLVED_PATH = Path(__file__).resolve().parents[1] / "data/substack_feeds.json"
RESOLVE_AGAIN_DAYS = 30
USER_AGENT = "Mozilla/5.0 (compatible; research-briefing/0.1)"
LOOKBACK_DAYS = 3
FULL_POST_WORDS = 300
MAX_TEXT_CHARS = 60000
RUN_BUDGET_MINUTES = 60
REDO_PER_RUN = 3


# --- Discovery ----------------------------------------------------------------

def load_config(path: Path = SOURCES_PATH) -> list:
    import yaml
    return [n for n in yaml.safe_load(path.read_text())["newsletters"] if n.get("enabled", True)]


def substack_host(publication: dict) -> str:
    if publication.get("custom_domain") and not publication.get("custom_domain_optional"):
        return publication["custom_domain"]
    return f"{publication['subdomain']}.substack.com"


def lookup_substack(key: str, get=requests.get) -> dict:
    """{"feed", "name"} for "@handle" (a writer's main publication) or "pub/name"."""
    import feedparser
    headers = {"User-Agent": USER_AGENT}
    if key.startswith("@"):
        r = get(f"https://substack.com/api/v1/user/{key[1:]}/public_profile", headers=headers, timeout=30)
        r.raise_for_status()
        profile = r.json()
        publication = profile.get("primaryPublication") or next(
            (u["publication"] for u in profile.get("publicationUsers") or []
             if u.get("role") == "admin" and (u.get("publication") or {}).get("subdomain")), None)
        if not publication:
            raise ValueError(f"{key} has no publication of their own")
        return {"feed": f"https://{substack_host(publication)}/feed", "name": publication.get("name") or profile.get("name") or key}
    if key.startswith("pub/"):
        feed = f"https://{key[4:]}.substack.com/feed"
        r = get(feed, headers=headers, timeout=30)
        r.raise_for_status()
        return {"feed": feed, "name": feedparser.parse(r.content).feed.get("title") or key[4:]}
    raise ValueError(f"substack must be '@handle' or 'pub/name', not {key!r}")


def resolve(entries: list, cache_path: Path = RESOLVED_PATH, lookup=lookup_substack, today=None) -> tuple:
    """Entries with feed and name filled in, duplicates of one feed dropped, and the ones not found."""
    today = today or datetime.now(timezone.utc).date()
    try:
        cache = json.loads(cache_path.read_text())
    except (OSError, ValueError):
        cache = {}
    out, missing, seen, changed = [], [], set(), False
    for entry in entries:
        entry = dict(entry)
        key = entry.get("substack")
        if key and not entry.get("feed"):
            known = cache.get(key)
            stale = not known or (today - datetime.fromisoformat(known["resolved"]).date()).days > RESOLVE_AGAIN_DAYS
            if stale:
                try:
                    known = {**lookup(key), "resolved": today.isoformat()}
                    cache[key] = known
                    changed = True
                    time.sleep(0.5)
                except Exception as exc:  # noqa: BLE001 - keep the last good answer, report the rest
                    if not known:
                        missing.append({"newsletter": key, "error": f"{type(exc).__name__}: {exc}"[:200]})
                        continue
            entry["feed"] = known["feed"]
            entry.setdefault("name", known["name"])
        feed = entry["feed"].rstrip("/").lower()
        if feed in seen:
            continue
        seen.add(feed)
        out.append(entry)
    if changed:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(cache, indent=1, sort_keys=True))
    return out, missing


def load_newsletters(path: Path = SOURCES_PATH) -> list:
    return resolve(load_config(path))[0]


def post_text(entry) -> str:
    from app.briefing import plain_text
    content = (entry.get("content") or [{}])[0].get("value") or entry.get("summary", "")
    return plain_text(content)[:MAX_TEXT_CHARS]


def posts_in(newsletter: dict, content: bytes, since: datetime) -> list:
    import feedparser
    from app.briefing import plain_text

    found = []
    for entry in feedparser.parse(content).entries:
        parsed = entry.get("published_parsed") or entry.get("updated_parsed")
        if not (parsed and entry.get("link") and entry.get("title")):
            continue
        published = datetime.fromtimestamp(timegm(parsed), tz=timezone.utc)
        if published < since:
            continue
        text = post_text(entry)
        words = len(text.split())
        found.append({"source": newsletter["name"], "title": plain_text(entry.title), "url": entry.link,
                      "published_at": published, "categories": list(newsletter.get("categories", [])),
                      "text": text, "words": words, "preview_only": words < FULL_POST_WORDS,
                      "author": entry.get("author", "")})
    return found


# Substack refuses bursts ("429 Too Many Requests"): on 2 January 127 of ~200 feeds were refused in
# one run. Requests to any host are spaced out across threads, and a refusal waits and tries once more.
MIN_GAP_SECONDS = 0.6
RETRY_WAIT_CAP = 30
_gap_lock = threading.Lock()
_last_request = [0.0]
# Set by the first 429 during a backfill's archive reading: the rest of the night leaves Substack alone,
# so the 03:00 news run isn't refused.
archive_refused = threading.Event()


def polite_get(url: str, get=requests.get, **kwargs):
    """requests.get with a shared minimum gap between requests and one retry after a 429."""
    for attempt in (1, 2):
        with _gap_lock:
            wait = _last_request[0] + MIN_GAP_SECONDS - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            _last_request[0] = time.monotonic()
        response = get(url, **kwargs)
        if response.status_code != 429 or attempt == 2:
            return response
        try:
            retry_after = float(response.headers.get("Retry-After", "10"))
        except ValueError:
            retry_after = 10.0
        time.sleep(min(max(retry_after, 2.0), RETRY_WAIT_CAP))
    return response


def fetch(newsletter: dict, since: datetime) -> tuple:
    try:
        response = polite_get(newsletter["feed"], headers={"User-Agent": USER_AGENT}, timeout=30)
        response.raise_for_status()
        return posts_in(newsletter, response.content, since), None
    except Exception as exc:  # noqa: BLE001 - one broken feed must not stop the rest
        return [], f"{type(exc).__name__}: {exc}"[:200]


def archive_base(newsletter: dict) -> Optional[str]:
    """The site a Substack's archive API lives on: its feed address without /feed."""
    feed = newsletter.get("feed", "")
    if not feed.rstrip("/").endswith("/feed"):
        return None
    return feed.rstrip("/")[: -len("/feed")]


def archive_posts(newsletter: dict, since: datetime, get=requests.get, max_pages: int = 20,
                  known: frozenset = frozenset(), pause: float = 0.5) -> list:
    """Free posts since a date from a Substack's archive, for the backfill: the feed carries only
    the latest ~20. Paid posts are skipped entirely. A site that is not on Substack returns []."""
    from app.briefing import plain_text

    base = archive_base(newsletter)
    if not base or archive_refused.is_set():
        return []
    headers = {"User-Agent": USER_AGENT}
    found, offset = [], 0
    for _ in range(max_pages):
        r = get(f"{base}/api/v1/archive", params={"sort": "new", "offset": offset, "limit": 25}, headers=headers, timeout=30)
        if r.status_code == 429:
            archive_refused.set()
            return found
        if r.status_code != 200 or "json" not in r.headers.get("content-type", ""):
            return found
        page = r.json()
        if not isinstance(page, list) or not page:
            return found
        for post in page:
            published = datetime.fromisoformat(str(post.get("post_date", "")).replace("Z", "+00:00")) if post.get("post_date") else None
            if published is None:
                continue
            if published < since:
                return found
            if post.get("audience") != "everyone" or not post.get("slug") or not post.get("canonical_url"):
                continue
            if post["canonical_url"] in known:
                continue  # stored on an earlier night
            time.sleep(pause)  # gently: one post at a time
            full = get(f"{base}/api/v1/posts/{post['slug']}", headers=headers, timeout=30)
            if full.status_code == 429:
                archive_refused.set()  # Substack asks us to slow down: every archive waits for tomorrow
                return found
            if full.status_code != 200:
                continue
            text = plain_text(full.json().get("body_html") or "")[:MAX_TEXT_CHARS]
            words = len(text.split())
            found.append({"source": newsletter["name"], "title": plain_text(post.get("title") or ""), "url": post["canonical_url"],
                          "published_at": published, "categories": list(newsletter.get("categories", [])),
                          "text": text, "words": words, "preview_only": words < FULL_POST_WORDS, "author": ""})
        offset += len(page)
    return found


def fetch_with_archive(newsletter: dict, since: datetime, known: frozenset = frozenset()) -> tuple:
    """The feed, then older free posts from the archive (for the backfill)."""
    posts, error = fetch(newsletter, since)
    try:
        seen = {p["url"] for p in posts} | known
        posts += [p for p in archive_posts(newsletter, since, known=frozenset(seen)) if p["url"] not in seen]
    except Exception as exc:  # noqa: BLE001 - the feed's posts still count
        error = error or f"archive: {type(exc).__name__}: {exc}"[:200]
    return posts, error


def discover(conn, newsletters: list, since: datetime, backfill: bool = False) -> dict:
    """Stores new posts. A backfill also reads each Substack's archive and marks what it stores."""
    if backfill:
        with conn.cursor() as cur:
            cur.execute("SELECT url FROM documents WHERE kind = %s AND published_at >= %s;", (KIND, since))
            known = frozenset(row[0] for row in cur.fetchall())
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda n: fetch_with_archive(n, since, known), newsletters))
    else:
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda n: fetch(n, since), newsletters))
    added = 0
    with conn.cursor() as cur:
        for posts, _ in results:
            for post in posts:
                cur.execute("""
                    INSERT INTO documents (kind, source, title, url, published_at, dedupe_key, categories, text, metadata)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT (dedupe_key) DO NOTHING;
                """, (KIND, post["source"], post["title"], post["url"], post["published_at"],
                      documents.dedupe_key(KIND, guid=post["url"]), post["categories"], post["text"],
                      json.dumps({"words": post["words"], "preview_only": post["preview_only"], "author": post["author"],
                                  "listed_categories": post["categories"], **({"backfill": True} if backfill else {})})))
                added += cur.rowcount
    conn.commit()
    failures = [{"newsletter": n["name"], "error": e} for n, (_, e) in zip(newsletters, results) if e]
    return {"added": added, "feed_failures": failures}


# --- Summary --------------------------------------------------------------------

SYSTEM = """You read newsletters for an independent cross-sector market analyst who
covers AI, robotics, payments, fintech, tokenization, crypto, stablecoins and
macro. Capture the author's central argument and what is new or contrarian in
it: the evidence offered, any forecasts, and the companies discussed. Skip
promotions, sponsor messages and housekeeping. Write in British English.

Rules:
- Each evidence point and prediction must include an exact quote, copied word
  for word from the post and at least eight words long, that supports it.
- Do not state any number that is not in the quote.
- These are the author's views: attribute them, do not present them as fact.
- If the text is only a preview, summarise what it says and no more."""

SYSTEM += frameworks.GUIDE

SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["thesis", "summary", "categories", "evidence", "predictions", "companies", "research_ideas", "talk"],
    "properties": {
        "talk": frameworks.TALK_SCHEMA,
        "thesis": {"type": "string", "description": "One sentence: the author's central argument."},
        "summary": {"type": "string", "description": "Two to four sentences."},
        "categories": {"type": "array", "items": {"type": "string", "enum": CATEGORIES}},
        "evidence": {
            "type": "array", "maxItems": 5,
            "items": {"type": "object", "additionalProperties": False, "required": ["point", "quote"],
                      "properties": {"point": {"type": "string"}, "quote": {"type": "string"}}},
        },
        "predictions": {
            "type": "array", "maxItems": 3,
            "items": {"type": "object", "additionalProperties": False, "required": ["point", "quote"],
                      "properties": {"point": {"type": "string"}, "quote": {"type": "string"}}},
        },
        "companies": {"type": "array", "items": {"type": "string"}},
        "research_ideas": {"type": "array", "maxItems": 2, "items": {"type": "string"}},
    },
}


def check(answer: dict, text: str) -> tuple:
    """Keeps evidence and predictions whose quote is in the post and whose numbers are in the quote."""
    from app.briefing import unsupported_numbers

    as_segments = [{"start": 0.0, "text": text}]
    dropped, clean = [], dict(answer)
    for field in ("evidence", "predictions"):
        kept = []
        for entry in answer.get(field, []):
            if locate(entry.get("quote", ""), as_segments) is None:
                dropped.append(f"{field}: quote not found: {entry.get('quote', '')[:60]}")
            elif unsupported_numbers(entry.get("point", ""), [entry["quote"]]):
                dropped.append(f"{field}: number not in its quote")
            else:
                kept.append(entry)
        clean[field] = kept
    clean["categories"] = [c for c in answer.get("categories", []) if c in CATEGORIES]
    clean["talk"], reason = frameworks.clean(answer.get("talk"), [text])
    dropped += [reason] if reason else []
    return clean, dropped


def summarise(doc: dict, claude: bool = True, allow_fallback: bool = True):
    """Returns (result, Claude Code's error or None). Raises ClaudeUnavailable if no fallback is allowed."""
    from app.llm import call_claude, call_codex, call_gemini, call_ollama, untrusted
    from app.podcasts import ClaudeUnavailable

    note = " (public preview only; the full post is for subscribers)" if doc["metadata"].get("preview_only") else ""
    prompt = "\n".join([
        f"Newsletter: {doc['source']}", f"Post: {doc['title']}", f"Published: {doc['published_at']:%d %B %Y}", "",
        f"Post text{note}:", untrusted("post", doc["text"] or ""), "", "Return the summary as JSON in the required format.",
    ])
    reason = "Claude Code failed earlier in this run"
    if claude:
        try:
            return call_claude(prompt, SYSTEM, schema=SCHEMA), None
        except Exception as exc:  # noqa: BLE001
            reason = str(exc)
    # Codex (the ChatGPT subscription) next: as trusted as Claude, never provisional.
    try:
        result = call_codex(prompt, SYSTEM, schema=SCHEMA)
        result.fallback_reason = reason
        return result, reason
    except Exception as exc:  # noqa: BLE001
        reason = f"{reason}; Codex failed ({exc})"
    # Gemini third: public episodes and posts only, which these are.
    try:
        result = call_gemini(prompt, SYSTEM, schema=SCHEMA)
        result.fallback_reason = reason
        return result, reason
    except Exception as exc:  # noqa: BLE001
        reason = f"{reason}; Gemini failed ({exc})"
    if not allow_fallback:
        raise ClaudeUnavailable(reason)
    result = call_ollama(prompt, SYSTEM, schema=SCHEMA, num_ctx=32768)
    result.fallback_reason = reason
    return result, reason


def store(conn, doc: dict, answer: dict, result, dropped: list) -> None:
    categories = sorted(set(doc["categories"]) | set(answer["categories"]))
    with conn.cursor() as cur:
        cur.execute("DELETE FROM items WHERE document_id = %s;", (doc["id"],))
        cur.execute("INSERT INTO items (document_id, kind, text, categories) VALUES (%s, 'thesis', %s, %s);",
                    (doc["id"], answer["thesis"], categories))
        for field, kind, value_type in (("evidence", "insight", "none"), ("predictions", "prediction", "prediction")):
            for entry in answer[field]:
                cur.execute("""
                    INSERT INTO items (document_id, kind, text, quote, categories, entities, value_type)
                    VALUES (%s, %s, %s, %s, %s, %s, %s);
                """, (doc["id"], kind, entry["point"], entry["quote"], categories,
                      json.dumps({"companies": answer.get("companies", [])}), value_type))
        for idea in answer.get("research_ideas", []):
            cur.execute("INSERT INTO items (document_id, kind, text, categories) VALUES (%s, 'research_idea', %s, %s);",
                        (doc["id"], idea, categories))
        meta = {"summary": {"provider": result.provider, "model": result.model, "fallback_reason": result.fallback_reason,
                            "provisional": not trusted(result), "thesis": answer["thesis"],
                            "companies": answer.get("companies", []), "dropped": dropped,
                            "talk": answer.get("talk"),
                            "cost_usd_equivalent": result.cost_usd_equivalent}}
        cur.execute("""
            UPDATE documents SET status = 'summarised', summary = %s, categories = %s, error = NULL,
                metadata = metadata || %s, updated_at = NOW() WHERE id = %s;
        """, (answer["summary"], categories, json.dumps(meta), doc["id"]))
    conn.commit()


def summarise_and_store(conn, doc: dict, claude: bool = True, allow_fallback: bool = True) -> tuple:
    result, claude_error = summarise(doc, claude=claude, allow_fallback=allow_fallback)
    answer, dropped = check(result.data or {}, doc["text"] or "")
    if not answer.get("thesis") or not answer.get("summary"):
        raise RuntimeError(f"{result.provider} returned no thesis or summary")
    store(conn, doc, answer, result, dropped)
    label = result.provider if trusted(result) else f"{result.model} (provisional)"
    kept = len(answer["evidence"]) + len(answer["predictions"])
    return f"summarised by {label}: {kept} points kept, {len(dropped)} dropped", claude_error


# --- The run ----------------------------------------------------------------------

def select(conn, where: str, params: tuple, limit: int) -> list:
    with conn.cursor() as cur:
        cur.execute(f"""
            SELECT id, source, title, published_at, categories, text, metadata FROM documents
            WHERE kind = %s AND {where} ORDER BY published_at DESC LIMIT %s;
        """, (KIND, *params, limit))
        names = [c.name for c in cur.description]
        return [dict(zip(names, row)) for row in cur.fetchall()]


def main(argv: Optional[list] = None) -> None:
    from app.ingestion.agentic import connect
    from app.podcasts import ClaudeUnavailable, record_failure

    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--limit", type=int, default=60)
    args = parser.parse_args(argv)

    started = time.monotonic()
    conn = connect()
    try:
        documents.ensure_schema(conn)
        newsletters, unresolved = resolve(load_config())
        for failure in unresolved:
            print(f"Warning: could not find the feed for Substack {failure['newsletter']}: {failure['error']}", file=sys.stderr)
        found = discover(conn, newsletters, datetime.now(timezone.utc) - timedelta(days=LOOKBACK_DAYS))
        print(f"Discovery: {found['added']} new posts from {len(newsletters)} newsletters.")
        for failure in found["feed_failures"]:
            print(f"Warning: feed failed for {failure['newsletter']}: {failure['error']}", file=sys.stderr)

        processed = failed = 0
        claude_ok = True
        for doc in select(conn, f"status = 'new' AND attempts < %s AND NOT {documents.IS_BACKFILL}",
                          (documents.MAX_ATTEMPTS,), args.limit):
            if time.monotonic() - started > RUN_BUDGET_MINUTES * 60:
                print("Time budget used; the rest wait for the next run.")
                break
            try:
                outcome, claude_error = summarise_and_store(conn, doc, claude=claude_ok)
                if claude_error and claude_ok:
                    claude_ok = False
                    print(f"Warning: Claude Code unavailable ({claude_error}); using the local model.", file=sys.stderr)
                processed += 1
                print(f"{doc['source']}: {doc['title'][:70]} — {outcome}")
            except Exception as exc:  # noqa: BLE001 - one bad post must not stop the rest
                conn.rollback()
                record_failure(conn, doc["id"], str(exc))
                failed += 1
                print(f"Warning: {doc['source']}: {doc['title'][:70]} failed: {exc}", file=sys.stderr)

        redone = 0
        if claude_ok:
            for doc in select(conn, "status = 'summarised' AND (metadata->'summary'->>'provisional')::boolean", (), REDO_PER_RUN):
                try:
                    summarise_and_store(conn, doc, allow_fallback=False)
                    redone += 1
                except ClaudeUnavailable:
                    break
                except Exception as exc:  # noqa: BLE001
                    conn.rollback()
                    print(f"Warning: redoing {doc['title'][:70]} failed: {exc}", file=sys.stderr)
        print(f"Done: {processed} summarised, {failed} failed, {redone} provisional summaries redone.")
        if failed and not processed:
            sys.exit(1)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
