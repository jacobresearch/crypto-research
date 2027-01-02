"""The private knowledge base: reports dropped into folders by sector, read and indexed.

    python -m app.run app.knowledge_base             # read new reports (within the run budget)
    python -m app.knowledge_base --limit 5           # at most five
    python -m app.knowledge_base --dry-run           # list what would be read
    python -m app.knowledge_base --search "stablecoin reserves"   # look through what has been read

Put PDFs in market-terminal/data/knowledge_base/<sector>/ (or unsorted/, when the sector is not
known: the model tags each report with the sectors it covers), the sector being one of the
website's sector slugs (ai, macro, robotics, crypto, stablecoins, tokenization, fintech,
payments, quantum-computing, cybersecurity, space-economy, biotech, energy); any other
folder name is kept as a tag. Each new file (by SHA-256, so a copy under another name
is read once) is:
1. read page by page (a scanned PDF with no text is recorded as unreadable);
2. summarised by Claude Code the same way as the report pipeline: a summary, up to
   five findings and eight statistics, each with its page and an exact quote that code
   checks is on the page; plus the datasets the report relies on (and whether they are
   public), and up to three dashboard ideas the report suggests;
3. stored as a document of kind knowledge_report with its items.

Everything here is private: these reports are often copyrighted, so nothing from them
reaches the website. The /library API does not read this kind. Their findings feed the
analysis, research ideas and dashboard planning on the terminal.

Reads in order: sectors alphabetically, files oldest first, RUN_BUDGET_MINUTES per run,
so a large drop is worked through over several nights within the Claude subscription.
"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path
from typing import Optional

from app import reports

KIND = "knowledge_report"
ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "data" / "knowledge_base"
RUN_BUDGET_MINUTES = 90
SECTORS = {"ai", "macro", "robotics", "crypto", "stablecoins", "tokenization", "fintech", "payments",
           "quantum-computing", "cybersecurity", "space-economy", "biotech", "energy"}

SYSTEM = reports.SYSTEM + """
- Also name the publisher and publication date as the report states them.
- List the datasets the report's figures rely on (survey, statistics agency, company
  filings, proprietary database), saying whether each is publicly available.
- Suggest up to three dashboards this report points to that an analyst could build
  from public data, each in one sentence."""

SCHEMA = json.loads(json.dumps(reports.SCHEMA))
SCHEMA["required"] = SCHEMA["required"] + ["title", "publisher", "published", "datasets", "dashboard_ideas"]
SCHEMA["properties"].update({
    "title": {"type": "string", "description": "The report's own title, as on its cover or first page."},
    "publisher": {"type": "string"},
    "published": {"type": "string", "description": "As the report states it, e.g. 'December 2025'."},
    "datasets": {"type": "array", "maxItems": 8, "items": {
        "type": "object", "additionalProperties": False, "required": ["name", "public"],
        "properties": {"name": {"type": "string"}, "public": {"type": "boolean"}}}},
    "dashboard_ideas": {"type": "array", "maxItems": 3, "items": {"type": "string"}},
})


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


HASH_CACHE = ".hashes.json"
# Folder names as people write them, mapped to the website's sectors ("AI", "Quantum", "Space").
ALIASES = {"artificial-intelligence": "ai", "quantum": "quantum-computing", "space": "space-economy",
           "tokenisation": "tokenization", "rwa": "tokenization", "cyber": "cybersecurity", "cyber-security": "cybersecurity",
           "stablecoin": "stablecoins", "payment": "payments", "biotechnology": "biotech", "bio": "biotech",
           "digital-assets": "crypto", "cryptocurrency": "crypto", "blockchain": "crypto", "robots": "robotics",
           "economics": "macro", "economy": "macro"}


def sector_of(folder_name: str) -> str:
    """A folder's sector: "AI" -> ai, "Space Economy" -> space-economy; other names are kept as tags."""
    import re
    slug = re.sub(r"[^a-z0-9]+", "-", folder_name.lower()).strip("-")
    return ALIASES.get(slug, slug)


def new_files(folder: Path, done: set) -> list:
    """(sector, path, sha) for PDFs not yet read, one per distinct content, in reading order.

    Hashes are remembered by path, size and modified time in HASH_CACHE, so a large folder
    is not read in full on every run."""
    cache_path = folder / HASH_CACHE
    try:
        cache = json.loads(cache_path.read_text())
    except (OSError, ValueError):
        cache = {}
    fresh, seen, out = {}, set(done), []
    for sector_dir in sorted(p for p in folder.iterdir() if p.is_dir()) if folder.exists() else []:
        for path in sorted((p for p in sector_dir.rglob("*") if p.suffix.lower() == ".pdf"), key=lambda p: p.stat().st_mtime):
            stat = path.stat()
            key = str(path.relative_to(folder))
            known = cache.get(key)
            digest = known["sha256"] if known and known.get("size") == stat.st_size and known.get("mtime") == stat.st_mtime else sha256(path)
            fresh[key] = {"size": stat.st_size, "mtime": stat.st_mtime, "sha256": digest}
            if digest not in seen:
                seen.add(digest)
                out.append((sector_of(sector_dir.name), path, digest))
    if folder.exists() and fresh != cache:
        cache_path.write_text(json.dumps(fresh))
    return out


def search(conn, words: list, limit: int = 10) -> list:
    """Knowledge-base reports matching every word in the title, publisher, summary or a finding.
    Private: for the terminal and the analyst, never the website."""
    sql = """SELECT d.id, d.title, d.source, d.metadata->>'published', d.summary, d.categories
             FROM documents d WHERE d.kind = %s AND d.status = 'summarised'"""
    params: list = [KIND]
    for w in words:
        like = f"%{w}%"
        sql += """ AND (d.title ILIKE %s OR d.source ILIKE %s OR d.summary ILIKE %s OR EXISTS (
                    SELECT 1 FROM items i WHERE i.document_id = d.id AND i.text ILIKE %s))"""
        params += [like, like, like, like]
    sql += " ORDER BY d.updated_at DESC LIMIT %s;"
    params.append(limit)
    with conn.cursor() as cur:
        cur.execute(sql, params)
        rows = cur.fetchall()
        out = []
        for doc_id, title, source, published, summary, categories in rows:
            cur.execute("SELECT kind, text, location FROM items WHERE document_id = %s AND kind IN ('finding', 'statistic') ORDER BY id;", (doc_id,))
            out.append({"title": title, "publisher": source, "published": published, "summary": summary,
                        "categories": categories, "items": [{"kind": k, "text": t, "page": loc} for k, t, loc in cur.fetchall()]})
    return out


def read_done(conn) -> set:
    with conn.cursor() as cur:
        cur.execute("SELECT metadata->>'sha256' FROM documents WHERE kind = %s AND status IN ('summarised', 'failed');", (KIND,))
        return {r[0] for r in cur.fetchall()}


def title_for(path: Path, answer: Optional[dict]) -> str:
    """The report's own title when the model found one; the file name otherwise. Many files are
    named by download number (1786835754974.pdf), which says nothing."""
    title = str((answer or {}).get("title") or "").strip()
    return title[:300] if title else path.stem


def topic_of(path: Path) -> Optional[str]:
    """The subfolder inside the sector folder, if any: AI/Compute, Chips & Data Centers/x.pdf -> that name."""
    try:
        parts = path.relative_to(FOLDER).parts
    except ValueError:
        return None
    return parts[1] if len(parts) > 2 else None


def store(conn, sector: str, path: Path, digest: str, pages: list, answer: Optional[dict], dropped: list,
          error: Optional[str] = None, provider: Optional[str] = None) -> None:
    from app import documents
    categories = sorted({sector} | set((answer or {}).get("categories", [])))
    meta = {"sha256": digest, "file": str(path.relative_to(FOLDER)), "sector_folder": sector, "topic": topic_of(path), "pages": len(pages),
            "private": True, "publisher": (answer or {}).get("publisher"), "published": (answer or {}).get("published"),
            "datasets": (answer or {}).get("datasets", []),
            "summary": {"provider": provider, "dropped": dropped, "talk": (answer or {}).get("talk")}}
    with conn.cursor() as cur:
        for statement in documents.SCHEMA_STATEMENTS:
            cur.execute(statement)
        cur.execute("""
            INSERT INTO documents (kind, source, title, dedupe_key, categories, status, summary, text, error, metadata)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (dedupe_key) DO UPDATE SET status = EXCLUDED.status, summary = EXCLUDED.summary,
                categories = EXCLUDED.categories, error = EXCLUDED.error, metadata = EXCLUDED.metadata, updated_at = NOW()
            RETURNING id;
        """, (KIND, (answer or {}).get("publisher") or sector, title_for(path, answer), documents.dedupe_key(KIND, guid=digest), categories,
              "failed" if error else "summarised", (answer or {}).get("summary"),
              "\n".join(f"[p. {n}] {t}" for n, t in enumerate(pages, 1)) or None, error, json.dumps(meta)))
        doc_id = cur.fetchone()[0]
        cur.execute("DELETE FROM items WHERE document_id = %s;", (doc_id,))
        if answer:
            for f in answer["findings"]:
                cur.execute("INSERT INTO items (document_id, kind, text, quote, location, categories) VALUES (%s, 'finding', %s, %s, %s, %s);",
                            (doc_id, f["point"], f["quote"], f"p. {f['page']}", categories))
            for s in answer["statistics"]:
                cur.execute("""INSERT INTO items (document_id, kind, text, quote, location, categories, value_type)
                               VALUES (%s, 'statistic', %s, %s, %s, %s, %s);""",
                            (doc_id, s["statistic"], s["quote"], f"p. {s['page']}", categories, reports.VALUE_TYPES[s["kind"]]))
            for kind, texts in (("research_idea", answer.get("research_ideas", [])), ("dashboard_idea", answer.get("dashboard_ideas", []))):
                for text in texts:
                    cur.execute("INSERT INTO items (document_id, kind, text, categories) VALUES (%s, %s, %s, %s);",
                                (doc_id, kind, text, categories))
    conn.commit()


def read_one(path: Path, sector: str) -> tuple:
    """(pages, checked answer, dropped, provider); raises if nothing can be read."""
    from app.llm import call_trusted, untrusted
    pages = reports.page_texts(path)
    if not any(pages):
        raise ValueError("no text could be extracted (possibly a scanned PDF)")
    topic = topic_of(path)
    prompt = "\n".join([f"Sector folder: {sector}" + (f" / {topic}" if topic else ""), f"File: {path.name}", "",
                        "Report text, with page markers:", untrusted("report", reports.text_for_model(pages)), "",
                        "Return the summary as JSON in the required format."])
    result = call_trusted(prompt, SYSTEM, schema=SCHEMA)
    answer, dropped = reports.check(result.data or {}, pages)
    for key in ("publisher", "published", "datasets", "dashboard_ideas"):
        answer[key] = (result.data or {}).get(key) or ([] if key in ("datasets", "dashboard_ideas") else None)
    if not answer.get("summary"):
        raise RuntimeError("the model returned no summary")
    return pages, answer, dropped, result.provider


def main(argv: Optional[list] = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--limit", type=int)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--folder", type=Path, default=FOLDER)
    parser.add_argument("--search", help="words to look for in the reports already read (private)")
    args = parser.parse_args(argv)

    if args.search:
        from app.ingestion.agentic import connect
        conn = connect()
        try:
            for r in search(conn, [w for w in args.search.split() if len(w) >= 2], args.limit or 10):
                print(f"\n{r['title']} — {r['publisher']}, {r['published'] or 'undated'} [{', '.join(r['categories'])}]")
                print(f"  {r['summary']}")
                for item in r["items"][:8]:
                    print(f"  - {item['text']} ({item['page']})")
        finally:
            conn.close()
        return

    conn = None
    done: set = set()
    if not args.dry_run:
        from app.ingestion.agentic import connect
        conn = connect()
        from app import documents
        with conn.cursor() as cur:
            for statement in documents.SCHEMA_STATEMENTS:
                cur.execute(statement)
        conn.commit()
        done = read_done(conn)
    todo = new_files(args.folder, done)
    unknown = sorted({s for s, _, _ in todo} - SECTORS)
    print(f"{len(todo)} new reports" + (f"; folders that are not sectors, kept as tags: {', '.join(unknown)}" if unknown else ""))
    if args.dry_run:
        for sector, path, _ in todo[: args.limit or len(todo)]:
            print(f"  {sector}/{path.name}")
        return
    started, read, failed = time.monotonic(), 0, []
    try:
        for sector, path, digest in todo[: args.limit or len(todo)]:
            if time.monotonic() - started > RUN_BUDGET_MINUTES * 60:
                print("Run budget reached; the rest are read next run.")
                break
            t = time.monotonic()
            try:
                pages, answer, dropped, provider = read_one(path, sector)
            except ValueError as exc:  # unreadable file: recorded, not retried
                store(conn, sector, path, digest, [], None, [], error=str(exc))
                failed.append(f"{sector}/{path.name}: {exc}")
                continue
            except Exception as exc:  # noqa: BLE001 - e.g. Claude unavailable: retried next run
                from app.backfill import models_out
                if models_out(exc):
                    print(f"Claude Code and Codex are both out of usage; the rest are read next run ({exc}).")
                    break
                failed.append(f"{sector}/{path.name}: {exc}")
                continue
            store(conn, sector, path, digest, pages, answer, dropped, provider=provider)
            read += 1
            print(f"{sector}/{path.name}: {len(pages)} pages, {len(answer['findings'])} findings, "
                  f"{len(answer['statistics'])} statistics, {len(answer['dashboard_ideas'])} dashboard ideas "
                  f"({time.monotonic() - t:.0f}s)")
    finally:
        conn.close()
    print(f"Done: {read} read, {len(failed)} failed, {max(len(todo) - read - len(failed), 0)} waiting.")
    for f in failed:
        print(f"Failed: {f}", file=sys.stderr)


if __name__ == "__main__":
    main()
