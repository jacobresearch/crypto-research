"""One tagging layer for everything the agents read: which sectors an item is about, and how
useful it is, whatever its source.

    python -m app.run app.tagging              # tag new items and re-tag those tagged under an older sector list
    python -m app.tagging --limit 200          # at most 200 items this run
    python -m app.tagging --status             # how many are tagged under the current list

Reads the sector list in app/config/sectors.yaml. Each item's title and short summary (its
checked summary once it has one; otherwise its description, abstract or opening lines) goes to
the local model in batches, which returns the sectors it is about (at most three) and a
relevance score from 1 to 5. The result is stored on the document as metadata.tags:
{sectors, relevance, taxonomy, model, tagged_at}. Only tags are stored, never model-written
text, and the website uses them only to decide which sector page lists an item.

The sector list has a version (a hash of the file). When a sector is added or its description
changes, every item tagged under the old version is re-tagged, newest first, RUN_LIMIT a run,
so a new sector fills with past items as well as new ones.

Podcast episodes, newsletter posts, reports, news, knowledge-base reports and house views
(private: terminal only) are tagged now;
tweets and Telegram posts join as those sources are added (KINDS).
"""
import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

SECTORS_PATH = Path(__file__).resolve().parent / "config" / "sectors.yaml"
KINDS = ("podcast_episode", "newsletter_post", "report", "news_article", "knowledge_report", "house_view", "x_post")
BATCH = 20
RUN_LIMIT = 1200
MAX_SECTORS = 3
SUMMARY_CHARS = 700


def load_sectors(path: Path = SECTORS_PATH) -> tuple:
    """(sectors, version). The version changes whenever the file's content does."""
    import yaml
    text = path.read_text()
    sectors = yaml.safe_load(text)["sectors"]
    slugs = [s["slug"] for s in sectors]
    if len(set(slugs)) != len(slugs):
        raise ValueError("a sector slug is listed twice in sectors.yaml")
    for s in sectors:
        if not (s.get("slug") and s.get("name") and s.get("about")):
            raise ValueError(f"sector {s.get('slug')!r} needs a slug, a name and an about")
    return sectors, hashlib.sha256(text.encode()).hexdigest()[:12]


def system_prompt(sectors: list) -> str:
    lines = ["You file research items for an independent analyst. For each item, choose the sectors it is",
             f"substantially about (at most {MAX_SECTORS}; none if it fits none), and score how useful it is for",
             "research on those sectors: 5 = new data, deals or expert analysis; 4 = clearly useful;",
             "3 = loosely related; 2 = mostly off-topic; 1 = unrelated. Judge the item itself, not its source.",
             "A passing mention does not make an item about a sector.", "", "Sectors:"]
    for s in sectors:
        examples = f" Examples: {', '.join(s.get('examples', []))}." if s.get("examples") else ""
        lines.append(f"- {s['slug']}: {s['about']}{examples}")
    return "\n".join(lines)


def schema(sectors: list) -> dict:
    return {
        "type": "object", "additionalProperties": False, "required": ["items"],
        "properties": {"items": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["id", "sectors", "relevance"],
            "properties": {
                "id": {"type": "string"},
                "sectors": {"type": "array", "maxItems": MAX_SECTORS,
                            "items": {"type": "string", "enum": [s["slug"] for s in sectors]}},
                "relevance": {"type": "integer", "minimum": 1, "maximum": 5},
            }}}},
    }


def waiting(conn, version: str, limit: int) -> list:
    """Items never tagged, or tagged under an older sector list, newest first."""
    with conn.cursor() as cur:
        cur.execute("""
            SELECT id, kind, source, title, COALESCE(summary, metadata->>'description', metadata->>'abstract', left(text, %s))
            FROM documents
            WHERE kind = ANY(%s) AND status NOT IN ('failed')
              AND COALESCE(metadata->'tags'->>'taxonomy', '') <> %s
            ORDER BY COALESCE(published_at, created_at) DESC LIMIT %s;
        """, (SUMMARY_CHARS, list(KINDS), version, limit))
        return cur.fetchall()


def tag_batch(rows: list, sectors: list, version: str, call=None) -> dict:
    """{document id: tags} for one batch. Items the model leaves out are tried again next run."""
    from app.llm import call_ollama, call_trusted, untrusted

    def local_then_trusted(prompt, system, schema=None):
        # The local model first (free, and tags are all it returns); if it is down, Codex, Claude
        # and (never for house views or other private items) Gemini, via call_trusted.
        try:
            return call_ollama(prompt, system, schema=schema)
        except Exception:  # noqa: BLE001
            return call_trusted(prompt, system, schema=schema, public=False)
    call = call or local_then_trusted
    allowed = {s["slug"] for s in sectors}
    prompt = ["Tag each item. Return one entry per item, using its ID.", ""]
    for n, (_, kind, source, title, summary) in enumerate(rows, 1):
        prompt += [f"[i{n}] {kind.replace('_', ' ')} from {source}",
                   untrusted(f"i{n}", f"{title}\n{(summary or '')[:SUMMARY_CHARS]}")]
    result = call("\n".join(prompt), system_prompt(sectors), schema=schema(sectors))
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    out = {}
    for entry in (result.data or {}).get("items", []):
        try:
            n = int(str(entry.get("id", "")).lstrip("i")) - 1
        except ValueError:
            continue
        if not 0 <= n < len(rows) or not isinstance(entry.get("relevance"), int):
            continue
        tags = [s for s in dict.fromkeys(entry.get("sectors") or []) if s in allowed][:MAX_SECTORS]
        out[rows[n][0]] = {"sectors": tags, "relevance": max(1, min(5, entry["relevance"])),
                           "taxonomy": version, "model": result.model, "tagged_at": now}
    return out


def store(conn, tags: dict) -> None:
    with conn.cursor() as cur:
        for doc_id, t in tags.items():
            cur.execute("UPDATE documents SET metadata = jsonb_set(metadata, '{tags}', %s::jsonb) WHERE id = %s;",
                        (json.dumps(t), doc_id))
    conn.commit()


def status(conn, version: str) -> list:
    with conn.cursor() as cur:
        cur.execute("""
            SELECT kind, COUNT(*), COUNT(*) FILTER (WHERE metadata->'tags'->>'taxonomy' = %s)
            FROM documents WHERE kind = ANY(%s) AND status NOT IN ('failed') GROUP BY kind ORDER BY kind;
        """, (version, list(KINDS)))
        return cur.fetchall()


def run(conn, limit: int = RUN_LIMIT) -> tuple:
    """Tags up to `limit` items. Returns (tagged, batches that failed)."""
    sectors, version = load_sectors()
    rows = waiting(conn, version, limit)
    tagged = failed = 0
    for i in range(0, len(rows), BATCH):
        batch = rows[i:i + BATCH]
        try:
            tags = tag_batch(batch, sectors, version)
        except Exception as exc:  # noqa: BLE001 - the local model may be down: try again next run
            failed += 1
            print(f"Warning: tagging batch failed: {exc}", file=sys.stderr)
            if failed >= 3:
                break
            continue
        store(conn, tags)
        tagged += len(tags)
    return tagged, failed


def main(argv: Optional[list] = None) -> None:
    from app.ingestion.agentic import connect

    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--limit", type=int, default=RUN_LIMIT)
    parser.add_argument("--status", action="store_true")
    args = parser.parse_args(argv)
    conn = connect()
    try:
        _, version = load_sectors()
        if not args.status:
            tagged, failed = run(conn, args.limit)
            print(f"Tagged {tagged} items under sector list {version}" + (f"; {failed} batches failed" if failed else "") + ".")
        for kind, total, current in status(conn, version):
            print(f"{kind}: {current} of {total} tagged under the current sector list.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
