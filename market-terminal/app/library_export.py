"""The library export: every summary the agents have written, in one file Claude can search.

    python -m app.library_export          # run by pipeline/scripts/run_briefing.sh after the briefing

Writes market-terminal/data/library/ (kept on the Mac, not in git):
- library.jsonl: one line per summarised item, newest first: podcasts, newsletter posts, house
  views, reports and knowledge-base documents, plus news from the last 90 days. Each line has
  kind, source, title, url, published date, categories, the tagging layer's sectors and relevance
  (metadata.tags), summary and the checked items
  (insights, findings, statistics, predictions) with quotes and locations. No full texts or
  transcripts: those stay in the database and the transcript files.
- decks.json: the latest investor-deck figures per company (signal company_deck_metrics).
- meta.json: when it was written and how many items of each kind.

scripts/library_search.py reads these files to answer questions from your own summaries.
"""
import json
import os
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "library"
KINDS = ("podcast_episode", "newsletter_post", "house_view", "report", "knowledge_report", "x_post")
NEWS_DAYS = 90


def export(conn, out: Path = OUT) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    since_news = datetime.now(timezone.utc) - timedelta(days=NEWS_DAYS)
    counts = Counter()
    tmp = out / "library.jsonl.tmp"
    with conn.cursor() as cur:
        cur.execute("""
            SELECT id, kind, source, title, url, published_at, categories, summary, metadata->'tags' FROM documents
            WHERE (kind = ANY(%s) AND status = 'summarised')
               OR (kind = 'news_article' AND created_at > %s AND COALESCE((metadata->>'score')::int, 3) > 1)
            ORDER BY published_at DESC NULLS LAST;
        """, (list(KINDS), since_news))
        docs = cur.fetchall()
        cur.execute("""SELECT document_id, kind, text, quote, location FROM items
                       WHERE document_id = ANY(%s) ORDER BY document_id, id;""", ([d[0] for d in docs],))
        items = {}
        for doc_id, kind, text, quote, location in cur.fetchall():
            items.setdefault(doc_id, []).append({k: v for k, v in
                                                 (("kind", kind), ("text", text), ("quote", quote), ("at", location)) if v})
    with tmp.open("w") as f:
        for doc_id, kind, source, title, url, published, categories, summary, tags in docs:
            tags = tags or {}
            f.write(json.dumps({"id": doc_id, "kind": kind, "source": source, "title": title, "url": url,
                                "published": published.date().isoformat() if published else None,
                                "categories": categories or [], "sectors": tags.get("sectors") or [],
                                "relevance": tags.get("relevance"), "summary": summary or "",
                                "items": items.get(doc_id, [])}, ensure_ascii=False) + "\n")
            counts[kind] += 1
    os.replace(tmp, out / "library.jsonl")
    try:
        from app.ingestion.agentic import latest_metadata
        decks = latest_metadata(conn, "company_deck_metrics") or {}
        (out / "decks.json").write_text(json.dumps(decks, ensure_ascii=False))
    except Exception as exc:  # noqa: BLE001 - the summaries still export
        print(f"Warning: deck figures not exported ({exc})", file=sys.stderr)
    meta = {"written": datetime.now(timezone.utc).isoformat(timespec="minutes"), "counts": dict(counts),
            "news_days": NEWS_DAYS}
    (out / "meta.json").write_text(json.dumps(meta, indent=1))
    return meta


def main() -> None:
    from app.ingestion.agentic import connect
    conn = connect()
    try:
        meta = export(conn)
    finally:
        conn.close()
    print("Library export: " + ", ".join(f"{k} {v}" for k, v in sorted(meta["counts"].items())) + f" -> {OUT}")


if __name__ == "__main__":
    main()
