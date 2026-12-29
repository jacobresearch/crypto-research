"""Private SEC review snapshots. Never write to the live financial tables."""
import hashlib
import json
import time
from pathlib import Path

import requests

from app.ingestion.sec_common import COMPANYFACTS_URL, SEC_USER_AGENT

ROOT = Path(__file__).resolve().parents[2] / 'data' / 'disclosures'
DIRECTORY = 'https://www.sec.gov/files/company_tickers_exchange.json'
SUBMISSIONS = 'https://data.sec.gov/submissions/CIK{cik}.json'
# Explicit association by permanent ID, independent of registry order.
TICKERS = json.loads(Path(__file__).with_name('launch_tickers.json').read_text())


def snapshot(url):
    ROOT.mkdir(parents=True, exist_ok=True)
    time.sleep(0.35)
    for attempt in range(3):
        response = requests.get(url, headers={'User-Agent': SEC_USER_AGENT}, timeout=45)
        if response.status_code not in (429, 502, 503, 504):
            break
        time.sleep(max(5 * (attempt + 1), int(response.headers.get('Retry-After', '0'))))
    response.raise_for_status()
    data = response.json()
    digest = hashlib.sha256(response.content).hexdigest()
    path = ROOT / (digest + '.json')
    if not path.exists():
        tmp = path.with_suffix('.tmp')
        tmp.write_bytes(response.content)
        tmp.replace(path)
    return data, digest


def collect():
    index, digest = snapshot(DIRECTORY)
    by_symbol = {r[2]: r for r in index['data']}
    manifest = {}
    for company, symbol in TICKERS.items():
        row = manifest[company] = dict(symbol=symbol, directory=digest)
        if symbol not in by_symbol:
            row['issue'] = 'IR or regulatory source required'
            continue
        number, name, _, exchange = by_symbol[symbol]
        cik = str(number).zfill(10)
        row.update(cik=cik, issuer=name, exchange=exchange)
        try:
            for key, template in [('submissions', SUBMISSIONS), ('facts', COMPANYFACTS_URL)]:
                data, sha = snapshot(template.format(cik=cik))
                if int(data['cik']) != number:
                    raise ValueError('CIK mismatch')
                row[key] = sha
        except (requests.RequestException, ValueError, KeyError) as exc:
            row['issue'] = str(exc)
            if isinstance(exc, requests.HTTPError) and exc.response.status_code in (403, 429):
                raise
        print(company, row.get('issue', 'cached'), flush=True)
    save_manifest(manifest)


def save_manifest(manifest):
    tmp = ROOT / 'manifest.tmp'
    tmp.write_text(json.dumps(manifest, indent=2))
    tmp.replace(ROOT / 'manifest.json')


def archives():
    from app.ingestion.investor_decks import SUBMISSIONS_PAGE_URL
    manifest = json.loads((ROOT / 'manifest.json').read_text())
    for row in manifest.values():
        if not row.get('submissions'):
            continue
        files = read_snapshot(row['submissions'])['filings']['files']
        pages = row.setdefault('pages', {})
        for page in files:
            if page['filingTo'] >= '2023-01-01' and page['name'] not in pages:
                _, pages[page['name']] = snapshot(SUBMISSIONS_PAGE_URL.format(name=page['name']))
    save_manifest(manifest)


def history(row):
    recent = read_snapshot(row['submissions'])['filings']['recent']
    for sha in row.get('pages', {}).values():
        page = read_snapshot(sha)
        for key in ('accessionNumber','filingDate','form','reportDate','items'):
            recent[key].extend(page[key])
    return recent


def read_snapshot(sha):
    raw = (ROOT / (sha + '.json')).read_bytes()
    if hashlib.sha256(raw).hexdigest() != sha:
        raise ValueError('Snapshot checksum mismatch')
    return json.loads(raw)


def releases(row):
    recent = history(row)
    for i, form in enumerate(recent['form']):
        day = recent['filingDate'][i]
        if form == '8-K' and day >= '2023-01-01' and '2.02' in recent['items'][i]:
            yield day, recent['accessionNumber'][i]


def backfill_exhibits():
    from app.ingestion.investor_decks import find_deck_exhibits, sec_get
    manifest = json.loads((ROOT / 'manifest.json').read_text())
    for company in ['intuitive-surgical', 'paypal', 'amazon', 'robinhood', 'alphabet', 'meta']:
        row = manifest[company]
        folder = ROOT.parent / 'investor_decks' / row['symbol']
        folder.mkdir(exist_ok=True, parents=True)
        for day, accession in releases(row):
            if next(folder.glob(day + '_*.htm'), None):
                continue
            try:
                for exhibit in find_deck_exhibits(str(int(row['cik'])), accession):
                    url = exhibit['url']
                    if not url.startswith('https://www.sec.gov/Archives/') or not url.endswith('.htm'):
                        continue
                    raw = sec_get(url).content
                    if b'EX-99.1' in raw[:2000].upper():
                        (folder / (day + '_' + url.split('/')[-1])).write_bytes(raw)
                        print(company, day, flush=True)
            except requests.HTTPError as exc:
                print(exc, flush=True)
                if exc.response.status_code in (403, 429):
                    raise


if __name__ == '__main__':
    collect()
    archives()
    backfill_exhibits()
