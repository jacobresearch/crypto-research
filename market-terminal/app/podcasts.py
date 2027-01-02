"""The podcast pipeline (Agent 1 in PROJECT_VISION.md).

    python -m app.run app.podcasts                 # find, transcribe and summarise new episodes
    python -m app.podcasts --discover-only         # only list new episodes in the database
    python -m app.podcasts --limit 1               # process at most one episode

Each run:
1. Reads every show in app/config/sources/podcasts.yaml and stores episodes from
   the last LOOKBACK_DAYS as documents. The same episode carried by two feeds
   (for example a show and its network) is stored once.
2. Screens new episodes with the local model from their title and description (see
   Screening); only relevant ones go on.
3. Works through waiting episodes, newest first, until the time budget is used:
   downloads the audio, transcribes it with Whisper (pipeline/scripts/transcribe.py),
   deletes the audio, and summarises the transcript.
4. A summary is checked before it is stored: every insight must quote the
   transcript word for word, code finds the quote and its timestamp, and any
   insight whose quote isn't found or which states a number its quote lacks is
   dropped.

Summaries use Claude Code. If it is unavailable (for example out of usage), the
local Ollama model summarises straight away and the summary is marked
provisional. Later runs redo provisional summaries with Claude Code once it is
available again, up to REDO_PER_RUN at a time.

Transcripts stay private: in the documents table and pipeline/transcripts/.
Audio is deleted once transcribed.
"""
import argparse
import json
import re
import subprocess
import sys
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

ROOT = Path(__file__).resolve().parents[1]
PIPELINE = ROOT.parent / "pipeline"
SHOWS_PATH = ROOT / "app/config/sources/podcasts.yaml"
AUDIO_DIR = PIPELINE / "audio"
TRANSCRIPT_DIR = PIPELINE / "transcripts"
WHISPER_PYTHON = PIPELINE / ".venv/bin/python"
TRANSCRIBE_SCRIPT = PIPELINE / "scripts/transcribe.py"

KIND = "podcast_episode"
USER_AGENT = "Mozilla/5.0 (compatible; research-briefing/0.1)"
LOOKBACK_DAYS = 3
SAME_EPISODE_DAYS = 3
RUN_BUDGET_MINUTES = 50
MAX_AUDIO_BYTES = 600 * 1024 * 1024
TRANSCRIBE_TIMEOUT_SECONDS = 3600
REDO_PER_RUN = 5
MIN_QUOTE_WORDS = 6
OLLAMA_CONTEXT = 32768

CATEGORIES = ["macro", "ai", "robotics", "crypto", "stablecoins", "tokenization", "fintech",
              "payments", "cybersecurity", "technology", "quantum-computing", "space-economy",
              "biotech", "energy"]


# --- Discovery -------------------------------------------------------------------

# Shows listed with `search:` instead of a feed are looked up in Apple's podcast directory on
# the Mac (the cloud can't reach it) and remembered here, checked again every RESOLVE_AGAIN_DAYS.
RESOLVED_PATH = ROOT / "data/podcast_feeds.json"
RESOLVE_AGAIN_DAYS = 30
APPLE_SEARCH = "https://itunes.apple.com/search"


def _words(text: str) -> set:
    return set(re.sub(r"[^a-z0-9 ]+", " ", (text or "").lower()).split()) - {"the", "podcast", "show", "with", "a", "by", "and", "&"}


def pick_show(results: list, search: str, publisher: str = "") -> Optional[dict]:
    """The directory result that is this show: every word of the search in its title (or the
    title's words all in the search), preferring the publisher given, then the latest episode."""
    want, hint = _words(search), _words(publisher)
    matches = []
    for r in results:
        title = _words(r.get("collectionName", ""))
        if not r.get("feedUrl") or not title or not (want <= title or title <= want):
            continue
        artist = _words(r.get("artistName", ""))
        matches.append((bool(hint and hint & artist), r.get("releaseDate", ""), r))
    if not matches:
        return None
    matches.sort(key=lambda m: (m[0], m[1]), reverse=True)
    return matches[0][2]


def lookup_show(search: str, publisher: str = "", get=requests.get) -> dict:
    r = get(APPLE_SEARCH, params={"term": search, "entity": "podcast", "limit": 25},
            headers={"User-Agent": USER_AGENT}, timeout=30)
    r.raise_for_status()
    found = pick_show(r.json().get("results", []), search, publisher)
    if not found:
        raise LookupError(f"no podcast called {search!r} in Apple's directory")
    return {"feed": found["feedUrl"], "title": found.get("collectionName", ""), "artist": found.get("artistName", ""),
            "last_episode": (found.get("releaseDate") or "")[:10]}


def resolve_feeds(shows: list, cache_path: Path = RESOLVED_PATH, lookup=lookup_show, today=None) -> tuple:
    """Shows with a feed filled in, and the ones that could not be found."""
    today = today or datetime.now(timezone.utc).date()
    try:
        cache = json.loads(cache_path.read_text())
    except (OSError, ValueError):
        cache = {}
    out, missing, changed = [], [], False
    for show in shows:
        show = dict(show)
        if not show.get("feed"):
            key = show.get("search") or show.get("name")
            known = cache.get(key)
            if not known or (today - datetime.fromisoformat(known["resolved"]).date()).days > RESOLVE_AGAIN_DAYS:
                try:
                    known = {**lookup(key, show.get("publisher", "")), "resolved": today.isoformat()}
                    cache[key], changed = known, True
                    time.sleep(0.5)
                except Exception as exc:  # noqa: BLE001 - keep the last good answer, report the rest
                    if not known:
                        missing.append({"show": show.get("name"), "error": f"{type(exc).__name__}: {exc}"[:200]})
                        continue
            show["feed"] = known["feed"]
        out.append(show)
    if changed:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(cache, indent=1, sort_keys=True))
    return out, missing


def load_shows(path: Path = SHOWS_PATH) -> list:
    import yaml
    shows = [s for s in yaml.safe_load(path.read_text())["podcasts"] if s.get("enabled", True)]
    for show in shows:
        if not show.get("feed") and not show.get("search"):
            raise ValueError(f"{show.get('name')} has no feed or search")
    found, missing = resolve_feeds(shows)
    for m in missing:
        print(f"Warning: podcast not found: {m['show']} ({m['error']})", file=sys.stderr)
    return found


def audio_url(entry) -> Optional[str]:
    for link in entry.get("links", []):
        if link.get("rel") == "enclosure" and (link.get("type", "").startswith("audio") or not link.get("type")):
            return link.get("href")
    return None


def duration_seconds(entry) -> Optional[int]:
    raw = str(entry.get("itunes_duration") or "")
    try:
        total = 0.0
        for part in raw.split(":"):
            total = total * 60 + float(part)
        return int(total) or None
    except ValueError:
        return None


# --- Screening -------------------------------------------------------------------------
# Before any audio is downloaded, the local model scores each new episode's relevance from its
# show, title and description. Only RELEVANT episodes are transcribed and summarised; the rest
# are kept as 'skipped', listed by title and link in the briefing's "other episodes". Whisper
# and Claude time go to what matters. The scores are private triage, never published text.
# A show with `screen: false` is always transcribed. If screening fails, episodes wait
# unscored and are transcribed as before, so a local-model outage never loses an episode.

RELEVANT = 4
SCREEN_BATCH = 40

SCREEN_SYSTEM = """You screen new podcast episodes for an independent analyst who covers AI,
robotics, crypto, stablecoins, tokenization, fintech, payments, quantum computing,
cybersecurity, the space economy, biotech, energy and macro (rates, credit, markets, private
capital). Score each episode's relevance from its show, title and description:
5 = directly about these sectors with substance an analyst could use (data, deals, company
    strategy, market structure, an expert interview on the subject);
4 = clearly useful context for them;
3 = loosely related (general business, careers, broad politics);
2 = mostly off-topic (sport, lifestyle, personal finance tips); 1 = unrelated.
Judge the episode, not the show: a crypto show's episode about fitness scores 1 or 2."""

SCREEN_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["items"],
    "properties": {"items": {"type": "array", "items": {
        "type": "object", "additionalProperties": False, "required": ["id", "score"],
        "properties": {"id": {"type": "string"}, "score": {"type": "integer", "minimum": 1, "maximum": 5}}}}},
}


def screen(conn, always: frozenset = frozenset()) -> tuple:
    """Scores up to SCREEN_BATCH unscored new episodes; marks those below RELEVANT skipped.
    Returns (scored, kept). Episodes of shows in `always` are kept without scoring."""
    from app.llm import call_ollama, untrusted

    with conn.cursor() as cur:
        cur.execute("""
            SELECT id, source, title, metadata->>'description' FROM documents
            WHERE kind = %s AND status = 'new' AND NOT (metadata ? 'relevance')
            ORDER BY published_at DESC LIMIT %s;
        """, (KIND, SCREEN_BATCH))
        waiting = cur.fetchall()
    if not waiting:
        return 0, 0
    keep_always = [row for row in waiting if row[1] in always]
    to_score = [row for row in waiting if row[1] not in always]
    scores = {}
    if to_score:
        prompt = ["Score each episode. Return one entry per episode, using its ID.", ""]
        for n, (_, source, title, description) in enumerate(to_score, 1):
            prompt += [f"[e{n}] {source}", untrusted(f"e{n}", f"{title}\n{(description or '')[:600]}")]
        try:
            answer = call_ollama("\n".join(prompt), SCREEN_SYSTEM, schema=SCREEN_SCHEMA).data or {}
            scores = {e["id"]: e["score"] for e in answer.get("items", []) if isinstance(e.get("score"), int)}
        except Exception as exc:  # noqa: BLE001 - unscored episodes are transcribed as before
            print(f"Warning: podcast screening failed: {exc}", file=sys.stderr)
    kept = 0
    with conn.cursor() as cur:
        for doc_id, *_ in keep_always:
            cur.execute("UPDATE documents SET metadata = metadata || %s WHERE id = %s;",
                        (json.dumps({"relevance": None, "screen": "always"}), doc_id))
            kept += 1
        for n, (doc_id, *_rest) in enumerate(to_score, 1):
            score = scores.get(f"e{n}")
            if score is None:
                continue
            keep = score >= RELEVANT
            kept += keep
            cur.execute("""
                UPDATE documents SET metadata = metadata || %s, updated_at = NOW(),
                    status = CASE WHEN %s THEN status ELSE 'skipped' END,
                    error = CASE WHEN %s THEN error ELSE 'Skipped: screened as not relevant' END
                WHERE id = %s;
            """, (json.dumps({"relevance": score}), keep, keep, doc_id))
    conn.commit()
    return len(keep_always) + len(scores), kept


def screen_all(conn, shows: list, max_batches: int = 100) -> tuple:
    """Screens every unscored episode, a batch at a time. Returns (scored, kept)."""
    always = frozenset(s["name"] for s in shows if s.get("screen") is False)
    scored = kept = 0
    for _ in range(max_batches):
        n, k = screen(conn, always)
        if not n:
            break
        scored, kept = scored + n, kept + k
    return scored, kept


def skipped(show: dict, title: str) -> bool:
    """True if the title matches one of the show's skip_titles patterns (case ignored)."""
    return any(re.search(pattern, title, re.IGNORECASE) for pattern in show.get("skip_titles", []))


def episodes_in(show: dict, content: bytes, since: datetime) -> list:
    import feedparser
    from app.briefing import plain_text

    found = []
    for entry in feedparser.parse(content).entries:
        parsed = entry.get("published_parsed") or entry.get("updated_parsed")
        media = audio_url(entry)
        if not (parsed and media and entry.get("title")):
            continue
        published = datetime.fromtimestamp(timegm(parsed), tz=timezone.utc)
        if published < since or skipped(show, plain_text(entry.title)):
            continue
        found.append({
            "source": show["name"],
            "title": plain_text(entry.title),
            "url": entry.get("link") or media,
            "media_url": media,
            "published_at": published,
            "categories": list(show.get("categories", [])),
            "guid": entry.get("id", ""),
            "duration": duration_seconds(entry),
            "publisher": show.get("publisher", ""),
            "description": plain_text(entry.get("summary", ""))[:1500],
        })
    return found


def fetch_show(show: dict, since: datetime) -> tuple:
    try:
        response = requests.get(show["feed"], headers={"User-Agent": USER_AGENT}, timeout=40)
        response.raise_for_status()
        return episodes_in(show, response.content, since), None
    except Exception as exc:  # noqa: BLE001 - one broken feed must not stop the rest
        return [], f"{type(exc).__name__}: {exc}"[:200]


def discover(conn, shows: list, since: datetime, backfill: bool = False) -> dict:
    """Stores new episodes (marked as backfill if asked). Returns counts and the feeds that failed."""
    with ThreadPoolExecutor(max_workers=10) as pool:
        results = list(pool.map(lambda show: fetch_show(show, since), shows))
    added = duplicates = 0
    failures = [{"show": show["name"], "error": error} for show, (_, error) in zip(shows, results) if error]
    with conn.cursor() as cur:
        for found, _ in results:
            for ep in found:
                key = documents.dedupe_key(KIND, ep["media_url"], ep["guid"], ep["title"])
                # The same episode in a second feed usually has the same title, a few hours apart.
                cur.execute("""
                    SELECT 1 FROM documents WHERE dedupe_key = %s OR (
                        kind = %s AND lower(title) = lower(%s)
                        AND published_at BETWEEN %s AND %s)
                    LIMIT 1;
                """, (key, KIND, ep["title"], ep["published_at"] - timedelta(days=SAME_EPISODE_DAYS),
                      ep["published_at"] + timedelta(days=SAME_EPISODE_DAYS)))
                if cur.fetchone():
                    duplicates += 1
                    continue
                metadata = {k: ep[k] for k in ("guid", "duration", "publisher", "description")}
                if backfill:
                    metadata["backfill"] = True
                cur.execute("""
                    INSERT INTO documents (kind, source, title, url, media_url, published_at, dedupe_key, categories, metadata)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT (dedupe_key) DO NOTHING;
                """, (KIND, ep["source"], ep["title"], ep["url"], ep["media_url"], ep["published_at"], key,
                      ep["categories"], json.dumps(metadata)))
                added += cur.rowcount
    conn.commit()
    return {"added": added, "already_stored": duplicates, "feed_failures": failures}


# --- Transcription --------------------------------------------------------------------

def download(url: str, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    size = 0
    with requests.get(url, headers={"User-Agent": USER_AGENT}, stream=True, timeout=120) as response:
        response.raise_for_status()
        with open(path, "wb") as out:
            for chunk in response.iter_content(1 << 20):
                size += len(chunk)
                if size > MAX_AUDIO_BYTES:
                    raise RuntimeError(f"audio is over {MAX_AUDIO_BYTES >> 20} MB")
                out.write(chunk)


def transcribe(doc: dict) -> dict:
    """Downloads, transcribes and deletes the audio. Returns the transcript."""
    audio = AUDIO_DIR / f"{doc['id']}.audio"
    out = TRANSCRIPT_DIR / f"{doc['id']}.json"
    TRANSCRIPT_DIR.mkdir(parents=True, exist_ok=True)
    prompt = f"{doc['source']}, {doc['metadata'].get('publisher', '')}. {doc['title']}."
    try:
        download(doc["media_url"], audio)
        done = subprocess.run(
            [str(WHISPER_PYTHON), "-I", str(TRANSCRIBE_SCRIPT), str(audio), str(out), "--prompt", prompt],
            capture_output=True, text=True, timeout=TRANSCRIBE_TIMEOUT_SECONDS,
        )
        if done.returncode != 0:
            lines = (done.stderr or "").strip().splitlines()
            raise RuntimeError(f"Whisper failed: {lines[-1] if lines else done.returncode}")
    finally:
        audio.unlink(missing_ok=True)
    return json.loads(out.read_text())


def load_segments(doc_id: int) -> list:
    path = TRANSCRIPT_DIR / f"{doc_id}.json"
    return json.loads(path.read_text())["segments"] if path.exists() else []


# --- Summary ---------------------------------------------------------------------

SYSTEM = """You are a research analyst listening to podcasts for an independent
cross-sector market analyst who covers AI, robotics, payments, fintech,
tokenization, crypto, stablecoins and macro. Extract what is genuinely new,
specific or contrarian: forecasts, data points, insider views on industry
economics, disagreements with consensus. Skip small talk, adverts and generic
claims. Write in British English.

Rules:
- Every insight must include an exact quote copied word for word from the
  transcript, at least eight words long, that supports it.
- Do not state any number that is not in the quote.
- Speakers' claims are their views, not facts: attribute them."""

SYSTEM += frameworks.GUIDE

SUMMARY_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["summary", "speakers", "categories", "insights", "research_ideas", "talk"],
    "properties": {
        "talk": frameworks.TALK_SCHEMA,
        "summary": {"type": "string", "description": "Three to five sentences: who spoke and the central argument."},
        "speakers": {"type": "array", "items": {"type": "string"}, "description": "Hosts and guests, with affiliations where stated."},
        "categories": {"type": "array", "items": {"type": "string", "enum": CATEGORIES}},
        "insights": {
            "type": "array", "maxItems": 8,
            "items": {
                "type": "object", "additionalProperties": False,
                "required": ["kind", "point", "speaker", "quote", "companies"],
                "properties": {
                    "kind": {"type": "string", "enum": ["insight", "prediction", "data", "contrarian"]},
                    "point": {"type": "string", "description": "One sentence: the insight, attributed."},
                    "speaker": {"type": "string"},
                    "quote": {"type": "string", "description": "Exact words from the transcript."},
                    "companies": {"type": "array", "items": {"type": "string"}},
                },
            },
        },
        "research_ideas": {"type": "array", "maxItems": 2, "items": {"type": "string"}},
    },
}


def words(text: str) -> list:
    return re.findall(r"[a-z0-9]+(?:'[a-z]+)?", text.lower().replace("’", "'"))


def locate(quote: str, segments: list) -> Optional[float]:
    """The start time of the segment where `quote` begins, or None if it isn't in the transcript.

    Matching ignores case and punctuation. A quote is found if all its words
    appear in order, or failing that, if its first or last eight words do (the
    model sometimes trims a quote's middle).
    """
    quote_words = words(quote)
    if len(quote_words) < MIN_QUOTE_WORDS or not segments:
        return None
    spoken, starts = [], []
    for segment in segments:
        for word in words(segment["text"]):
            spoken.append(word)
            starts.append(segment["start"])
    joined = " " + " ".join(spoken) + " "

    def find(seq):
        position = joined.find(" " + " ".join(seq) + " ")
        if position < 0:
            return None
        return starts[joined[:position + 1].count(" ") - 1]

    for candidate in (quote_words, quote_words[:8], quote_words[-8:]):
        if len(candidate) >= MIN_QUOTE_WORDS:
            found = find(candidate)
            if found is not None:
                return found
    return None


def timestamp(seconds: float) -> str:
    seconds = int(seconds)
    hours, rest = divmod(seconds, 3600)
    return f"{hours}:{rest // 60:02d}:{rest % 60:02d}" if hours else f"{rest // 60}:{rest % 60:02d}"


def transcript_for_model(segments: list, text: str) -> str:
    """The transcript with a [m:ss] marker about every minute, to help the model place quotes."""
    if not segments:
        return text
    out, next_mark = [], 0.0
    for segment in segments:
        if segment["start"] >= next_mark:
            out.append(f"\n[{timestamp(segment['start'])}] ")
            next_mark = segment["start"] + 60
        out.append(segment["text"] + " ")
    return "".join(out).strip()


def check_summary(answer: dict, segments: list) -> tuple:
    """Keeps insights whose quote is in the transcript and whose numbers are in the quote."""
    from app.briefing import unsupported_numbers

    kept, dropped = [], []
    for insight in answer.get("insights", []):
        at = locate(insight.get("quote", ""), segments)
        if at is None:
            dropped.append(f"quote not found: {insight.get('quote', '')[:80]}")
            continue
        missing = unsupported_numbers(insight.get("point", ""), [insight["quote"]])
        if missing:
            dropped.append(f"stated {', '.join(sorted(missing))}, not in its quote")
            continue
        kept.append(dict(insight, seconds=at))
    categories = [c for c in answer.get("categories", []) if c in CATEGORIES]
    talk, reason = frameworks.clean(answer.get("talk"), [" ".join(s.get("text", "") for s in segments)])
    dropped += [reason] if reason else []
    return dict(answer, insights=kept, categories=categories, talk=talk), dropped


class ClaudeUnavailable(RuntimeError):
    """Claude Code gave no answer, and the caller didn't allow the local model."""


def summarise(doc: dict, segments: list, claude: bool = True, allow_fallback: bool = True):
    """Claude Code first (unless claude is False), then Ollama if allowed.

    Returns (result, claude_error or None).
    """
    from app.llm import call_claude, call_codex, call_gemini, call_ollama, untrusted

    prompt = "\n".join([
        f"Show: {doc['source']} ({doc['metadata'].get('publisher', '')})",
        f"Episode: {doc['title']}",
        f"Published: {doc['published_at']:%d %B %Y}",
        "",
        "Episode description:",
        untrusted("description", doc["metadata"].get("description", "")),
        "",
        "Transcript (machine transcription, so names may be misspelt):",
        untrusted("transcript", transcript_for_model(segments, doc["text"])),
        "",
        "Return the summary as JSON in the required format.",
    ])
    reason = "Claude Code failed earlier in this run"
    if claude:
        try:
            return call_claude(prompt, SYSTEM, schema=SUMMARY_SCHEMA), None
        except Exception as exc:  # noqa: BLE001
            reason = str(exc)
    # Codex (the ChatGPT subscription) next: as trusted as Claude, never provisional.
    try:
        result = call_codex(prompt, SYSTEM, schema=SUMMARY_SCHEMA)
        result.fallback_reason = reason
        return result, reason
    except Exception as exc:  # noqa: BLE001
        reason = f"{reason}; Codex failed ({exc})"
    # Gemini third: public episodes and posts only, which these are.
    try:
        result = call_gemini(prompt, SYSTEM, schema=SUMMARY_SCHEMA)
        result.fallback_reason = reason
        return result, reason
    except Exception as exc:  # noqa: BLE001
        reason = f"{reason}; Gemini failed ({exc})"
    if not allow_fallback:
        raise ClaudeUnavailable(reason)
    result = call_ollama(prompt, SYSTEM, schema=SUMMARY_SCHEMA, num_ctx=OLLAMA_CONTEXT)
    result.fallback_reason = reason
    return result, reason


def store_summary(conn, doc: dict, answer: dict, result, dropped: list) -> None:
    categories = sorted(set(doc["categories"]) | set(answer["categories"]))
    with conn.cursor() as cur:
        cur.execute("DELETE FROM items WHERE document_id = %s;", (doc["id"],))
        cur.execute("INSERT INTO items (document_id, kind, text, categories) VALUES (%s, 'summary', %s, %s);",
                    (doc["id"], answer["summary"], categories))
        for insight in answer["insights"]:
            cur.execute("""
                INSERT INTO items (document_id, kind, text, quote, location, categories, entities, value_type)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s);
            """, (doc["id"], insight["kind"], insight["point"], insight["quote"], str(insight["seconds"]),
                  categories, json.dumps({"speaker": insight["speaker"], "companies": insight["companies"]}),
                  "prediction" if insight["kind"] == "prediction" else "none"))
        for idea in answer.get("research_ideas", []):
            cur.execute("INSERT INTO items (document_id, kind, text, categories) VALUES (%s, 'research_idea', %s, %s);",
                        (doc["id"], idea, categories))
        summary_meta = {"provider": result.provider, "model": result.model, "fallback_reason": result.fallback_reason,
                        "provisional": not trusted(result),
                        "speakers": answer.get("speakers", []), "dropped": dropped, "talk": answer.get("talk"),
                        "cost_usd_equivalent": result.cost_usd_equivalent}
        cur.execute("""
            UPDATE documents SET status = 'summarised', summary = %s, categories = %s, error = NULL,
                metadata = metadata || %s, updated_at = NOW()
            WHERE id = %s;
        """, (answer["summary"], categories, json.dumps({"summary": summary_meta}), doc["id"]))
    conn.commit()


# --- The run -------------------------------------------------------------------------

def waiting(conn, limit: int, backfill: bool = False) -> list:
    """Episodes to transcribe or summarise, newest first: the regular queue, or the backfill's."""
    with conn.cursor() as cur:
        cur.execute(f"""
            SELECT id, source, title, media_url, published_at, categories, status, text, metadata, updated_at
            FROM documents
            WHERE kind = %s AND status IN ('new', 'transcribed') AND attempts < %s AND {documents.IS_BACKFILL} = %s
            ORDER BY status = 'transcribed' DESC, published_at DESC LIMIT %s;
        """, (KIND, documents.MAX_ATTEMPTS, backfill, limit))
        names = [c.name for c in cur.description]
        return [dict(zip(names, row)) for row in cur.fetchall()]


def record_failure(conn, doc_id: int, error: str, count_attempt: bool = True) -> None:
    with conn.cursor() as cur:
        cur.execute("""
            UPDATE documents SET error = %s, updated_at = NOW(),
                attempts = attempts + %s,
                status = CASE WHEN attempts + %s >= %s THEN 'failed' ELSE status END
            WHERE id = %s;
        """, (error[:1000], int(count_attempt), int(count_attempt), documents.MAX_ATTEMPTS, doc_id))
    conn.commit()


def still_waiting(conn, doc_id: int) -> bool:
    with conn.cursor() as cur:
        cur.execute("SELECT status IN ('new', 'transcribed') FROM documents WHERE id = %s;", (doc_id,))
        found = cur.fetchone()
    return bool(found and found[0])


def provisional(conn, limit: int) -> list:
    """Episodes summarised by the local model, newest first, to redo with Claude Code."""
    with conn.cursor() as cur:
        cur.execute("""
            SELECT id, source, title, media_url, published_at, categories, status, text, metadata, updated_at
            FROM documents
            WHERE kind = %s AND status = 'summarised' AND (metadata->'summary'->>'provisional')::boolean
            ORDER BY published_at DESC LIMIT %s;
        """, (KIND, limit))
        names = [c.name for c in cur.description]
        return [dict(zip(names, row)) for row in cur.fetchall()]


def summarise_and_store(conn, doc: dict, claude: bool = True, allow_fallback: bool = True) -> tuple:
    """Returns (what happened, Claude Code's error or None)."""
    segments = load_segments(doc["id"])
    result, claude_error = summarise(doc, segments, claude=claude, allow_fallback=allow_fallback)
    answer, dropped = check_summary(result.data or {}, segments)
    if not answer.get("summary"):
        raise RuntimeError(f"{result.provider} returned no summary")
    store_summary(conn, doc, answer, result, dropped)
    label = result.provider if trusted(result) else f"{result.model} (provisional)"
    return f"summarised by {label}: {len(answer['insights'])} insights kept, {len(dropped)} dropped", claude_error


def process(conn, doc: dict, claude: bool = True, allow_fallback: bool = True) -> tuple:
    """Moves one episode as far as it can go. Returns (what happened, Claude Code's error or None)."""
    if not still_waiting(conn, doc["id"]):
        return "skipped: no longer waiting", None
    if doc["status"] == "new":
        transcript = transcribe(doc)
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE documents SET status = 'transcribed', text = %s, updated_at = NOW(),
                    metadata = metadata || %s WHERE id = %s;
            """, (transcript["text"], json.dumps({"transcribed_at": datetime.now(timezone.utc).isoformat(),
                                                   "whisper_model": transcript["model"]}), doc["id"]))
        conn.commit()
        doc = dict(doc, status="transcribed", text=transcript["text"],
                   metadata=dict(doc["metadata"], transcribed_at=datetime.now(timezone.utc).isoformat()))
    return summarise_and_store(conn, doc, claude=claude, allow_fallback=allow_fallback)


def clear_leftover_audio(older_than_hours: int = 6) -> int:
    """Audio is deleted after each transcription; a run stopped part-way can leave a file behind.
    Removes any older than a few hours (so a transcription in progress is never touched)."""
    import time
    removed = 0
    for path in AUDIO_DIR.glob("*.audio*") if AUDIO_DIR.exists() else []:
        if time.time() - path.stat().st_mtime > older_than_hours * 3600:
            path.unlink(missing_ok=True)
            removed += 1
    return removed


def main(argv: Optional[list] = None) -> None:
    from app.ingestion.agentic import connect

    clear_leftover_audio()

    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--discover-only", action="store_true")
    parser.add_argument("--show-feeds", action="store_true",
                        help="look up the shows listed by name and print which feed each matched, then stop")
    parser.add_argument("--limit", type=int, default=50, help="most episodes to process this run")
    args = parser.parse_args(argv)

    if args.show_feeds:
        import yaml
        listed = [x for x in yaml.safe_load(SHOWS_PATH.read_text())["podcasts"] if x.get("search") and x.get("enabled", True)]
        _, missing = resolve_feeds(listed)
        cache = json.loads(RESOLVED_PATH.read_text()) if RESOLVED_PATH.exists() else {}
        for x in listed:
            hit = cache.get(x.get("search") or x["name"])
            print(f"{x['name']}: " + (f"{hit['title']} by {hit['artist']}, last episode {hit['last_episode']}" if hit else "NOT FOUND"))
        return

    started = time.monotonic()
    conn = connect()
    try:
        documents.ensure_schema(conn)
        shows = load_shows()
        found = discover(conn, shows, datetime.now(timezone.utc) - timedelta(days=LOOKBACK_DAYS))
        print(f"Discovery: {found['added']} new episodes, {found['already_stored']} already stored.")
        scored, kept = screen_all(conn, shows)
        if scored:
            print(f"Screening: {kept} of {scored} episodes relevant enough to transcribe.")
        for failure in found["feed_failures"]:
            print(f"Warning: feed failed for {failure['show']}: {failure['error']}", file=sys.stderr)
        if args.discover_only:
            return
        processed = failed = 0
        claude_ok = True  # once Claude Code fails, the rest of the run goes straight to the local model
        out_of_time = False
        for doc in waiting(conn, args.limit):
            if time.monotonic() - started > RUN_BUDGET_MINUTES * 60:
                print("Time budget used; the rest wait for the next run.")
                out_of_time = True
                break
            try:
                outcome, claude_error = process(conn, doc, claude=claude_ok)
                if claude_error and claude_ok:
                    claude_ok = False
                    print(f"Warning: Claude Code unavailable ({claude_error}); using the local model for this run.",
                          file=sys.stderr)
                processed += 1
                print(f"{doc['source']}: {doc['title'][:70]} — {outcome}")
            except Exception as exc:  # noqa: BLE001 - one bad episode must not stop the rest
                conn.rollback()
                record_failure(conn, doc["id"], str(exc))
                failed += 1
                print(f"Warning: {doc['source']}: {doc['title'][:70]} failed: {exc}", file=sys.stderr)

        # With Claude Code working and time left, redo summaries the local model wrote.
        redone = 0
        if claude_ok and not out_of_time:
            for doc in provisional(conn, REDO_PER_RUN):
                if time.monotonic() - started > RUN_BUDGET_MINUTES * 60:
                    break
                try:
                    outcome, _ = summarise_and_store(conn, doc, allow_fallback=False)
                    redone += 1
                    print(f"{doc['source']}: {doc['title'][:70]} — redone, {outcome}")
                except ClaudeUnavailable:
                    break  # still out of usage; try again next run
                except Exception as exc:  # noqa: BLE001
                    conn.rollback()
                    print(f"Warning: redoing {doc['title'][:70]} failed: {exc}", file=sys.stderr)
        print(f"Done: {processed} processed, {failed} failed, {redone} provisional summaries redone.")
        if failed and not processed:
            sys.exit(1)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
