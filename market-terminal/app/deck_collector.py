"""The deck collector: downloads companies' quarterly investor presentations.

    python -m app.run app.deck_collector            # every company in deck_sources.yaml
    python -m app.deck_collector --ticker COIN      # one company
    python -m app.deck_collector --dry-run          # list what would be downloaded

For each company in app/config/deck_sources.yaml it finds the quarterly documents
published since `start_year` and saves new ones to
market-terminal/data/investor_pdfs/<TICKER>/, where the deck agent (app.decks)
reads them. It finds them in one of four ways:

1. the Q4 platform feed most US investor relations sites run on
   (<ir>/feed/FinancialReport.svc/GetFinancialReportList), which lists each
   quarter's documents with a category;
2. a results page per quarter (`page_template`, TSMC);
3. addresses built per fiscal quarter (`files`, Microsoft's slides);
4. otherwise listing pages (`pages`, or the ir page): PDF links whose address or
   text says presentation, slides or deck, or match the company's own pattern.

Each quarter gives up to three kinds of document:
- presentation: always kept, in the company folder, for the deck agent;
- release (earnings release): put in the company folder when the quarter has no
  presentation, so the deck agent reads it instead; otherwise kept in releases/
  only if the company lists release under `documents`;
- transcript: kept in transcripts/ only if listed under `documents`. Transcripts
  stay private: nothing reads them for the website.
Filings, annual reports and proxy statements are skipped.

A file is downloaded once: a manifest in each folder (.sources.json) records its
address, the reporting period it came under, its size and hash. A file already in
the folder (saved by hand, say) is never replaced, and a download identical to a
file already there is not kept. Only PDFs (and PowerPoint files) are saved.
"""
import argparse
import hashlib
import io
import json
import re
import sys
import time
import zipfile
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Optional
from urllib.parse import parse_qs, unquote, urljoin, urlparse

import requests

ROOT = Path(__file__).resolve().parents[1]
DECKS_DIR = ROOT / "data" / "investor_pdfs"
SOURCES_PATH = ROOT / "app" / "config" / "deck_sources.yaml"
AUTO_PATH = ROOT / "app" / "config" / "deck_companies_auto.yaml"
AUTO_START_YEAR = 2025  # the SEC route: about two years of quarters per company
MANIFEST = ".sources.json"
USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
TIMEOUT_SECONDS = 60
MAX_BYTES = 80 * 1024 * 1024
PAUSE_SECONDS = 1.0
SUBFOLDER = {"presentation": "", "release": "releases", "transcript": "transcripts"}

WANTED = re.compile(r"presentation|slides|deck", re.I)
RELEASE = re.compile(r"earnings[ _-]?release|press[ _-]?release|news[ _-]?release|results", re.I)
TRANSCRIPT = re.compile(r"transcript", re.I)
LETTER = re.compile(r"shareholder[ _-]?letter|letter[ _-]?to[ _-]?shareholders", re.I)
UNWANTED = re.compile(r"proxy|annual[ _-]?report|10-?[kq]\b|form 10|tenq|prepared[ _-]?remarks|fact[ _-]?sheet|esg|sustainab", re.I)


def load_sources(path: Path = SOURCES_PATH) -> dict:
    import yaml
    return yaml.safe_load(path.read_text())


def session() -> requests.Session:
    s = requests.Session()
    # The headers a browser sends: some investor sites refuse requests without them.
    s.headers.update({"User-Agent": USER_AGENT,
                      "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,application/pdf,*/*;q=0.8",
                      "Accept-Language": "en-GB,en;q=0.9"})
    return s


# --- Sorting documents ---------------------------------------------------------------------

def kind_of(label: str, category: str = "") -> Optional[str]:
    """presentation, release, transcript or None, from a document's category, title and file name."""
    category = category.lower()
    if TRANSCRIPT.search(label) or category == "transcript":
        return "transcript"
    if UNWANTED.search(label) or category in ("tenq", "tenk", "proxy", "annual", "filing", "remarks", "webcast"):
        return None
    if category == "presentation" or WANTED.search(label) or LETTER.search(label):
        return "presentation"  # a quarterly shareholder letter is Coinbase's deck
    if category in ("news", "news-pdf", "earnings release", "press release") or RELEASE.search(label):
        return "release"
    return None


def choose(docs: list, documents: list) -> list:
    """From one quarter's [(url, kind, label)], the (url, subfolder) to keep."""
    by_kind = {k: [d for d in docs if d[1] == k] for k in SUBFOLDER}
    keep = [(url, "") for url, _, _ in by_kind["presentation"]]
    if not keep:
        keep += [(url, "") for url, _, _ in by_kind["release"]]
    elif "release" in documents:
        keep += [(url, "releases") for url, _, _ in by_kind["release"]]
    if "transcript" in documents:
        keep += [(url, "transcripts") for url, _, _ in by_kind["transcript"]]
    return keep


def _is_pdf(doc: dict) -> bool:
    url = (doc.get("DocumentPath") or "").lower().split("?")[0]
    return (doc.get("DocumentFileType") or "").upper() == "PDF" or url.endswith(".pdf")


def from_q4(data: dict, start_year: int, documents: list = ()) -> list:
    """[(url, subfolder, period)] from a Q4 feed answer, quarter by quarter."""
    found = []
    for report in data.get("GetFinancialReportListResult") or []:
        kind_of_report = f"{report.get('ReportSubType') or ''} {report.get('ReportTitle') or ''}"
        if int(report.get("ReportYear") or 0) < start_year or re.search(r"annual|proxy", kind_of_report, re.I):
            continue
        docs = []
        for doc in report.get("Documents") or []:
            url = doc.get("DocumentPath") or ""
            if not url or not _is_pdf(doc):
                continue
            label = f"{doc.get('DocumentTitle') or ''} {url.rsplit('/', 1)[-1]}"
            kind = kind_of(label, doc.get("DocumentCategory") or "")
            if kind:
                docs.append((url, kind, label))
        period = report.get("ReportTitle") or str(report.get("ReportYear"))
        found += [(url, sub, period) for url, sub in choose(docs, documents)]
    return found


class _Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self._href, self._text = [], None, []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self._href, self._text = dict(attrs).get("href"), []

    def handle_data(self, data):
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self._href:
            self.links.append((self._href, " ".join(" ".join(self._text).split())))
            self._href = None


def from_page(html: str, base_url: str, match: Optional[str] = None, documents: list = (), period: str = "") -> list:
    """[(url, subfolder, period)] of documents linked from a page, taken as one group.

    With `match`, a PDF link is a presentation only if its address matches the pattern."""
    parser = _Links()
    parser.feed(html)
    pattern = re.compile(match, re.I) if match else None
    docs, seen = [], set()
    for href, text in parser.links:
        url = urljoin(base_url, href)
        path = unquote(urlparse(url).path)
        if not path.lower().endswith(".pdf") or url in seen:
            continue
        seen.add(url)
        label = f"{text} {path.rsplit('/', 1)[-1]}"
        kind = kind_of(label)
        if pattern and kind == "presentation" and not pattern.search(url):
            kind = None
        if pattern and kind is None and pattern.search(url):
            kind = "presentation"
        if kind:
            docs.append((url, kind, label))
    return [(url, sub, period) for url, sub in choose(docs, documents)]


def quarters(start_year: int, today: Optional[date] = None) -> list:
    """(year, quarter) from start_year up to the current quarter, newest first."""
    today = today or date.today()
    current = (today.year, (today.month - 1) // 3 + 1)
    out = [(y, q) for y in range(start_year, today.year + 1) for q in range(1, 5) if (y, q) <= current]
    return out[::-1]


def template_urls(template: str, start_year: int, today: Optional[date] = None) -> list:
    """[(url, period)] for each quarter; {year}, {yy}, {quarter}. For fiscal-year templates
    (Microsoft's), the next calendar year is included, as its fiscal year starts in July."""
    today = today or date.today()
    out = []
    for year in range(today.year + 1, start_year - 1, -1):
        for quarter in range(4, 0, -1):
            url = template.format(year=year, yy=f"{year % 100:02d}", quarter=quarter)
            out.append((url, f"{year} Q{quarter}"))
    return out


def find(company: dict, http: requests.Session, start_year: int, ticker: str = "", root: Path = DECKS_DIR) -> tuple:
    """([(url, subfolder, period)], how they were found, whether a missing file is expected)."""
    documents = company.get("documents") or []
    if company.get("sec"):
        from app import sec_decks
        by_period = {}
        for url, kind, period in sec_decks.find(ticker, http, start_year, root / ticker):
            by_period.setdefault(period, []).append((url, kind, url.rsplit("/", 1)[-1]))
        found = [(url, sub, period) for period, docs in by_period.items() for url, sub in choose(docs, documents)]
        return found, "SEC 8-K exhibits", False
    if company.get("files"):
        found = [(url, "", period) for template in company["files"] for url, period in template_urls(template, start_year)]
        return found, "addresses by quarter", True
    if company.get("page_template"):
        found, statuses = [], []
        for year, quarter in quarters(start_year):
            page = company["page_template"].format(year=year, quarter=quarter)
            try:
                response = http.get(page, timeout=TIMEOUT_SECONDS)
            except requests.RequestException as exc:
                statuses.append(type(exc).__name__)
                continue
            statuses.append(str(response.status_code))
            if response.ok:
                links = from_page(response.text, page, company.get("match"), documents, f"{year} Q{quarter}")
                if not links:
                    statuses[-1] += " no links"
                found += links
        if not found and statuses:
            raise RuntimeError(f"no documents on the quarterly pages (answers: {', '.join(sorted(set(statuses)))})")
        return found, "results page per quarter", False
    ir = company["ir"].rstrip("/")
    if not company.get("pages"):
        try:
            response = http.get(f"{ir}/feed/FinancialReport.svc/GetFinancialReportList",
                                params={"LanguageId": 1, "pageSize": 200, "pageNumber": 0, "year": -1},
                                timeout=TIMEOUT_SECONDS)
            if response.ok and response.headers.get("content-type", "").startswith(("application/json", "text/plain")):
                return from_q4(response.json(), start_year, documents), "Q4 feed", False
        except (requests.RequestException, ValueError):
            pass
    found = []
    for page in company.get("pages") or [company["ir"]]:
        response = http.get(page, timeout=TIMEOUT_SECONDS)
        response.raise_for_status()
        found += from_page(response.text, page, company.get("match"), documents)
    return found, "listing page", False


# --- Saving -------------------------------------------------------------------------------

def file_name(url: str) -> str:
    """The file's own name from its address, made safe: "AMD+Q2+2026+Slides.pdf" -> "AMD Q2 2026 Slides.pdf"."""
    name = unquote(urlparse(url).path.rsplit("/", 1)[-1]).replace("+", " ")
    name = re.sub(r"[^\w .'()&-]", "_", name).strip() or "presentation.pdf"
    return name if name.lower().endswith((".pdf", ".pptx")) else f"{name}.pdf"


def read_manifest(folder: Path) -> dict:
    try:
        return json.loads((folder / MANIFEST).read_text())
    except (OSError, ValueError):
        return {}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def hashes(folder: Path) -> set:
    """Content hashes of the files already kept for a company, so one saved under another name is not kept twice."""
    if not folder.exists():
        return set()
    return {sha256(p.read_bytes()) for p in folder.rglob("*") if p.suffix.lower() in (".pdf", ".pptx")}


class NotAFile(Exception):
    """The address answered with a web page, not a document (often: not published yet)."""


def viewer_source(url: str) -> Optional[str]:
    """The document behind an Office online viewer address (where Microsoft's aka.ms links lead)."""
    parsed = urlparse(url)
    if parsed.netloc.endswith("officeapps.live.com"):
        return (parse_qs(parsed.query).get("src") or [None])[0]
    return None


def is_pptx(data: bytes) -> bool:
    if not data.startswith(b"PK"):
        return False
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            return any(n.startswith("ppt/") for n in z.namelist())
    except zipfile.BadZipFile:
        return False


def fetch(url: str, http: requests.Session) -> tuple:
    """(bytes, the address they finally came from)."""
    with http.get(url, timeout=TIMEOUT_SECONDS, stream=True) as response:
        response.raise_for_status()
        final = getattr(response, "url", None) or url
        data = b""
        for chunk in response.iter_content(1 << 16):
            data += chunk
            if len(data) > MAX_BYTES:
                raise RuntimeError("larger than the size limit")
    source = viewer_source(final)
    if source:
        return fetch(source, http)
    if data.startswith(b"%PDF"):
        return data, final
    if is_pptx(data):  # Microsoft's older slide addresses carry no .pptx extension
        return data, final
    raise NotAFile("not a PDF")


def save(data: bytes, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".part")
    tmp.write_bytes(data)
    tmp.rename(path)


def collect(ticker: str, company: dict, http: requests.Session, start_year: int, root: Path, dry_run: bool) -> dict:
    folder = root / ticker
    manifest = read_manifest(folder)
    known_urls = {entry["url"] for entry in manifest.values()}
    found, how, missing_ok = find(company, http, start_year, ticker, root)
    result = {"found": len(found), "how": how, "downloaded": [], "failed": []}
    have, changed = None, False
    for url, sub, period in found:
        target = folder / sub if sub else folder
        name = file_name(url)
        if how == "SEC 8-K exhibits":  # exhibit names repeat across filings ("ex99-1.htm"): date them
            name = f"{period.rsplit(' ', 1)[-1]}_{name}"
        if url in known_urls or (not missing_ok and (target / name).exists()):
            continue
        if dry_run:
            result["downloaded"].append(f"{sub}/{name}" if sub else name)
            continue
        try:
            data, final = fetch(url, http)
        except NotAFile as exc:
            if not missing_ok:
                result["failed"].append(f"{name}: {exc}")
            continue
        except Exception as exc:  # noqa: BLE001 - one bad file must not stop the rest
            if not (missing_ok and isinstance(exc, requests.HTTPError)):
                result["failed"].append(f"{name}: {exc}")
            continue
        time.sleep(PAUSE_SECONDS)
        name = file_name(final) if missing_ok else name
        if is_pptx(data) and not name.lower().endswith(".pptx"):
            name = re.sub(r"\.pdf$", "", name) + ".pptx"
        have = hashes(folder) if have is None else have
        digest = sha256(data)
        entry = {"url": url, "period": period, "downloaded": date.today().isoformat(), "bytes": len(data), "sha256": digest}
        if final != url:
            entry["file_url"] = final
        key = f"{sub}/{name}" if sub else name
        if digest in have or (target / name).exists():  # already here, perhaps under another name
            manifest[f"(already saved) {key}"] = entry
            changed = True
            continue
        save(data, target / name)
        have.add(digest)
        manifest[key] = entry
        result["downloaded"].append(key)
        changed = True
    if changed and not dry_run:
        folder.mkdir(parents=True, exist_ok=True)
        (folder / MANIFEST).write_text(json.dumps(manifest, indent=1, sort_keys=True))
    return result


def main(argv: Optional[list] = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--ticker", help="one company")
    parser.add_argument("--dry-run", action="store_true", help="list what would be downloaded; save nothing")
    parser.add_argument("--root", type=Path, default=DECKS_DIR)
    parser.add_argument("--no-auto", action="store_true", help="only the hand-set companies in deck_sources.yaml")
    args = parser.parse_args(argv)

    sources = load_sources()
    start_year = int(sources.get("start_year", 2023))
    companies = dict(sources["companies"])
    if AUTO_PATH.exists() and not args.no_auto:
        for t, c in (load_sources(AUTO_PATH).get("companies") or {}).items():
            companies.setdefault(t, {**c, "sec": True, "start_year": AUTO_START_YEAR})
    http = session()
    failures, total, skipped = [], 0, []
    from app.sec_decks import NotAnSecFiler
    for ticker, company in companies.items():
        if (args.ticker and ticker != args.ticker) or company.get("enabled") is False:
            continue
        try:
            result = collect(ticker, company, http, int(company.get("start_year", start_year)), args.root, args.dry_run)
        except NotAnSecFiler as exc:
            skipped.append(ticker)
            continue
        except Exception as exc:  # noqa: BLE001 - a blocked site must not stop the rest
            failures.append(f"{ticker}: {type(exc).__name__} {str(exc)[:160]}")
            print(f"{ticker}: could not read the site ({exc})")
            continue
        total += len(result["downloaded"])
        verb = "would download" if args.dry_run else "downloaded"
        print(f"{ticker}: {result['found']} documents found ({result['how']}), {len(result['downloaded'])} {verb}")
        for name in result["downloaded"]:
            print(f"  + {name}")
        for failure in result["failed"]:
            print(f"  ! {failure}")
            failures.append(f"{ticker}: {failure}")
    print(f"Done: {total} new documents{' (dry run)' if args.dry_run else ''}."
          + (f" Not SEC 8-K filers, skipped: {', '.join(skipped)}." if skipped else ""))
    if failures:
        print("Problems:\n  " + "\n  ".join(failures), file=sys.stderr)


if __name__ == "__main__":
    main()
