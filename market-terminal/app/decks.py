"""The deck agent: figures from companies' quarterly investor presentations.

    python -m app.run app.decks                  # extract new decks, update company_deck_metrics
    python -m app.decks --ticker NVDA            # one company
    python -m app.decks --answers DIR --output metrics.json --no-db
                                                 # check pre-written answers, write the result to a file
    python -m app.decks --load metrics.json      # store a checked result in the database

Reads the PDFs in market-terminal/data/investor_pdfs/<TICKER>/ for the companies in
app/config/deck_metrics.yaml. For each deck it has not read (by SHA-256):
1. extracts the text of each page;
2. asks Claude Code for the figures listed for that company, each with the period
   it covers, the page and an exact quote from the page;
3. keeps a figure only if its quote is on that page and its value is written in
   the quote. Everything else is dropped and listed.

Decks also show comparison columns (the year-earlier quarter, the quarter before);
those figures fill quarters no deck of their own covers, but a deck's own quarter
always wins. Outlook figures are stored under the quarter they forecast.

The result is one signal, company_deck_metrics, with every company's quarters and,
for each figure, the file, page and quote it came from. Each deck is also a
document (kind investor_deck), so it is read once.
"""
import argparse
import hashlib
import json
import re
import sys
from datetime import date
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parents[1]
DECKS_DIR = ROOT / "data" / "investor_pdfs"
CONFIG_PATH = ROOT / "app" / "config" / "deck_metrics.yaml"
SIGNAL = "company_deck_metrics"
KIND = "investor_deck"
MAX_CHARS_FOR_MODEL = 90_000
UNITS = ("usd_bn", "usd_m", "pct")


def load_config(path: Path = CONFIG_PATH) -> dict:
    import yaml
    return yaml.safe_load(path.read_text())["companies"]


# --- Reading a deck ------------------------------------------------------------------

def page_texts(path: Path) -> list:
    import pdfplumber
    with pdfplumber.open(path) as pdf:
        return [re.sub(r"\s+", " ", page.extract_text() or "").strip() for page in pdf.pages]


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalise(text: str) -> str:
    text = text.replace("’", "'").replace("‘", "'").replace("–", "-").replace("—", "-")
    return re.sub(r"\s+", " ", text).strip().lower()


# --- Periods -------------------------------------------------------------------------

def quarter_of(period: str, style: str) -> Optional[str]:
    """A deck's name for a quarter as a calendar quarter, "2026-Q3"; None if it can't be read.

    fy_minus_1: "Q3 FY27", "Q3 FY 2027" -> 2026-Q3.  calendar: "Q3 2026", "Q3'26", "Q3’26" -> 2026-Q3.
    """
    text = period.replace("’", "'").upper()
    if style == "fy_minus_1":
        m = re.search(r"Q([1-4])\s*FY\s*'?(\d{4}|\d{2})\b", text)
        if not m:
            return None
        year = int(m.group(2)) + (2000 if len(m.group(2)) == 2 else 0) - 1
        return f"{year}-Q{m.group(1)}"
    m = re.search(r"Q([1-4])\s*'?\s*(\d{4}|\d{2})\b", text)
    if not m:
        return None
    year = int(m.group(2)) + (2000 if len(m.group(2)) == 2 else 0)
    return f"{year}-Q{m.group(1)}"


# --- Checking an answer ----------------------------------------------------------------

def number_forms(value: float) -> set:
    """Ways a figure can be written: 8546 -> {"8546", "8,546"}; 60.1 -> {"60.1"}; 75 -> {"75", "75.0"}."""
    forms = set()
    for decimals in (0, 1, 2, 3):
        rounded = round(value, decimals)
        if abs(rounded - value) < 1e-9:
            text = f"{abs(rounded):.{decimals}f}"
            forms |= {text, f"{abs(rounded):,.{decimals}f}"}
            if decimals == 0:
                forms |= {f"{abs(rounded):.1f}", f"{abs(rounded):,.1f}"}
    return forms


def written_in(value: float, quote: str) -> bool:
    found = set(re.findall(r"\d[\d,]*(?:\.\d+)?", quote))
    return bool(number_forms(value) & found)


def check(answer: dict, pages: list, company: dict) -> tuple:
    """(kept figures, reasons for dropped ones). A kept figure gains its calendar quarter."""
    kept, dropped = [], []
    metrics = company["metrics"]
    normalised_pages = [normalise(p) for p in pages]
    for f in answer.get("figures", []):
        label = f"{f.get('metric')} {f.get('period')}"
        if f.get("metric") not in metrics:
            dropped.append(f"{label}: not a listed metric")
            continue
        if f.get("unit") not in UNITS:
            dropped.append(f"{label}: unknown unit {f.get('unit')}")
            continue
        quarter = quarter_of(str(f.get("period", "")), company["periods"])
        if not quarter:
            dropped.append(f"{label}: period not understood")
            continue
        page, quote = int(f.get("page") or 0), str(f.get("quote", ""))
        if not (1 <= page <= len(pages)) or len(quote) < 3 or normalise(quote) not in normalised_pages[page - 1]:
            dropped.append(f"{label}: quote not on page {page}")
            continue
        if f["metric"].startswith("guide_"):
            # An outlook may state a midpoint ("$130.0 billion +/- 3%") or a range ("71.0% - 72.0%");
            # the other end is worked out, so one of the two must be written.
            ends = [f.get("low"), f.get("high")]
            ok = written_in(float(f["value"]), quote) or (None not in ends and all(written_in(float(v), quote) for v in ends))
        else:
            ok = written_in(float(f["value"]), quote)
        if not ok:
            dropped.append(f"{label}: {f['value']} not in its quote")
            continue
        kept.append(dict(f, quarter=quarter))
    return kept, dropped


# --- The model's part -------------------------------------------------------------------

SYSTEM = """You extract figures from a company's quarterly investor presentation for an
independent market analyst. Copy numbers exactly as the deck writes them.

Rules:
- Extract only the metrics listed. Skip a metric the deck does not state.
- For each figure give the period exactly as the deck names it (for example "Q3 FY27" or
  "Q3'26"), the value in the deck's own unit (usd_bn for "$ in billions" or "$57.0B",
  usd_m for "$ in millions" tables, pct for percentages), the page from the [p. N] markers,
  and a quote copied character for character from that page that contains the value.
- Also extract comparison columns the deck shows (the year-earlier quarter, the previous
  quarter) as separate figures with their own period.
- For outlook figures (metrics starting guide_), the period is the quarter forecast; give the
  midpoint as the value and, where the deck gives a range, low and high in the same unit
  ("$130.0 billion plus or minus 3%" is low 126.1, high 133.9).
- Use the deck's own words in the quote; never paraphrase."""


def schema(company: dict) -> dict:
    return {
        "type": "object", "additionalProperties": False, "required": ["deck_period", "figures"],
        "properties": {
            "deck_period": {"type": "string", "description": "The quarter the deck reports, as the deck names it."},
            "figures": {"type": "array", "items": {
                "type": "object", "additionalProperties": False,
                "required": ["metric", "period", "value", "unit", "page", "quote"],
                "properties": {
                    "metric": {"type": "string", "enum": list(company["metrics"])},
                    "period": {"type": "string"}, "value": {"type": "number"},
                    "low": {"type": "number"}, "high": {"type": "number"},
                    "unit": {"type": "string", "enum": list(UNITS)},
                    "page": {"type": "integer"}, "quote": {"type": "string"}}}},
        },
    }


def prompt(ticker: str, company: dict, pages: list) -> str:
    from app.llm import untrusted
    lines = [f"Company: {company['name']} ({ticker}). Metrics to extract:"]
    lines += [f"- {key}: {definition}" for key, definition in company["metrics"].items()]
    text, total = [], 0
    for n, page in enumerate(pages, 1):
        chunk = f"\n[p. {n}] {page}"
        if total + len(chunk) > MAX_CHARS_FOR_MODEL:
            break
        text.append(chunk)
        total += len(chunk)
    lines += ["", "The deck, page by page:", untrusted("deck", "".join(text)), "",
              "Return the figures as JSON in the required format."]
    return "\n".join(lines)


def ask_model(ticker: str, company: dict, pages: list) -> dict:
    from app.llm import generate
    result = generate(prompt(ticker, company, pages), system=SYSTEM, task=f"{ticker} deck extraction",
                      schema=schema(company))
    if result.provider != "claude":
        raise RuntimeError(f"Claude Code unavailable ({result.fallback_reason}); deck figures are only taken from Claude")
    return result.data or {}


# --- Combining decks --------------------------------------------------------------------

def to_stored(figure: dict) -> dict:
    """A figure in US$ billions or percent, with where it came from."""
    def scale(v):
        return None if v is None else (float(v) / 1000 if figure["unit"] == "usd_m" else float(v))
    out = {"value": scale(figure["value"]), "unit": "pct" if figure["unit"] == "pct" else "usd_bn",
           "page": figure["page"], "quote": figure["quote"], "file": figure["file"], "own": figure["own"]}
    for k in ("low", "high"):
        if figure.get(k) is not None:
            out[k] = scale(figure[k])
    return out


def merge(metadata: dict, ticker: str, company: dict, deck: dict) -> dict:
    """Adds one checked deck to the signal's metadata. A deck's own quarter beats comparison columns."""
    entry = metadata.setdefault("companies", {}).setdefault(ticker, {"name": company["name"], "note": company["note"],
                                                                     "quarters": {}, "decks": []})
    entry["name"], entry["note"] = company["name"], company["note"]
    entry["decks"] = [d for d in entry["decks"] if d["sha256"] != deck["sha256"]] + [
        {k: deck[k] for k in ("file", "sha256", "quarter", "kept", "dropped")}]
    for figure in deck["figures"]:
        own = figure["quarter"] == deck["quarter"] or figure["metric"].startswith("guide_")
        stored = to_stored(dict(figure, file=deck["file"], own=own))
        slot = entry["quarters"].setdefault(figure["quarter"], {})
        current = slot.get(figure["metric"])
        if current is None or (own and not current.get("own")) or (own == current.get("own") and deck["quarter"] >= current.get("from_quarter", "")):
            slot[figure["metric"]] = dict(stored, from_quarter=deck["quarter"])
    entry["quarters"] = dict(sorted(entry["quarters"].items()))
    return metadata


def process_deck(path: Path, ticker: str, company: dict, answer: dict) -> dict:
    pages = page_texts(path)
    kept, dropped = check(answer, pages, company)
    quarter = quarter_of(str(answer.get("deck_period", "")), company["periods"])
    if not quarter:
        raise ValueError(f"{path.name}: deck period {answer.get('deck_period')!r} not understood")
    return {"file": f"{ticker}/{path.name}", "sha256": sha256_of(path), "quarter": quarter,
            "figures": kept, "kept": len(kept), "dropped": dropped}


def decks_for(ticker: str, root: Path = DECKS_DIR) -> list:
    """The company's PDFs, one per distinct file content."""
    seen, out = set(), []
    for path in sorted((root / ticker).glob("*.pdf")):
        digest = sha256_of(path)
        if digest not in seen:
            seen.add(digest)
            out.append(path)
    return out


# --- Storage -----------------------------------------------------------------------------

def read_shas(conn) -> set:
    with conn.cursor() as cur:
        cur.execute("SELECT metadata->>'sha256' FROM documents WHERE kind = %s AND status = 'summarised';", (KIND,))
        return {row[0] for row in cur.fetchall()}


def store(conn, metadata: dict, decks: list) -> None:
    from psycopg2.extras import Json
    from app import documents
    with conn.cursor() as cur:
        for statement in documents.SCHEMA_STATEMENTS:
            cur.execute(statement)
        for deck in decks:
            ticker = deck["file"].split("/")[0]
            cur.execute("""
                INSERT INTO documents (kind, source, title, published_at, dedupe_key, categories, status, metadata)
                VALUES (%s, %s, %s, NULL, %s, %s, 'summarised', %s)
                ON CONFLICT (dedupe_key) DO UPDATE SET status = 'summarised', metadata = EXCLUDED.metadata, updated_at = NOW();
            """, (KIND, ticker, deck["file"], documents.dedupe_key(KIND, guid=deck["sha256"]), ["ai"],
                  Json({k: deck[k] for k in ("file", "sha256", "quarter", "kept", "dropped")})))
        metadata["as_of"] = date.today().isoformat()
        quarters = sum(len(c["quarters"]) for c in metadata.get("companies", {}).values())
        cur.execute("""
            INSERT INTO signals (signal_name, date, value, metadata) VALUES (%s, %s, %s, %s)
            ON CONFLICT (signal_name, date) DO UPDATE SET value = EXCLUDED.value, metadata = EXCLUDED.metadata;
        """, (SIGNAL, date.today(), quarters, Json(metadata)))
    conn.commit()


def describe(metadata: dict) -> str:
    parts = []
    for ticker, c in metadata.get("companies", {}).items():
        quarters = sorted(c["quarters"])
        parts.append(f"{ticker} {len(quarters)} quarters ({quarters[0]} to {quarters[-1]})" if quarters else f"{ticker} none")
    return f"{SIGNAL}: " + "; ".join(parts)


def main(argv: Optional[list] = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--ticker", help="one company")
    parser.add_argument("--root", type=Path, default=DECKS_DIR, help="folder of <TICKER>/ PDF folders")
    parser.add_argument("--answers", type=Path, help="folder of pre-written answers, <file name>.json, instead of the model")
    parser.add_argument("--no-db", action="store_true", help="read and write nothing in the database")
    parser.add_argument("--output", type=Path, help="write the combined result here")
    parser.add_argument("--load", type=Path, help="store a result written by --output, and do nothing else")
    args = parser.parse_args(argv)

    if args.load:
        from app.ingestion.agentic import connect
        saved = json.loads(args.load.read_text())
        conn = connect()
        try:
            store(conn, saved["metadata"], saved["decks"])
        finally:
            conn.close()
        print(describe(saved["metadata"]))
        return

    config = load_config()
    conn = None
    metadata, done = {"companies": {}}, set()
    if not args.no_db:
        from app.ingestion.agentic import connect, latest_metadata
        conn = connect()
        metadata = latest_metadata(conn, SIGNAL) or metadata
        done = read_shas(conn)

    processed, failures = [], []
    for ticker, company in config.items():
        if args.ticker and ticker != args.ticker:
            continue
        for path in decks_for(ticker, args.root):
            digest = sha256_of(path)
            if digest in done:
                continue
            try:
                if args.answers:
                    answer_path = args.answers / f"{ticker}__{path.stem}.json"
                    if not answer_path.exists():
                        continue
                    answer = json.loads(answer_path.read_text())
                else:
                    answer = ask_model(ticker, company, page_texts(path))
                deck = process_deck(path, ticker, company, answer)
            except Exception as exc:  # noqa: BLE001 - one bad deck must not stop the rest
                failures.append(f"{ticker}/{path.name}: {exc}")
                continue
            merge(metadata, ticker, company, deck)
            processed.append(deck)
            print(f"{deck['file']}: {deck['quarter']}, {deck['kept']} figures kept, {len(deck['dropped'])} dropped")
            for reason in deck["dropped"]:
                print(f"  dropped {reason}")

    if args.output:
        args.output.write_text(json.dumps({"metadata": metadata, "decks": processed}, indent=1))
    if conn is not None:
        try:
            if processed:
                store(conn, metadata, processed)
        finally:
            conn.close()
    print(describe(metadata))
    for failure in failures:
        print(f"Failed: {failure}", file=sys.stderr)
    if failures:
        sys.exit(1)


if __name__ == "__main__":
    main()
