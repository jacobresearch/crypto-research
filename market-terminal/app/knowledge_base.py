"""The private knowledge base: reports dropped into folders by sector, read and indexed.

    python -m app.run app.knowledge_base             # read new reports (within the run budget)
    python -m app.knowledge_base --limit 5           # at most five
    python -m app.knowledge_base --dry-run           # list what would be read

Put PDFs in market-terminal/data/knowledge_base/<sector>/, the sector being one of the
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
SCHEMA["required"] = SCHEMA["required"] + ["publisher", "published", "datasets", "dashboard_ideas"]
SCHEMA["properties"].update({
    "publisher": {"type": "string"},
    "published": {"type": "string", "description": "As the report states it, e.g. 'December 2025'."},
    "datasets": {"type": "array", "maxItems": 8, "items": {
        "type": "object", "additionalProperties": False, "required": ["name", "public"],
        "properties": {"name": {"type": "string"}, "public": {"type": "boolean"}}}},
    "dashboard_ideas": {"type": "array", "maxItems": 3, "items": {"type": "string"}},
})


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def new_files(folder: Path, done: set) -> list:
    """(sector, path, sha) for PDFs not yet read, one per distinct content, in reading order."""
    seen, out = set(done), []
    for sector_dir in sorted(p for p in folder.iterdir() if p.is_dir()) if folder.exists() else []:
        for path in sorted(sector_dir.rglob("*.pdf"), key=lambda p: p.stat().st_mtime):
            digest = sha256(path)
            if digest not in seen:
                seen.add(digest)
                out.append((sector_dir.name, path, digest))
    return out


def read_done(conn) -> set:
    with conn.cursor() as cur:
        cur.execute("SELECT metadata->>'sha256' FROM documents WHERE kind = %s AND status IN ('summarised', 'failed');", (KIND,))
        return {r[0] for r in cur.fetchall()}


def store(conn, sector: str, path: Path, digest: str, pages: list, answer: Optional[dict], dropped: list,
          error: Optional[str] = None, provider: Optional[str] = None) -> None:
    from app import documents
    categories = sorted({sector} | set((answer or {}).get("categories", [])))
    meta = {"sha256": digest, "file": str(path.relative_to(FOLDER)), "sector_folder": sector, "pages": len(pages),
            "private": True, "publisher": (answer or {}).get("publisher"), "published": (answer or {}).get("published"),
            "datasets": (answer or {}).get("datasets", []), "summary": {"provider": provider, "dropped": dropped}}
    with conn.cursor() as cur:
        for statement in documents.SCHEMA_STATEMENTS:
            cur.execute(statement)
        cur.execute("""
            INSERT INTO documents (kind, source, title, dedupe_key, categories, status, summary, text, error, metadata)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (dedupe_key) DO UPDATE SET status = EXCLUDED.status, summary = EXCLUDED.summary,
                categories = EXCLUDED.categories, error = EXCLUDED.error, metadata = EXCLUDED.metadata, updated_at = NOW()
            RETURNING id;
        """, (KIND, (answer or {}).get("publisher") or sector, path.stem, documents.dedupe_key(KIND, guid=digest), categories,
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
    prompt = "\n".join([f"Sector folder: {sector}", f"File: {path.name}", "",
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
    args = parser.parse_args(argv)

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
