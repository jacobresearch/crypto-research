"""The deck agent: figures from companies' quarterly investor presentations.

    python -m app.run app.decks                  # extract new decks, update company_deck_metrics
    python -m app.decks --ticker NVDA            # one company
    python -m app.decks --answers DIR --output metrics.json --no-db
                                                 # check pre-written answers, write the result to a file
    python -m app.decks --load metrics.json      # store a checked result in the database

Reads the PDFs (and PowerPoint files, for Microsoft) in
market-terminal/data/investor_pdfs/<TICKER>/ for the companies in
app/config/deck_metrics.yaml (a company marked enabled: false is skipped).
For each deck it has not read (by SHA-256):
1. extracts the text of each page;
2. asks Claude Code for the figures listed for that company, each with the period
   it covers, the page and an exact quote from the page;
3. keeps a figure only if its quote is on that page and its value is written in
   the quote. Everything else is dropped and listed.

Decks also show comparison columns (the year-earlier quarter, the quarter before);
those figures fill quarters no deck of their own covers, but a deck's own quarter
always wins. Outlook figures are stored under the quarter they forecast.

Each stored figure carries what the validation checklist asks for: the file, page and
quote; the period as the document writes it and its calendar quarter; unit and
currency; whether it is reported or an outlook; its basis (quarter, trailing twelve
months or a balance at period end); and its validation status (quote-checked by this
agent; spot-checked once a person has compared it with the page). When a later
document restates a figure, the earlier value is kept in the figure's history.

Companies marked enabled: sample have only their three newest documents read, so a
few quarters can be checked by hand before the full history is extracted. Where a
company publishes no deck, `filings` (a file-name pattern) points at its earnings
releases in the SEC filings archive (data/filings/<TICKER>/<quarter>/).

The result is one signal, company_deck_metrics, with every company's quarters and,
for each figure, the file, page and quote it came from. Each deck is also a
document (kind investor_deck), so it is read once.
"""
import argparse
import hashlib
import json
import re
import sys
import time
import zipfile
from datetime import date
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parents[1]
DECKS_DIR = ROOT / "data" / "investor_pdfs"
FILINGS_DIR = ROOT / "data" / "filings"
SAMPLE_SIZE = 3
RESTATED = 0.005  # a later value more than 0.5% away from the stored one is a restatement
CONFIG_PATH = ROOT / "app" / "config" / "deck_metrics.yaml"
SIGNAL = "company_deck_metrics"
KIND = "investor_deck"
MAX_CHARS_FOR_MODEL = 90_000
UNITS = ("usd_bn", "usd_m", "pct")
# Companies reporting in another currency (company `currency: JPY`) give figures in that
# currency, never converted: jpy_bn for "billions of yen", jpy_m for "millions of yen".


def units_for(company: dict) -> tuple:
    cur = str(company.get("currency") or "USD").lower()
    units = UNITS if cur == "usd" else (f"{cur}_bn", f"{cur}_m", "pct")
    return units + ("usd_k",) if cur == "usd" and company.get("allow_thousands") else units


TEMPLATES_PATH = ROOT / "app" / "config" / "sector_templates.yaml"


AUTO_PATH = ROOT / "app" / "config" / "deck_companies_auto.yaml"
# Decks from the SEC route (deck_companies_auto.yaml) read per run, newest first, so the first
# pass over ~190 companies is spread over a few weeks and stays inside the daily model caps.
MAX_AUTO_DECKS_PER_RUN = 40


def auto_companies(root: Path = DECKS_DIR, path: Path = AUTO_PATH) -> dict:
    """Companies added through the SEC route whose fiscal year the deck agent can name quarters for."""
    import yaml
    if not path.exists():
        return {}
    out = {}
    for ticker, c in (yaml.safe_load(path.read_text()).get("companies") or {}).items():
        sec = root / ticker / ".sec.json"
        if not sec.exists():
            continue
        info = json.loads(sec.read_text())
        if not info.get("periods"):
            continue
        out[ticker] = {"name": c["name"], "periods": info["periods"], "categories": c.get("categories", []),
                       "template": c["template"], "auto": True}
    return out


def load_config(path: Path = CONFIG_PATH, templates_path: Path = TEMPLATES_PATH, auto: bool = True) -> dict:
    """Companies from deck_metrics.yaml, then those added through the SEC route, each with its
    sector template's metrics added (the company's own definition of a key wins)."""
    import yaml
    companies = yaml.safe_load(path.read_text())["companies"]
    if auto:
        for ticker, c in auto_companies().items():
            companies.setdefault(ticker, c)
    templates = yaml.safe_load(templates_path.read_text())["templates"] if templates_path.exists() else {}
    for ticker, company in companies.items():
        if company.get("template"):
            company["metrics"] = {**templates[company["template"]], **(company.get("metrics") or {})}
        company.setdefault("note", "")
    return companies


# --- Reading a deck ------------------------------------------------------------------

def html_texts(path: Path, size: int = 4000) -> list:
    """An HTML earnings release as text, cut into pages of about `size` characters at sentence ends."""
    import html as html_lib
    raw = path.read_text(errors="replace")
    raw = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", raw)
    text = re.sub(r"\s+", " ", html_lib.unescape(re.sub(r"<[^>]+>", " ", raw))).strip()
    pages, start = [], 0
    while start < len(text):
        end = min(len(text), start + size)
        if end < len(text):
            cut = text.rfind(". ", start + size // 2, end)
            end = cut + 1 if cut > 0 else end
        pages.append(text[start:end].strip())
        start = end
    return pages


def page_texts(path: Path) -> list:
    if path.suffix.lower() == ".pptx":
        return slide_texts(path)
    if path.suffix.lower() in (".htm", ".html"):
        return html_texts(path)
    import pdfplumber
    with pdfplumber.open(path) as pdf:
        return [re.sub(r"\s+", " ", page.extract_text() or "").strip() for page in pdf.pages]


def slide_texts(path: Path) -> list:
    """The text of each slide of a PowerPoint file, in order (a .pptx is a zip of XML)."""
    import html
    with zipfile.ZipFile(path) as z:
        names = sorted((n for n in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)),
                       key=lambda n: int(re.search(r"(\d+)", n.rsplit("/", 1)[-1]).group(1)))
        slides = []
        for name in names:
            xml = z.read(name).decode("utf-8", "replace")
            paragraphs = [" ".join(re.findall(r"<a:t>([^<]*)</a:t>", p)) for p in re.split(r"</a:p>", xml)]
            slides.append(re.sub(r"\s+", " ", html.unescape(" ".join(t for t in paragraphs if t))).strip())
        return slides


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalise(text: str) -> str:
    text = re.sub(APOSTROPHES, "'", text).replace("–", "-").replace("—", "-")
    return re.sub(r"\s+", " ", text).strip().lower()


# --- Periods -------------------------------------------------------------------------

# How each style's fiscal quarters map to calendar quarters: fiscal (year, quarter) ->
# (years to add, calendar quarter). Fiscal quarters that end a month or two from a
# calendar quarter are filed under the nearest one (NVIDIA's October quarter is Q3).
FISCAL = {
    "calendar": {1: (0, 1), 2: (0, 2), 3: (0, 3), 4: (0, 4)},
    "fy_minus_1": {1: (-1, 1), 2: (-1, 2), 3: (-1, 3), 4: (-1, 4)},  # year ends late January (NVIDIA)
    "fy_june": {1: (-1, 3), 2: (-1, 4), 3: (0, 1), 4: (0, 2)},       # year ends June (Microsoft)
    "fy_sept": {1: (-1, 4), 2: (0, 1), 3: (0, 2), 4: (0, 3)},        # year ends around 1 September (Micron)
    "fy_april": {1: (0, 2), 2: (0, 3), 3: (0, 4), 4: (1, 1)},        # year starts April, named by its start (FANUC's FY2026)
}
QUARTER_FORMS = (
    (r"FY\s*'?(\d{4}|\d{2})\s*-?\s*Q([1-4])\b", (2, 1)),                   # FY27 Q1
    (r"\bF?Q([1-4])\s*[-']?\s*(?:FY\s*)?'?\s*(\d{4}|\d{2})\b", (1, 2)),     # Q3 FY27, Q3'26, Q3 2026, FQ1-27
    (r"\b([1-4])Q\s*'?(\d{4}|\d{2})\b", (1, 2)),                            # 3Q26 (TSMC)
    (r"\b(\d{4})\s*Q([1-4])\b", (2, 1)),                                   # 2026Q2 (FANUC)
)


# Apostrophes as decks write them: Coinbase's "Q1ʼ26" uses a modifier letter, not a quote mark.
APOSTROPHES = "[’‘ʼʹ′`´]"
MONTH_NAMES = ("JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC")
MONTHS_ENDED = re.compile(r"\b(?:(THREE|SIX|NINE|TWELVE|3|6|9|12)[\s-]+MONTHS?(?:\s+PERIOD)?|QUARTER)\s+(?:ENDED|ENDING)\s+"
                          r"(" + "|".join(MONTH_NAMES) + r")[A-Z]*\.?\s+(?:\d{1,2}(?:ST|ND|RD|TH)?,?\s+)?(\d{4})\b")


def calendar_quarter(months) -> str:
    """The calendar quarter nearest the end date MONTHS_ENDED found (January belongs to the last Q4)."""
    quarter = (MONTH_NAMES.index(months.group(2)) - 1) // 3
    year = int(months.group(3))
    return f"{year - 1}-Q4" if quarter < 0 else f"{year}-Q{quarter + 1}"


def deck_quarter(period: str, style: str) -> Optional[str]:
    """The quarter a deck reports. Results "for the six months ended September 30" are the September
    quarter's deck, although its six-month figures are not that quarter's figures (quarter_of drops them)."""
    months = MONTHS_ENDED.search(re.sub(APOSTROPHES, "'", period).upper())
    period = re.sub(r"(?i)\s+(?:and|&)\s+full[\s-]year\b", "", period)  # "Fourth Quarter and Full Year 2025"
    return calendar_quarter(months) if months else quarter_of(period, style)


def quarter_of(period: str, style: str) -> Optional[str]:
    """A deck's name for a quarter as a calendar quarter, "2026-Q3"; None if it can't be read.

    fy_minus_1: "Q3 FY27" -> 2026-Q3.  fy_june: "FY27 Q1" -> 2026-Q3.  fy_sept: "FQ1-27" -> 2026-Q4.
    calendar: "Q3 2026", "Q3'26", "3Q26" -> 2026-Q3.
    """
    text = re.sub(APOSTROPHES, "'", period).upper()
    months = MONTHS_ENDED.search(text)
    if months:
        # Six or nine months to a date is a cumulative figure, never a quarter's.
        return calendar_quarter(months) if months.group(1) in (None, "THREE", "3") else None
    if re.search(r"\b(?:SIX|NINE|TWELVE|6|9|12)[\s-]+MONTHS?\b", text) and not re.search(r"\b(?:TRAILING|LAST|TTM|LTM)\b", text):
        return None
    text = re.sub(r"\b([1-4])(?:ST|ND|RD|TH)\s+QUARTER\b", r"Q\1", text)   # "4th Quarter (3 months) of FY 2015"
    text = re.sub(r"\(\s*(?:3|THREE)[\s-]+MONTHS?\s*\)\s*(?:OF\b)?", " ", text)
    # Words to the Q form: "Fourth Quarter 2023" -> "Q4 2023", "Q2 Fiscal 2027" -> "Q2 FY2027".
    for word, n in (("FIRST", 1), ("SECOND", 2), ("THIRD", 3), ("FOURTH", 4)):
        text = re.sub(rf"\b{word}\s+(?:FISCAL\s+)?QUARTER\b(?:\s+OF)?(?:\s+FISCAL)?", f"Q{n}" + (" FY" if "FISCAL" in text else ""), text)
    text = re.sub(r"\bFISCAL\s*(?:YEAR\s*)?", "FY", text)
    for pattern, (q_group, y_group) in QUARTER_FORMS:
        m = re.search(pattern, text)
        if m:
            year = int(m.group(y_group)) + (2000 if len(m.group(y_group)) == 2 else 0)
            add, quarter = FISCAL[style][int(m.group(q_group))]
            return f"{year + add}-Q{quarter}"
    return None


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
        if f.get("unit") not in units_for(company):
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

SYSTEM = """You extract figures from a company's quarterly investor presentation (or, where it
publishes none, its earnings release) for an independent market analyst. Copy numbers
exactly as the document writes them.

Rules:
- Extract only the metrics listed. Skip a metric the deck does not state; never work one out
  from other figures, convert currencies or estimate.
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
            "deck_period_end": {"type": "string", "description": "The date the reported quarter ended, as the document writes it (for example 'September 30, 2026'), if it says."},
            "figures": {"type": "array", "items": {
                "type": "object", "additionalProperties": False,
                "required": ["metric", "period", "value", "unit", "page", "quote"],
                "properties": {
                    "metric": {"type": "string", "enum": list(company["metrics"])},
                    "period": {"type": "string"}, "value": {"type": "number"},
                    "low": {"type": "number"}, "high": {"type": "number"},
                    "unit": {"type": "string", "enum": list(units_for(company))},
                    "page": {"type": "integer"}, "quote": {"type": "string"}}}},
        },
    }


def prompt(ticker: str, company: dict, pages: list) -> str:
    from app.llm import untrusted
    lines = [f"Company: {company['name']} ({ticker}). Metrics to extract:"]
    lines += [f"- {key}: {definition}" for key, definition in company["metrics"].items()]
    if str(company.get("currency") or "USD").upper() != "USD":
        cur = company["currency"].lower()
        lines += ["", f"This company reports in {company['currency'].upper()}. Give money figures in that currency, "
                      f"never converted: {cur}_bn for billions, {cur}_m for millions."]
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
    from app.llm import generate, trusted
    result = generate(prompt(ticker, company, pages), system=SYSTEM, task=f"{ticker} deck extraction",
                      schema=schema(company))
    if not trusted(result):
        raise RuntimeError(f"Claude Code and Codex unavailable ({result.fallback_reason}); deck figures are only taken from Claude or Codex")
    return result.data or {}


# --- Combining decks --------------------------------------------------------------------

def kind_of(metric: str) -> str:
    """reported, or outlook for a company's guidance. Nothing extracted is ever calculated."""
    return "outlook" if metric.startswith("guide_") else "reported"


NON_GAAP = ("non_gaap", "adjusted", "ebitda", "free_cash_flow", "fee_related", "distributable")
GAAP = ("revenue", "operating_income", "net_income", "gross_margin", "capex")


def accounting_of(metric: str) -> str:
    """GAAP, non-GAAP or KPI. GAAP and non-GAAP figures are never compared or mixed."""
    name = metric.removeprefix("guide_") if hasattr(metric, "removeprefix") else metric[6:] if metric.startswith("guide_") else metric
    if any(w in name for w in NON_GAAP):
        return "non-GAAP"
    if name.endswith("_gaap") or name in GAAP or name.endswith("_revenue") or name.endswith("_operating_income"):
        return "GAAP"
    return "KPI"


def basis_of(metric: str) -> str:
    """quarter, ttm (trailing twelve months) or balance (a stock at period end)."""
    if metric.endswith("_ttm"):
        return "ttm"
    if any(w in metric for w in ("rpo", "assets", "balance", "outstanding")):
        return "balance"
    return "quarter"


def to_stored(figure: dict) -> dict:
    """A figure in billions of its reporting currency (US$ unless stated) or percent, with where it came from."""
    cur = "pct" if figure["unit"] == "pct" else figure["unit"].split("_")[0]
    def scale(v):
        divisor = {"k": 1_000_000, "m": 1_000}.get(figure["unit"].split("_")[-1], 1)
        return None if v is None else float(v) / divisor
    out = {"value": scale(figure["value"]), "unit": "pct" if cur == "pct" else f"{cur}_bn",
           "page": figure["page"], "quote": figure["quote"], "file": figure["file"], "own": figure["own"],
           "period": figure.get("period"), "currency": "USD" if cur == "pct" else cur.upper(), "kind": kind_of(figure["metric"]),
           "basis": basis_of(figure["metric"]), "accounting": accounting_of(figure["metric"]),
           "validation": "quote-checked"}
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
            new = dict(stored, from_quarter=deck["quarter"])
            if current is not None:
                if current.get("validation") == "spot-checked" and current.get("value") == new["value"]:
                    new["validation"] = "spot-checked"
                history = list(current.get("history", []))
                if _restated(current.get("value"), new["value"]) and current.get("file") != new["file"]:
                    history.append({k: current.get(k) for k in ("value", "file", "page", "from_quarter")})
                if history:
                    new["history"] = history
            slot[figure["metric"]] = new
    if deck.get("period_end") or deck.get("period_label"):
        entry.setdefault("periods", {})[deck["quarter"]] = {
            "label": deck.get("period_label"), "ends": deck.get("period_end"), "file": deck["file"]}
    entry["quarters"] = dict(sorted(entry["quarters"].items()))
    return metadata


def _restated(old, new) -> bool:
    if old is None or new is None:
        return False
    return abs(new - old) > RESTATED * max(abs(old), 1e-9)


def process_deck(path: Path, ticker: str, company: dict, answer: dict) -> dict:
    pages = page_texts(path)
    kept, dropped = check(answer, pages, company)
    quarter = deck_quarter(str(answer.get("deck_period", "")), company["periods"])
    if not quarter:
        raise ValueError(f"{path.name}: deck period {answer.get('deck_period')!r} not understood")
    return {"file": f"{ticker}/{path.name}", "sha256": sha256_of(path), "quarter": quarter,
            "figures": kept, "kept": len(kept), "dropped": dropped, "chars": sum(len(p) for p in pages),
            "period_label": str(answer.get("deck_period") or "") or None, "period_end": answer.get("deck_period_end") or None}


WORD_QUARTER = {"FIRST": 1, "SECOND": 2, "THIRD": 3, "FOURTH": 4}


def recency(path: Path, folder: Path) -> tuple:
    """(year, quarter) a document reports, from its filings-archive folder or the collector's
    record of the period it was listed under, or the month in its name; (0, 0) when unknown."""
    m = re.fullmatch(r"(\d{4})-Q([1-4])", path.parent.name)
    if m:
        return int(m.group(1)), int(m.group(2))
    try:
        period = json.loads((folder / ".sources.json").read_text()).get(path.name, {}).get("period", "")
    except (OSError, ValueError):
        period = ""
    year = re.search(r"(20\d{2})", period)
    q = re.search(r"Q([1-4])", period.upper()) or re.search(r"(FIRST|SECOND|THIRD|FOURTH)", period.upper())
    if not year:
        # FANUC's files carry the month the quarter ended in their name: financialresult202609_e.pdf.
        m = re.search(r"(?<!\d)(20\d{2})(0[1-9]|1[0-2])(?!\d)", path.stem)
        return (int(m.group(1)), (int(m.group(2)) + 2) // 3) if m else (0, 0)
    quarter = int(q.group(1)) if q and q.group(1).isdigit() else WORD_QUARTER.get(q.group(1), 0) if q else 0
    return int(year.group(1)), quarter


def decks_for(ticker: str, root: Path = DECKS_DIR, company: Optional[dict] = None, filings: Path = FILINGS_DIR) -> list:
    """The company's documents, one per distinct file content: PDFs and PowerPoint files in its
    folder, plus earnings releases in the filings archive matching its `filings` pattern.
    With enabled: sample, only the newest SAMPLE_SIZE (by modification time)."""
    company = company or {}
    folder = root / ticker
    paths = [*folder.glob("*.pdf"), *folder.glob("*.pptx")]
    if company.get("auto"):  # the SEC route saves earnings releases as HTML exhibits
        paths += [*folder.glob("*.htm"), *folder.glob("*.html")]
    if company.get("filings"):
        pattern = re.compile(company["filings"], re.I)
        paths += [p for p in (filings / ticker).glob("*/*.htm") if pattern.search(p.name)]
    if company.get("enabled") == "sample":
        paths = sorted(paths, key=lambda p: recency(p, folder), reverse=True)[:SAMPLE_SIZE]
    seen, out = set(), []
    ordered = sorted(paths, key=lambda p: recency(p, folder), reverse=True) if company.get("auto") else sorted(paths)
    for path in ordered:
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
            """, (KIND, ticker, deck["file"], documents.dedupe_key(KIND, guid=deck["sha256"]), deck.get("categories") or ["ai"],
                  Json({k: deck[k] for k in ("file", "sha256", "quarter", "kept", "dropped", "chars", "seconds") if k in deck})))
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

    processed, failures, unreadable = [], [], []
    auto_read = 0
    for ticker, company in config.items():
        if (args.ticker and ticker != args.ticker) or company.get("enabled") is False:
            continue
        for path in decks_for(ticker, args.root, company):
            digest = sha256_of(path)
            if digest in done:
                continue
            if company.get("auto") and not args.ticker:
                if auto_read >= MAX_AUTO_DECKS_PER_RUN:
                    break
                auto_read += 1
            started = time.monotonic()
            try:
                if args.answers:
                    answer_path = args.answers / f"{ticker}__{path.stem}.json"
                    if not answer_path.exists():
                        continue
                    answer = json.loads(answer_path.read_text())
                else:
                    pages = page_texts(path)
                    if not any(pages):  # every slide is a picture (Microsoft since 2026)
                        unreadable.append(f"{ticker}/{path.name}")
                        continue
                    answer = ask_model(ticker, company, pages)
                deck = process_deck(path, ticker, company, answer)
            except Exception as exc:  # noqa: BLE001 - one bad deck must not stop the rest
                failures.append(f"{ticker}/{path.name}: {exc}")
                continue
            deck["seconds"] = round(time.monotonic() - started, 1)
            deck["categories"] = company.get("categories") or ["ai"]
            merge(metadata, ticker, company, deck)
            processed.append(deck)
            print(f"{deck['file']}: {deck['quarter']}, {deck['kept']} figures kept, {len(deck['dropped'])} dropped"
                  f" ({deck['seconds']}s, {deck['chars']:,} characters read)")
            for reason in deck["dropped"]:
                print(f"  dropped {reason}")

    if args.output:
        args.output.write_text(json.dumps({"metadata": metadata, "decks": processed}, indent=1))
    had_failures = bool(metadata.get("last_run_failures"))
    metadata["last_run_failures"] = failures
    if conn is not None:
        try:
            if processed or failures or had_failures:  # the Data page lists the last run's failures
                store(conn, metadata, processed)
        finally:
            conn.close()
    if processed:
        seconds = sum(d["seconds"] for d in processed)
        print(f"Read {len(processed)} documents in {seconds / 60:.1f} minutes "
              f"({seconds / len(processed):.0f}s each, {sum(d['chars'] for d in processed):,} characters).")
    print(describe(metadata))
    for name in unreadable:
        print(f"Note: {name} skipped: its pages are pictures with no readable text")
    for failure in failures:
        print(f"Failed: {failure}", file=sys.stderr)
    if failures:
        sys.exit(1)


if __name__ == "__main__":
    main()
