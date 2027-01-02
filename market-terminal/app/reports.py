"""The report pipeline (Agent 2 in PROJECT_VISION.md).

    python -m app.run app.reports            # find, screen, archive and summarise new reports
    python -m app.reports --limit 2          # summarise at most two reports

Each run:
1. Reads the publishers in app/config/sources/reports.yaml and stores reports
   published in the last LOOKBACK_DAYS as documents (kind report).
2. Screens new reports with the local Ollama model from their title and
   abstract, scoring relevance 1 to 5; below RELEVANT the report is skipped.
   Central banks publish far more than the analyst needs, and this keeps
   Claude usage for the reports that matter.
3. For relevant reports: finds the PDF (in the feed entry or on the landing
   page), archives it in market-terminal/data/reports/, extracts text page by
   page, and has Claude Code summarise it: findings and key statistics, each
   with its page and an exact quote, and whether a figure is an actual, a
   forecast or an estimate. Code drops any statistic whose quote is not on its
   page (or the next or previous page).

Quotes and the PDF text stay private; the website shows up to five findings in the
agent's own words with a link to the report (the /library API in app/api/main.py).
"""
import argparse
import json
import re
import sys
import time
from calendar import timegm
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional
from urllib.parse import urljoin

import requests

from app import frameworks
from app import documents
from app.podcasts import CATEGORIES, locate

KIND = "report"
ROOT = Path(__file__).resolve().parents[1]
SOURCES_PATH = ROOT / "app/config/sources/reports.yaml"
ARCHIVE = ROOT / "data/reports"
USER_AGENT = "Mozilla/5.0 (compatible; research-briefing/0.1)"
LOOKBACK_DAYS = 14
RELEVANT = 4
MAX_PDF_BYTES = 40 * 1024 * 1024
MAX_PAGES_FOR_MODEL = 40
MAX_CHARS_FOR_MODEL = 90000
RUN_BUDGET_MINUTES = 40

VALUE_TYPES = {"actual": "actual", "forecast": "prediction", "estimate": "estimate"}


# --- Discovery ---------------------------------------------------------------------

def load_publishers(path: Path = SOURCES_PATH) -> list:
    import yaml
    return [p for p in yaml.safe_load(path.read_text())["publishers"] if p.get("enabled", True)]


def reports_in(publisher: dict, content: bytes, since: datetime) -> list:
    import feedparser
    from app.briefing import plain_text

    found = []
    for entry in feedparser.parse(content).entries:
        parsed = entry.get("published_parsed") or entry.get("updated_parsed")
        link = entry.get("link", "")
        if not (link and entry.get("title")):
            continue
        published = datetime.fromtimestamp(timegm(parsed), tz=timezone.utc) if parsed else None
        if published and published < since:
            continue
        pdf = link if link.lower().split("?")[0].endswith(".pdf") else next(
            (l["href"] for l in entry.get("links", []) if l.get("href", "").lower().split("?")[0].endswith(".pdf")), None)
        found.append({"source": publisher["name"], "title": plain_text(entry.title), "url": link, "pdf": pdf,
                      "published_at": published, "categories": list(publisher.get("categories", [])),
                      "abstract": plain_text(entry.get("summary", ""))[:1500]})
    return found


def fetch(publisher: dict, since: datetime) -> tuple:
    try:
        response = requests.get(publisher["feed"], headers={"User-Agent": USER_AGENT}, timeout=30)
        response.raise_for_status()
        return reports_in(publisher, response.content, since), None
    except Exception as exc:  # noqa: BLE001 - one broken feed must not stop the rest
        return [], f"{type(exc).__name__}: {exc}"[:200]


def discover(conn, publishers: list, since: datetime, backfill: bool = False) -> dict:
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(lambda p: fetch(p, since), publishers))
    added = 0
    now = datetime.now(timezone.utc)
    with conn.cursor() as cur:
        for found, _ in results:
            for r in found:
                cur.execute("""
                    INSERT INTO documents (kind, source, title, url, media_url, published_at, dedupe_key, categories, summary, metadata)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT (dedupe_key) DO NOTHING;
                """, (KIND, r["source"], r["title"], r["url"], r["pdf"], r["published_at"] or now,
                      documents.dedupe_key(KIND, guid=r["url"]), r["categories"], r["abstract"],
                      json.dumps({"abstract": r["abstract"], "date_from_feed": bool(r["published_at"]),
                                  **({"backfill": True} if backfill else {})})))
                added += cur.rowcount
    conn.commit()
    return {"added": added, "feed_failures": [{"publisher": p["name"], "error": e} for p, (_, e) in zip(publishers, results) if e]}


# --- Screening -----------------------------------------------------------------------

SCREEN_SYSTEM = """You screen newly published research reports for an independent analyst who
covers AI, robotics, payments, fintech, tokenization, crypto, stablecoins and
macro (inflation, rates, growth, trade, the dollar). Score each report's
relevance from its title and abstract:
5 = directly about these sectors with new data or findings (for example
    stablecoins, CBDCs, payments systems, AI's economic effects, tokenization);
4 = clearly useful context for them;
3 = loosely related; 2 = narrow academic topic; 1 = unrelated.
Most central bank working papers are 2 or 3."""

SCREEN_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["items"],
    "properties": {"items": {"type": "array", "items": {
        "type": "object", "additionalProperties": False, "required": ["id", "score"],
        "properties": {"id": {"type": "string"}, "score": {"type": "integer", "minimum": 1, "maximum": 5}}}}},
}


def screen(conn) -> tuple:
    """Scores unscreened reports; skips those below RELEVANT. Returns (screened, relevant)."""
    from app.llm import call_ollama, untrusted

    with conn.cursor() as cur:
        cur.execute("""
            SELECT id, source, title, metadata->>'abstract' FROM documents
            WHERE kind = %s AND status = 'new' AND NOT (metadata ? 'relevance') ORDER BY published_at DESC LIMIT 60;
        """, (KIND,))
        waiting = cur.fetchall()
    if not waiting:
        return 0, 0
    prompt = ["Score each report. Return one entry per report, using its ID.", ""]
    for n, (_, source, title, abstract) in enumerate(waiting, 1):
        prompt += [f"[r{n}] {source}", untrusted(f"r{n}", f"{title}\n{abstract or ''}")]
    try:
        answer = call_ollama("\n".join(prompt), SCREEN_SYSTEM, schema=SCREEN_SCHEMA).data or {}
    except Exception as exc:  # noqa: BLE001 - screen again next run
        print(f"Warning: screening failed: {exc}", file=sys.stderr)
        return 0, 0
    scores = {e["id"]: e["score"] for e in answer.get("items", []) if isinstance(e.get("score"), int)}
    relevant = 0
    with conn.cursor() as cur:
        for n, (doc_id, *_rest) in enumerate(waiting, 1):
            score = scores.get(f"r{n}")
            if score is None:
                continue
            keep = score >= RELEVANT
            relevant += keep
            cur.execute("""
                UPDATE documents SET metadata = metadata || %s, updated_at = NOW(),
                    status = CASE WHEN %s THEN status ELSE 'skipped' END,
                    error = CASE WHEN %s THEN error ELSE 'Skipped: screened as not relevant' END
                WHERE id = %s;
            """, (json.dumps({"relevance": score}), keep, keep, doc_id))
    conn.commit()
    return len(scores), relevant


# --- PDF --------------------------------------------------------------------------------

def find_pdf(doc: dict) -> Optional[str]:
    if doc.get("media_url"):
        return doc["media_url"]
    page = requests.get(doc["url"], headers={"User-Agent": USER_AGENT}, timeout=30)
    page.raise_for_status()
    links = re.findall(r'href="([^"]+\.pdf(?:\?[^"]*)?)"', page.text, re.IGNORECASE)
    return urljoin(doc["url"], links[0]) if links else None


def download(url: str, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    size = 0
    with requests.get(url, headers={"User-Agent": USER_AGENT}, stream=True, timeout=120) as response:
        response.raise_for_status()
        tmp = path.with_suffix(".part")
        with open(tmp, "wb") as out:
            for chunk in response.iter_content(1 << 20):
                size += len(chunk)
                if size > MAX_PDF_BYTES:
                    raise RuntimeError(f"PDF is over {MAX_PDF_BYTES >> 20} MB")
                out.write(chunk)
        with open(tmp, "rb") as f:
            if f.read(5) != b"%PDF-":
                tmp.unlink()
                raise RuntimeError("the download is not a PDF")
        tmp.rename(path)


def page_texts(path: Path) -> list:
    import pdfplumber
    with pdfplumber.open(path) as pdf:
        return [re.sub(r"\s+", " ", page.extract_text() or "").strip() for page in pdf.pages]


def text_for_model(pages: list) -> str:
    out, total = [], 0
    for n, text in enumerate(pages[:MAX_PAGES_FOR_MODEL], 1):
        chunk = f"\n[p. {n}] {text}"
        if total + len(chunk) > MAX_CHARS_FOR_MODEL:
            break
        out.append(chunk)
        total += len(chunk)
    return "".join(out)


# --- Summary ----------------------------------------------------------------------------

SYSTEM = """You summarise research reports for an independent cross-sector market analyst
covering AI, robotics, payments, fintech, tokenization, crypto, stablecoins and
macro. Pull out the findings and the statistics worth citing in research or a
chart. Write in British English.

Rules:
- Every finding and statistic must give the page it is on (from the [p. N]
  markers) and an exact quote, copied word for word from that page and at
  least eight words long.
- A statistic must state a specific figure, and that figure must appear in its
  quote. Leave out vague magnitudes ("several hundred billion", "trillions")
  and policy settings such as proposed rules or thresholds; put those in
  findings if they matter.
- Say whether each statistic is an actual (measured), a forecast or an estimate.
- These are the authors' findings: attribute them."""

SYSTEM += frameworks.GUIDE

SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["summary", "categories", "findings", "statistics", "research_ideas", "talk"],
    "properties": {
        "talk": frameworks.TALK_SCHEMA,
        "summary": {"type": "string", "description": "Three to five sentences: question, method, main result."},
        "categories": {"type": "array", "items": {"type": "string", "enum": CATEGORIES}},
        "findings": {"type": "array", "maxItems": 5, "items": {
            "type": "object", "additionalProperties": False, "required": ["point", "quote", "page"],
            "properties": {"point": {"type": "string"}, "quote": {"type": "string"}, "page": {"type": "integer"}}}},
        "statistics": {"type": "array", "maxItems": 8, "items": {
            "type": "object", "additionalProperties": False, "required": ["statistic", "quote", "page", "kind"],
            "properties": {"statistic": {"type": "string", "description": "The figure and what it measures."},
                           "quote": {"type": "string"}, "page": {"type": "integer"},
                           "kind": {"type": "string", "enum": list(VALUE_TYPES)}}}},
        "research_ideas": {"type": "array", "maxItems": 2, "items": {"type": "string"}},
    },
}


def on_page(quote: str, pages: list, page: int) -> Optional[int]:
    """The page (1-based) near `page` whose text holds `quote`, or None."""
    for candidate in (page, page - 1, page + 1):
        if 1 <= candidate <= len(pages) and locate(quote, [{"start": 0.0, "text": pages[candidate - 1]}]) is not None:
            return candidate
    return None


def check(answer: dict, pages: list) -> tuple:
    from app.briefing import unsupported_numbers

    dropped, clean = [], dict(answer)
    for field, text_key in (("findings", "point"), ("statistics", "statistic")):
        kept = []
        for entry in answer.get(field, []):
            found = on_page(entry.get("quote", ""), pages, int(entry.get("page") or 0))
            if found is None:
                dropped.append(f"{field}: quote not on page {entry.get('page')}")
            elif unsupported_numbers(entry.get(text_key, ""), [entry["quote"]]):
                dropped.append(f"{field}: number not in its quote")
            else:
                kept.append(dict(entry, page=found))
        clean[field] = kept
    clean["categories"] = [c for c in answer.get("categories", []) if c in CATEGORIES]
    clean["talk"], reason = frameworks.clean(answer.get("talk"), ["\n".join(pages)])
    dropped += [reason] if reason else []
    return clean, dropped


def process(conn, doc: dict) -> str:
    from app.llm import call_trusted, untrusted

    pdf_url = find_pdf(doc)
    if not pdf_url:
        raise RuntimeError("no PDF found on the report's page")
    path = ARCHIVE / f"{doc['id']}.pdf"
    if not path.exists():
        download(pdf_url, path)
    pages = page_texts(path)
    if not any(pages):
        raise RuntimeError("no text could be extracted (possibly a scanned PDF)")
    with conn.cursor() as cur:
        cur.execute("UPDATE documents SET status = 'transcribed', media_url = %s, text = %s, metadata = metadata || %s, "
                    "updated_at = NOW() WHERE id = %s;",
                    (pdf_url, "\n".join(f"[p. {n}] {t}" for n, t in enumerate(pages, 1)),
                     json.dumps({"pages": len(pages), "pdf_path": str(path.relative_to(ROOT))}), doc["id"]))
    conn.commit()

    prompt = "\n".join([f"Publisher: {doc['source']}", f"Report: {doc['title']}", "",
                        "Report text, with page markers:", untrusted("report", text_for_model(pages)), "",
                        "Return the summary as JSON in the required format."])
    result = call_trusted(prompt, SYSTEM, schema=SCHEMA, public=True)  # public reports; no local fallback: report statistics need care
    answer, dropped = check(result.data or {}, pages)
    if not answer.get("summary"):
        raise RuntimeError("the model returned no summary")
    categories = sorted(set(doc["categories"]) | set(answer["categories"]))
    with conn.cursor() as cur:
        cur.execute("DELETE FROM items WHERE document_id = %s;", (doc["id"],))
        for f in answer["findings"]:
            cur.execute("INSERT INTO items (document_id, kind, text, quote, location, categories) VALUES (%s, 'finding', %s, %s, %s, %s);",
                        (doc["id"], f["point"], f["quote"], f"p. {f['page']}", categories))
        for s in answer["statistics"]:
            cur.execute("""INSERT INTO items (document_id, kind, text, quote, location, categories, value_type)
                           VALUES (%s, 'statistic', %s, %s, %s, %s, %s);""",
                        (doc["id"], s["statistic"], s["quote"], f"p. {s['page']}", categories, VALUE_TYPES[s["kind"]]))
        for idea in answer.get("research_ideas", []):
            cur.execute("INSERT INTO items (document_id, kind, text, categories) VALUES (%s, 'research_idea', %s, %s);",
                        (doc["id"], idea, categories))
        cur.execute("""UPDATE documents SET status = 'summarised', summary = %s, categories = %s, error = NULL,
                       metadata = metadata || %s, updated_at = NOW() WHERE id = %s;""",
                    (answer["summary"], categories, json.dumps({"summary": {
                        "provider": result.provider, "model": result.model, "dropped": dropped, "talk": answer.get("talk"),
                        "cost_usd_equivalent": result.cost_usd_equivalent}}), doc["id"]))
    conn.commit()
    return f"{len(pages)} pages; {len(answer['findings'])} findings and {len(answer['statistics'])} statistics kept, {len(dropped)} dropped"


def relevant_waiting(conn, limit: int, backfill: bool = False) -> list:
    """Relevant reports still to summarise, newest first: the regular queue, or the backfill's."""
    with conn.cursor() as cur:
        cur.execute(f"""
            SELECT id, source, title, url, media_url, categories FROM documents
            WHERE kind = %s AND status IN ('new', 'transcribed') AND (metadata->>'relevance')::int >= %s
            AND attempts < %s AND {documents.IS_BACKFILL} = %s ORDER BY published_at DESC LIMIT %s;
        """, (KIND, RELEVANT, documents.MAX_ATTEMPTS, backfill, limit))
        names = [c.name for c in cur.description]
        return [dict(zip(names, row)) for row in cur.fetchall()]


def main(argv: Optional[list] = None) -> None:
    from app.ingestion.agentic import connect
    from app.podcasts import record_failure

    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--limit", type=int, default=10)
    args = parser.parse_args(argv)

    started = time.monotonic()
    conn = connect()
    try:
        documents.ensure_schema(conn)
        found = discover(conn, load_publishers(), datetime.now(timezone.utc) - timedelta(days=LOOKBACK_DAYS))
        for failure in found["feed_failures"]:
            print(f"Warning: feed failed for {failure['publisher']}: {failure['error']}", file=sys.stderr)
        screened, relevant = screen(conn)
        print(f"Discovery: {found['added']} new reports; screened {screened}, {relevant} relevant.")
        waiting = relevant_waiting(conn, args.limit)
        done = failed = 0
        for doc in waiting:
            if time.monotonic() - started > RUN_BUDGET_MINUTES * 60:
                print("Time budget used; the rest wait for the next run.")
                break
            try:
                print(f"{doc['source']}: {doc['title'][:70]} — {process(conn, doc)}")
                done += 1
            except Exception as exc:  # noqa: BLE001 - one bad report must not stop the rest
                conn.rollback()
                record_failure(conn, doc["id"], str(exc))
                failed += 1
                print(f"Warning: {doc['title'][:70]} failed: {exc}", file=sys.stderr)
        print(f"Done: {done} summarised, {failed} failed.")
        if failed and not done:
            sys.exit(1)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
