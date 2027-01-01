"""The guidance database (roadmap item 4.3; Agent 5 in PROJECT_VISION.md).

    python -m app.run app.guidance                 # extract guidance from new earnings releases
    python -m app.guidance --ticker PYPL           # one company
    python -m app.guidance --compare-only          # only compare guidance with reported results

Reads earnings releases the filings archive stored (documents of kind filing,
exhibit 99 of an Item 2.02 8-K), and for each:
1. cuts the release to the passages about the outlook: paragraphs and table
   rows that mention guidance, outlook or expectations, so a release of 50,000
   characters becomes a few thousand and Claude usage stays small;
2. has Claude Code extract each guided figure: the metric, the period it
   covers, the low and high (or a single point), the unit, the basis (GAAP or
   adjusted), and an exact quote;
3. keeps only figures whose quote is in the release and whose numbers appear
   in the quote, and stores them as items (kind guidance).

Then compares revenue guidance with reported revenue, from the SEC's company
facts, once the guided period has been reported: below, within or above the
range. Management guidance is stored as guidance; it is never mixed with
actuals or analyst estimates.
"""
import argparse
import json
import re
import sys
import time
from typing import Optional

from app import documents
from app.podcasts import locate

KIND = "guidance"
MAX_PASSAGE_CHARS = 9000
CONTEXT = 1
RUN_BUDGET_MINUTES = 40
OUTLOOK_WORDS = re.compile(
    r"\b(outlook|guidance|guide|expects?|expected|anticipates?|forecasts?|projects?|targets?|"
    r"full[- ]year|fiscal (?:year )?20\d\d|next quarter|(?:first|second|third|fourth) quarter of (?:fiscal )?20\d\d)\b",
    re.IGNORECASE)
# Forward-looking-statement boilerplate mentions "expects" without giving any figure.
BOILERPLATE = re.compile(r"forward-looking statements?|safe harbor|private securities litigation reform", re.IGNORECASE)


def outlook_passages(text: str) -> str:
    """Sentences about the outlook, with a sentence either side, in order, capped at MAX_PASSAGE_CHARS."""
    sentences = re.split(r"(?<=[.;!?•])\s+", text)
    keep = set()
    for i, s in enumerate(sentences):
        if OUTLOOK_WORDS.search(s) and re.search(r"\d", s) and not BOILERPLATE.search(s):
            keep.update(range(max(0, i - CONTEXT), min(len(sentences), i + CONTEXT + 1)))
    out, total = [], 0
    for i in sorted(keep):
        if BOILERPLATE.search(sentences[i]):
            continue  # not even as context
        if total + len(sentences[i]) > MAX_PASSAGE_CHARS:
            break
        out.append(sentences[i])
        total += len(sentences[i]) + 1
    return " ".join(out)


SYSTEM = """You extract management guidance from company earnings releases for a
research database. Guidance is a figure management expects for a future
period: revenue, payment volume, margins, earnings per share, capital
expenditure, operating expenses and similar. Write in British English.

Rules:
- Include only forward-looking figures management gives for a future period.
  Never include results already reported, analyst estimates or long-term
  aspirations without a period.
- For each figure give the metric, the period it covers as the company states
  it (for example "Q1 2027", "fiscal 2027", "full year 2026"), the low and high
  of the range (both the same for a single figure), the unit, and whether it
  is GAAP or adjusted (non-GAAP).
- Quote the sentence or table text that gives the figure exactly, word for
  word, at least eight words. Every number you give must appear in the quote.
- Growth guidance ("revenue growth of 8% to 10%") keeps its unit as percent
  growth; do not convert it to an amount.
- If the release gives no guidance, return an empty list."""

SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["guidance"],
    "properties": {"guidance": {"type": "array", "maxItems": 20, "items": {
        "type": "object", "additionalProperties": False,
        "required": ["metric", "period", "low", "high", "unit", "basis", "quote"],
        "properties": {
            "metric": {"type": "string", "description": "e.g. Revenue, Capital expenditure, Operating margin"},
            "period": {"type": "string"},
            "low": {"type": "number"},
            "high": {"type": "number"},
            "unit": {"type": "string", "enum": ["usd_billions", "usd_millions", "percent", "percent_growth", "usd_per_share", "other"]},
            "basis": {"type": "string", "enum": ["GAAP", "adjusted", "not stated"]},
            "quote": {"type": "string"},
        }}}},
}


def numbers_match(entry: dict) -> bool:
    """The low and high must both appear in the quote (allowing for $, commas and rounding of whole numbers)."""
    quote = entry["quote"].replace(",", "")
    written = {float(n) for n in re.findall(r"\d+(?:\.\d+)?", quote)}

    def present(v):
        return any(abs(v - w) < 1e-9 for w in written) or any(abs(v * 1000 - w) < 1e-6 or abs(v / 1000 - w) < 1e-9 for w in written)
    return present(entry["low"]) and present(entry["high"])


def check(answer: dict, text: str) -> tuple:
    segments = [{"start": 0.0, "text": text}]
    kept, dropped = [], []
    for entry in answer.get("guidance", []):
        if entry.get("low", 0) > entry.get("high", 0):
            entry["low"], entry["high"] = entry["high"], entry["low"]
        if locate(entry.get("quote", ""), segments) is None:
            dropped.append(f"{entry.get('metric')}: quote not in the release")
        elif not numbers_match(entry):
            dropped.append(f"{entry.get('metric')}: {entry.get('low')}–{entry.get('high')} not in its quote")
        else:
            kept.append(entry)
    return kept, dropped


def releases(conn, ticker: Optional[str], limit: int) -> list:
    with conn.cursor() as cur:
        cur.execute(f"""
            SELECT id, source, title, published_at, text, metadata FROM documents
            WHERE kind = 'filing' AND metadata->>'form' = '8-K' AND text IS NOT NULL
              AND NOT (metadata ? 'guidance_checked') AND attempts < %s
              {"AND source = %s" if ticker else ""}
            ORDER BY published_at DESC LIMIT %s;
        """, (documents.MAX_ATTEMPTS, ticker, limit) if ticker else (documents.MAX_ATTEMPTS, limit))
        names = [c.name for c in cur.description]
        return [dict(zip(names, row)) for row in cur.fetchall()]


def extract(conn, doc: dict) -> str:
    from app.llm import call_trusted, untrusted

    passages = outlook_passages(doc["text"])
    found, dropped, result = [], [], None
    if passages:
        prompt = "\n".join([f"Company: {doc['source']}", f"Release filed: {doc['published_at']:%d %B %Y}",
                            f"Release reporting period: {doc['metadata'].get('period')}", "",
                            "Passages from the earnings release that mention the outlook:",
                            untrusted("release", passages), "", "Return the guidance as JSON in the required format."])
        result = call_trusted(prompt, SYSTEM, schema=SCHEMA)
        found, dropped = check(result.data or {}, doc["text"])
    with conn.cursor() as cur:
        cur.execute("DELETE FROM items WHERE document_id = %s AND kind = %s;", (doc["id"], KIND))
        for g in found:
            cur.execute("""
                INSERT INTO items (document_id, kind, text, quote, categories, entities, value_type)
                VALUES (%s, %s, %s, %s, (SELECT categories FROM documents WHERE id = %s), %s, 'guidance');
            """, (doc["id"], KIND, f"{g['metric']} for {g['period']}", g["quote"], doc["id"], json.dumps({
                "ticker": doc["source"], "metric": g["metric"], "period": g["period"], "low": g["low"], "high": g["high"],
                "unit": g["unit"], "basis": g["basis"], "release_period": doc["metadata"].get("period"),
                "release_filed": doc["published_at"].date().isoformat()})))
        cur.execute("UPDATE documents SET metadata = metadata || %s WHERE id = %s;", (json.dumps({"guidance_checked": {
            "found": len(found), "dropped": dropped, "passage_chars": len(passages),
            "cost_usd_equivalent": result.cost_usd_equivalent if result else 0}}), doc["id"]))
    conn.commit()
    return f"{len(found)} figures kept, {len(dropped)} dropped ({len(passages)} characters sent)"


# --- Guidance against reported revenue ------------------------------------------------

def period_key(period: str, fiscal_year_end: str) -> Optional[str]:
    """A guided period like "Q1 2027" or "first quarter of fiscal 2027" as a calendar quarter "2027-Q1".

    Only quarters of companies whose fiscal year is the calendar year are mapped,
    so a fiscal quarter is never compared with the wrong calendar quarter.
    """
    if fiscal_year_end not in ("1231", ""):
        return None
    words = {"first": 1, "second": 2, "third": 3, "fourth": 4}
    m = re.search(r"\b([1-4])Q\s?'?(\d\d)\b", period)  # 4Q'26
    if m:
        return f"20{m.group(2)}-Q{m.group(1)}"
    m = re.search(r"\bQ([1-4])\b[^0-9]{0,12}(20\d\d)", period, re.IGNORECASE) or re.search(r"(20\d\d)\s*Q([1-4])\b", period)
    if m:
        a, b = m.groups()
        return f"{b}-Q{a}" if len(a) == 1 else f"{a}-Q{b}"
    m = re.search(r"\b(first|second|third|fourth) quarter (?:of )?(?:fiscal )?(?:year )?(20\d\d)", period, re.IGNORECASE)
    return f"{m.group(2)}-Q{words[m.group(1).lower()]}" if m else None


def verdict(actual: float, low: float, high: float) -> str:
    return "below" if actual < low else "above" if actual > high else "within"


EPS_CONCEPT = "EarningsPerShareDiluted"


def quarterly_eps(facts: dict) -> dict:
    """Calendar quarter to GAAP diluted EPS, from three-month figures only (EPS does not add up across quarters)."""
    from datetime import date as d

    entries = facts.get("facts", {}).get("us-gaap", {}).get(EPS_CONCEPT, {}).get("units", {}).get("USD/shares", [])
    out = {}
    for e in entries:
        if "start" in e and 80 <= (d.fromisoformat(e["end"]) - d.fromisoformat(e["start"])).days <= 100:
            end = d.fromisoformat(e["end"])
            out[f"{end.year}-Q{(end.month - 1) // 3 + 1}"] = e["val"]
    return out


def compare(conn) -> int:
    """Stores, on each revenue or GAAP EPS guidance item for a reported quarter, the actual and the verdict."""
    from app.companies import by_ticker
    from app.ingestion.payments import quarterly_revenue
    from app.ingestion.sec_common import fetch_company_facts

    with conn.cursor() as cur:
        cur.execute("""
            SELECT id, entities FROM items WHERE kind = %s AND NOT (entities ? 'actual') AND (
              (entities->>'metric' ILIKE '%%revenue%%' AND entities->>'unit' IN ('usd_billions', 'usd_millions'))
              OR (entities->>'metric' ILIKE '%%per%%share%%' AND entities->>'unit' = 'usd_per_share' AND entities->>'basis' = 'GAAP'));
        """, (KIND,))
        rows = cur.fetchall()
    facts_by_ticker, done = {}, 0
    for item_id, e in rows:
        company = by_ticker(e["ticker"])
        key = period_key(e["period"], str(company.get("fiscal_year_end") or ""))
        if not key or not company["cik"]:
            continue
        if e["ticker"] not in facts_by_ticker:
            time.sleep(0.2)
            facts = fetch_company_facts(company["cik"])
            facts_by_ticker[e["ticker"]] = {"revenue": quarterly_revenue(facts), "eps": quarterly_eps(facts)}
        if e["unit"] == "usd_per_share":
            actual, source = facts_by_ticker[e["ticker"]]["eps"].get(key), "SEC company facts, GAAP diluted EPS"
        else:
            bn = facts_by_ticker[e["ticker"]]["revenue"].get(key)
            actual = None if bn is None else round(bn * (1 if e["unit"] == "usd_billions" else 1000), 3)
            source = "SEC company facts, total revenue"
        if actual is None:
            continue
        with conn.cursor() as cur:
            cur.execute("UPDATE items SET entities = entities || %s WHERE id = %s;", (json.dumps({
                "actual": actual, "actual_quarter": key, "verdict": verdict(actual, e["low"], e["high"]),
                "actual_source": source}), item_id))
        done += 1
    conn.commit()
    return done


def main(argv: Optional[list] = None) -> None:
    from app.ingestion.agentic import connect
    from app.podcasts import record_failure

    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--ticker")
    parser.add_argument("--limit", type=int, default=60)
    parser.add_argument("--compare-only", action="store_true")
    args = parser.parse_args(argv)

    started = time.monotonic()
    conn = connect()
    try:
        processed = failed = 0
        if not args.compare_only:
            for doc in releases(conn, args.ticker, args.limit):
                if time.monotonic() - started > RUN_BUDGET_MINUTES * 60:
                    print("Time budget used; the rest wait for the next run.")
                    break
                try:
                    print(f"{doc['source']} {doc['metadata'].get('period')}: {extract(conn, doc)}")
                    processed += 1
                except Exception as exc:  # noqa: BLE001 - one release must not stop the rest
                    conn.rollback()
                    record_failure(conn, doc["id"], str(exc))
                    failed += 1
                    print(f"Warning: {doc['title'][:70]}: {exc}", file=sys.stderr)
        compared = compare(conn)
        print(f"Done: {processed} releases read, {failed} failed; {compared} revenue guidance figures compared with results.")
        if failed and not processed:
            sys.exit(1)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
