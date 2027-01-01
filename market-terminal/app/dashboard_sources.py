"""Quarterly operating disclosures, using the deck collector and SEC archive.
Only check for periods missing from the reviewed dashboard snapshots.
"""
import json
import re
import time
from calendar import monthrange
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlparse

from bs4 import BeautifulSoup

from app import deck_collector as dc, filings, space_decks

CIK = dict(space_decks.CIK, TSLA=1318605, CEG=1868275)
GEV_PAGE = "https://www.gevernova.com/investors/reports-filings"
CCJ_PAGE = "https://www.cameco.com/invest/financial-information/quarterly-reports/{}/q{}"
GEV_NAME = r"gev_webcast_presentation_(\d{8})\.pdf$"


def shift(q, n=1):
    y, i = divmod(int(q[:4])*4 + int(q[-1])-1+n, 4)
    return f"{y}-Q{i+1}"


def close(q, ticker):
    year, month = int(q[:4]), int(q[-1])*3
    if ticker == "PL":
        month = month % 12 + 1
        year += int(month == 1)
    return date(year, month, monthrange(year, month)[1])


def quarter_for_end(end):
    return filings.quarter_of(date.fromisoformat(end).replace(day=1) - timedelta(days=1))


def gev_links(html):
    links = {}
    for a in BeautifulSoup(html, "html.parser").select("a[href]"):
        href = a["href"]
        if not re.search(GEV_NAME, href, re.I):
            continue
        for parent in a.parents:
            prefix = parent.get_text(" ", strip=True)[:60]
            label = re.match(r"([1-4])Q\s+(20\d\d)\b", prefix)
            if label:
                links[href.rsplit("/", 1)[-1]] = f"{label[2]}-Q{label[1]}"
                break
            if "Investor Update" in prefix:
                break
    result = {}
    for url, _, _ in dc.from_page(html, GEV_PAGE, GEV_NAME):
        q = links.get(dc.file_name(url))
        if q:
            result.setdefault(q, set()).add(url)
    if not result:
        raise ValueError("No quarterly presentations on the GE Vernova listing")
    return result


def ccj_links(html, q):
    page = CCJ_PAGE.format(q[:4], q[-1])
    pattern = rf"/sites/default/files/.*{q[:4]}.*Q{q[-1]}.*MD.*\.pdf$"
    return {url for url, _, _ in dc.from_page(html, page, pattern) if re.search(pattern, url, re.I)}


class Archive:
    def __init__(self, root, online):
        self.root = Path(root)
        self.online = online
        self.http = dc.session()
        self.listings = {}

    def pdfs(self, ticker, q):
        folder = self.root / "investor_pdfs" / ticker
        manifest = dc.read_manifest(folder)
        if ticker == "GEV":
            host = "www.gevernova.com"
            if self.online and ticker not in self.listings:
                response = self.http.get(GEV_PAGE, timeout=dc.TIMEOUT_SECONDS)
                response.raise_for_status()
                self.listings[ticker] = gev_links(response.text)
            urls = self.listings.get(ticker, {}).get(q, set())
        else:
            host = "www.cameco.com"
            urls = set()
            if self.online:
                page = CCJ_PAGE.format(q[:4], q[-1])
                response = self.http.get(page, timeout=dc.TIMEOUT_SECONDS)
                if response.status_code != 404:
                    response.raise_for_status()
                    urls = ccj_links(response.text, q)
                    if not urls:
                        raise ValueError(f"Check the management discussion link at {page}")
        urls = urls | {m["url"] for m in manifest.values() if m.get("period") == q}
        if len(urls) > 1:
            raise ValueError("Conflicting quarterly PDF links")
        for url in urls:
            parsed = urlparse(url)
            if parsed.scheme != "https" or parsed.netloc != host:
                raise ValueError("Check issuer PDF host")
            name = dc.file_name(url)
            path = folder / name
            if not path.exists():
                if not self.online:
                    raise ValueError("Missing archived PDF")
                content, final = dc.fetch(url, self.http)
                if not content.startswith(b"%PDF") or urlparse(final).hostname != host:
                    raise ValueError("Unexpected PDF type or redirect")
                dc.save(content, path)
                time.sleep(dc.PAUSE_SECONDS)
            digest = dc.sha256(path.read_bytes())
            if name in manifest:
                if manifest[name]["sha256"] != digest or manifest[name]["url"] != url:
                    raise ValueError(f"Check changed file {name}")
            else:
                manifest[name] = dict(url=url, period=q, sha256=digest, bytes=path.stat().st_size,
                                      downloaded=date.today().isoformat())
                dc.save(json.dumps(manifest, indent=2).encode(), folder / dc.MANIFEST)
            yield path, url

    def filings(self, ticker, q):
        folder = self.root / "filings" / ticker / q
        cik = str(CIK[ticker]).zfill(10)
        base = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/"
        forms = ("10-Q", "10-K") if ticker == "RKLB" else ("8-K",)
        if self.online:
            if ticker not in self.listings:
                cutoff = close(q, ticker)
                recent = filings.fetch_recent_filings(cik, cutoff)
                self.listings[ticker] = filings.wanted(recent, cutoff)
            for filing in self.listings[ticker]:
                if filing["period"] != q or filing["form"].split("/")[0] not in forms:
                    continue
                if filing["form"] not in forms:
                    raise ValueError("Amended report needs review")
                accession = filing["accession"]
                prefix = filing["form"] + "_" + accession
                directory = base + accession.replace("-", "") + "/"
                if filing["primary"]:
                    urls = [directory + filing["primary"]]
                else:
                    urls = [url for kind, _, url in filings.exhibits(cik, accession)
                            if url.endswith((".htm", ".html")) and kind in ("EX-99.1", "EX-99", "EX-99.01")]
                if not urls:
                    raise ValueError(f"No supported earnings exhibit in {accession}")
                for url in urls:
                    # Joint filing with Constellation Energy Generation LLC. Require the same accession.
                    if ticker == "CEG" and url.startswith(directory.replace("/1868275/", "/1168165/")):
                        url = directory + url.rsplit("/", 1)[1]
                    if not url.startswith(directory):
                        raise ValueError("Unexpected filing location")
                    path = folder / (prefix + "_" + filings.safe_name(url.rsplit("/", 1)[1]))
                    if not path.exists():
                        filings.save(url, folder, prefix)
        for form in forms:
            for path in sorted(folder.glob(form + "_*.htm*")):
                if path.suffix.lower() not in (".html", ".htm"):
                    continue
                _, accession, name = path.name.split("_", 2)
                if not re.fullmatch(r"\d{10}-\d\d-\d{6}", accession):
                    raise ValueError(f"Check accession in {path.name}")
                yield path, base + accession.replace("-", "") + "/" + name

    def documents(self, ticker, q):
        if ticker in ("GEV", "CCJ"):
            return list(self.pdfs(ticker, q))
        return list(self.filings(ticker, q))
