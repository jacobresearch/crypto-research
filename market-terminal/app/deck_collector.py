"""The deck collector: downloads companies' quarterly investor presentations.

    python -m app.run app.deck_collector            # every company in deck_sources.yaml
    python -m app.deck_collector --ticker COIN      # one company
    python -m app.deck_collector --dry-run          # list what would be downloaded

For each company in app/config/deck_sources.yaml it finds the presentation PDFs
published since `start_year` and saves new ones to
market-terminal/data/investor_pdfs/<TICKER>/, where the deck agent (app.decks)
reads them. Two ways to find them:

1. The Q4 platform feed most US investor relations sites run on
   (<ir>/feed/FinancialReport.svc/GetFinancialReportList): each quarter's
   documents, of which it takes the PDFs filed as a presentation or titled
   presentation, slides or deck.
2. Otherwise the listing pages in the config (or the ir page): PDF links whose
   address or text says presentation, slides or deck, or match the company's
   own pattern.

Transcripts, filings, annual reports and proxy statements are skipped. A file is
downloaded once: a manifest in each folder (.sources.json) records where every
file came from, and a file already in the folder (saved by hand, say) is never
replaced. Only PDFs are kept.
"""
import argparse
import hashlib
import json
import re
import sys
import time
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Optional
from urllib.parse import unquote, urljoin, urlparse

import requests

ROOT = Path(__file__).resolve().parents[1]
DECKS_DIR = ROOT / "data" / "investor_pdfs"
SOURCES_PATH = ROOT / "app" / "config" / "deck_sources.yaml"
MANIFEST = ".sources.json"
USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
TIMEOUT_SECONDS = 60
MAX_BYTES = 80 * 1024 * 1024
PAUSE_SECONDS = 1.0

WANTED = re.compile(r"presentation|slides|deck", re.I)
UNWANTED = re.compile(r"transcript|proxy|annual[ _-]?report|10-?[kq]\b|form 10|prepared[ _-]?remarks|fact[ _-]?sheet|esg|sustainab", re.I)


def load_sources(path: Path = SOURCES_PATH) -> dict:
    import yaml
    return yaml.safe_load(path.read_text())


def session() -> requests.Session:
    s = requests.Session()
    s.headers.update({"User-Agent": USER_AGENT, "Accept": "*/*"})
    return s


# --- Finding presentations --------------------------------------------------------------

def from_q4(data: dict, start_year: int) -> list:
    """[(url, title, year)] of presentation PDFs in a Q4 feed answer."""
    found = []
    for report in data.get("GetFinancialReportListResult") or []:
        year = int(report.get("ReportYear") or 0)
        if year < start_year:
            continue
        for doc in report.get("Documents") or []:
            url = doc.get("DocumentPath") or ""
            title = doc.get("DocumentTitle") or ""
            is_pdf = (doc.get("DocumentFileType") or "").upper() == "PDF" or url.lower().split("?")[0].endswith(".pdf")
            category = (doc.get("DocumentCategory") or "").lower()
            label = f"{category} {title} {url.rsplit('/', 1)[-1]}"
            if is_pdf and (category == "presentation" or WANTED.search(label)) and not UNWANTED.search(label):
                found.append((url, title, year))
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


def from_page(html: str, base_url: str, match: Optional[str] = None) -> list:
    """[(url, link text)] of presentation PDFs linked from a page."""
    parser = _Links()
    parser.feed(html)
    pattern = re.compile(match, re.I) if match else None
    found, seen = [], set()
    for href, text in parser.links:
        url = urljoin(base_url, href)
        path = unquote(urlparse(url).path)
        if not path.lower().endswith(".pdf") or url in seen:
            continue
        label = f"{text} {path}"
        wanted = pattern.search(url) if pattern else WANTED.search(label)
        if wanted and not UNWANTED.search(label):
            seen.add(url)
            found.append((url, text))
    return found


def find(company: dict, http: requests.Session, start_year: int) -> tuple:
    """([(url, label)], how they were found)."""
    ir = company["ir"].rstrip("/")
    if not company.get("pages"):
        try:
            response = http.get(f"{ir}/feed/FinancialReport.svc/GetFinancialReportList",
                                params={"LanguageId": 1, "pageSize": 200, "pageNumber": 0, "year": -1},
                                timeout=TIMEOUT_SECONDS)
            if response.ok and response.headers.get("content-type", "").startswith(("application/json", "text/plain")):
                return [(u, t) for u, t, _ in from_q4(response.json(), start_year)], "Q4 feed"
        except (requests.RequestException, ValueError):
            pass
    found = []
    for page in company.get("pages") or [company["ir"]]:
        response = http.get(page, timeout=TIMEOUT_SECONDS)
        response.raise_for_status()
        found += from_page(response.text, page, company.get("match"))
    return found, "listing page"


# --- Saving ---------------------------------------------------------------------------

def file_name(url: str) -> str:
    """The file's own name from its address, made safe: "AMD+Q2+2026+Slides.pdf" -> "AMD Q2 2026 Slides.pdf"."""
    name = unquote(urlparse(url).path.rsplit("/", 1)[-1]).replace("+", " ")
    name = re.sub(r"[^\w .'()&-]", "_", name).strip() or "presentation.pdf"
    return name if name.lower().endswith(".pdf") else f"{name}.pdf"


def read_manifest(folder: Path) -> dict:
    try:
        return json.loads((folder / MANIFEST).read_text())
    except (OSError, ValueError):
        return {}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def hashes(folder: Path) -> set:
    """Content hashes of the PDFs already in a folder, so a deck saved under another name is not kept twice."""
    return {sha256(p.read_bytes()) for p in folder.glob("*.pdf")} if folder.exists() else set()


def fetch(url: str, http: requests.Session) -> bytes:
    with http.get(url, timeout=TIMEOUT_SECONDS, stream=True) as response:
        response.raise_for_status()
        data = b""
        for chunk in response.iter_content(1 << 16):
            data += chunk
            if len(data) > MAX_BYTES:
                raise RuntimeError("larger than the size limit")
    if not data.startswith(b"%PDF"):
        raise RuntimeError("not a PDF")
    return data


def save(data: bytes, path: Path) -> None:
    tmp = path.with_suffix(".part")
    tmp.write_bytes(data)
    tmp.rename(path)


def collect(ticker: str, company: dict, http: requests.Session, start_year: int, root: Path, dry_run: bool) -> dict:
    folder = root / ticker
    manifest = read_manifest(folder)
    known_urls = {entry["url"] for entry in manifest.values()}
    found, how = find(company, http, start_year)
    result = {"found": len(found), "how": how, "downloaded": [], "failed": []}
    have, changed = None, False
    for url, _label in found:
        name = file_name(url)
        if url in known_urls or (folder / name).exists():
            continue
        if dry_run:
            result["downloaded"].append(name)
            continue
        folder.mkdir(parents=True, exist_ok=True)
        try:
            data = fetch(url, http)
        except Exception as exc:  # noqa: BLE001 - one bad file must not stop the rest
            result["failed"].append(f"{name}: {exc}")
            continue
        time.sleep(PAUSE_SECONDS)
        have = hashes(folder) if have is None else have
        digest = sha256(data)
        entry = {"url": url, "downloaded": date.today().isoformat(), "bytes": len(data), "sha256": digest}
        if digest in have:  # already here under another name: remember the address, keep no copy
            manifest[f"(same as a file already saved) {name}"] = entry
            changed = True
            continue
        save(data, folder / name)
        have.add(digest)
        manifest[name] = entry
        result["downloaded"].append(name)
        changed = True
    if changed and not dry_run:
        (folder / MANIFEST).write_text(json.dumps(manifest, indent=1, sort_keys=True))
    return result


def main(argv: Optional[list] = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--ticker", help="one company")
    parser.add_argument("--dry-run", action="store_true", help="list what would be downloaded; save nothing")
    parser.add_argument("--root", type=Path, default=DECKS_DIR)
    args = parser.parse_args(argv)

    sources = load_sources()
    start_year = int(sources.get("start_year", 2023))
    http = session()
    failures, total = [], 0
    for ticker, company in sources["companies"].items():
        if (args.ticker and ticker != args.ticker) or company.get("enabled") is False:
            continue
        try:
            result = collect(ticker, company, http, start_year, args.root, args.dry_run)
        except Exception as exc:  # noqa: BLE001 - a blocked site must not stop the rest
            failures.append(f"{ticker}: {type(exc).__name__} {str(exc)[:160]}")
            print(f"{ticker}: could not read the site ({exc})")
            continue
        total += len(result["downloaded"])
        verb = "would download" if args.dry_run else "downloaded"
        print(f"{ticker}: {result['found']} presentations found ({result['how']}), {len(result['downloaded'])} {verb}")
        for name in result["downloaded"]:
            print(f"  + {name}")
        for failure in result["failed"]:
            print(f"  ! {failure}")
            failures.append(f"{ticker}: {failure}")
    print(f"Done: {total} new presentations{' (dry run)' if args.dry_run else ''}.")
    if failures:
        print("Problems:\n  " + "\n  ".join(failures), file=sys.stderr)


if __name__ == "__main__":
    main()
