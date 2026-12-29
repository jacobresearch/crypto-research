"""Extract only layouts with identifiable period headers, units and scope."""
import calendar
import hashlib
import re
from datetime import date, datetime
from decimal import Decimal

from bs4 import BeautifulSoup

from app.ingestion.launch_facts import filing
from app.ingestion.launch_sources import ROOT, releases

Q = ('first','second','third','fourth')
END = r'(?:March 31|June 30|September 30|December 31)'
MILLION = 10**6


def quarter(y, q):
    return date(int(y), 3*int(q), calendar.monthrange(int(y), 3*int(q))[1])


def point(end, metric, scope, raw, scale, money=False, stock=False):
    start = end if stock else end.replace(month=end.month-2, day=1)
    return dict(metric=metric, scope=scope, start=str(start), end=str(end),
                frequency='instant' if stock else 'quarter', basis='operational',
                raw=raw, unit=('USD' if money else 'count') + ' x' + str(scale),
                currency='USD' if money else '', value=str(Decimal(raw.replace(',', '')) * scale))


def tables(ticker, soup):
    for n, table in enumerate(soup.select('table'), 1):
        rows = [' '.join(tr.get_text(' ', strip=True).split()) for tr in table.select('tr')]
        header = ' '.join(rows[:4])
        if ticker == 'PYPL' and 'Presented in millions' in header and 'GAAP' in rows:
            periods = [quarter('20'+y, q) for q,y in re.findall(r"([1-4])Q'(\d\d)", header)]
            if not periods:
                periods = [quarter(y,q) for q,y in re.findall(r'Q([1-4]) (20\d\d)', header)]
            for row in rows[rows.index('GAAP')+1:]:
                match = re.match(r'Net revenues \$([\d,]+) \$([\d,]+) ', row)
                if match and len(periods) == 2:
                    for end, raw in zip(periods, match.groups()):
                        obs = point(end, 'revenue', 'consolidated', raw, MILLION, True)
                        obs.update(basis='GAAP', filing_fy=end.year, filing_fp=f'Q{end.month//3}')
                        yield f'table {n}: GAAP net revenues', obs
                    break
        if ticker == 'PYPL' and 'Three Months Ended' in header and 'in millions' in header.lower():
            periods = [datetime.strptime(d, '%B %d, %Y').date()
                       for d in re.findall(END + r', 20\d\d', header)]
            if len(periods) != 5 or periods != sorted(set(periods), reverse=True):
                continue
            for label, metric in [('TPV','tpv'), ('Active accounts','active_accounts'),
                                  ('Number of payment transactions','processed_transactions')]:
                for row in rows:
                    match = re.fullmatch(label + r' \(\d+\) ([\d$, ]+)', row, re.I)
                    if not match:
                        continue
                    cells = match[1].replace('$','').split()
                    if len(cells) == len(periods):
                        for end, raw in zip(periods, cells):
                            yield f'table {n}: {label}', point(end, metric, label, raw,
                                  MILLION, label == 'TPV', label == 'Active accounts')
        if ticker == 'AMZN' and 'Net Sales' in header:
            periods = [quarter(y,q) for q,y in re.findall(r'Q([1-4]) (20\d\d)', header)]
            for row in rows:
                if row.startswith('AWS $') and len(periods) == 6 and row.count('$') == 6:
                    cells = re.findall(r'\$ ([\d,]+)', row)
                    if len(cells) == 6 and periods == sorted(set(periods)):
                        for end, raw in zip(periods, cells):
                            yield f'table {n}: Net Sales / AWS', point(
                                end, 'cloud_revenue', 'AWS', raw, MILLION, True)
        if ticker == 'GOOGL' and 'Google Search' in header:
            match = re.search(r'Quarter Ended (' + END + r'), (20\d\d) (20\d\d)', header)
            if match:
                for row in rows:
                    values = re.fullmatch(r'Google Cloud ([\d,]+) ([\d,]+)', row)
                    if values:
                        for year, raw in zip(match.groups()[1:], values.groups()):
                            end = datetime.strptime(match[1] + ' ' + year, '%B %d %Y').date()
                            yield f'table {n}: Google Cloud revenue', point(
                                end, 'cloud_revenue', 'Google Cloud', raw, MILLION, True)


def narrative(ticker, text):
    if ticker == 'ISRG' and 'preliminary' not in text[:400].lower():
        m = re.search(r'quarter ended (' + END + r', 20\d\d)', text[:700], re.I)
        if not m:
            return
        end = datetime.strptime(m[1], '%B %d, %Y').date()
        for label, pattern, metric, stock in [
            ('placements', r'placed ([\d,]+) da Vinci surgical systems', 'robot_placements', False),
            ('installed base', r'da Vinci surgical system installed base to ([\d,]+) systems',
             'installed_robots', True)]:
            hit = re.search(pattern, text[:2500], re.I)
            if hit:
                yield 'Highlights / ' + label, point(end, metric, 'da Vinci ' + label, hit[1], 1, stock=stock)
    if ticker == 'HOOD':
        m = re.search(r'Robinhood Reports (First|Second|Third|Fourth) Quarter (?:and Full Year )?(20\d\d)', text[:300])
        if m:
            end = quarter(m[2], Q.index(m[1].lower())+1)
            for label, metric in [('Funded Customers','customers'),
                                  ('Net Cumulative Funded Accounts','funded_accounts')]:
                hit = re.search(label + r'(?: \(previously Net Cumulative Funded Accounts,[^)]*\))? (?:increased|decreased)[^•]{0,80}? to ([\d.]+) million', text[:6000])
                if hit:
                    yield 'Highlights / ' + label, point(end, metric, label, hit[1], MILLION, stock=True)
    if ticker == 'META':
        hit = re.search(r'DAP was ([\d.]+) billion on average for (March|June|September|December) (20\d\d)', text)
        if hit:
            end = quarter(hit[3], datetime.strptime(hit[2], '%B').month // 3)
            data = point(end, 'daily_active_people', 'Family daily active people (monthly average)', hit[1], 10**9)
            data.update(frequency='monthly_average', start=str(end.replace(day=1)))
            yield 'Family daily active people', data


def operating(company, row):
    ticker = row['symbol']
    if ticker not in ('ISRG','AMZN','PYPL','GOOGL','META','HOOD'):
        return
    folder = ROOT.parent / 'investor_decks' / ticker
    for day, accession in releases(row):
        for path in sorted(folder.glob(day + '_*.htm')):
            raw = path.read_bytes()
            soup = BeautifulSoup(raw, 'html.parser')
            text = ' '.join(soup.get_text(' ', strip=True).split())
            if 'EX-99.1' not in text[:200] or path.name[11:] not in text[:200]:
                continue
            if ticker in ('AMZN', 'GOOGL') and 'in millions' not in text.lower():
                continue
            for label, obs in [*tables(ticker, soup), *narrative(ticker, text)]:
                if obs['end'] < '2023-01-01':
                    continue
                flags = [] if obs['end'] <= day and Decimal(obs['value']) >= 0 else ['range']
                yield dict(obs, company=company, publication=day, form='8-K', flags=flags,
                           source=filing(row['cik'], accession).rsplit('/',1)[0]+'/'+path.name[11:],
                           locator=label, method='HTML v1', sha256=hashlib.sha256(raw).hexdigest())


def coinbase_pdf():
    import pdfplumber
    path = ROOT.parent / 'investor_pdfs/COIN/Q2-26-Earnings-Deck.pdf'
    if not path.exists():
        return
    with pdfplumber.open(path) as pdf:
        text = pdf.pages[38].extract_text()
    if 'Select Operating Metrics' not in text or '($ in billions)' not in text:
        return
    periods = [quarter('20'+y,q) for q,y in re.findall(r"Q([1-4])[ʼ’'](\d\d)", text.splitlines()[2])]
    for label in ['Crypto Spot Trading Volume','Crypto Derivatives Trading Volume','Coinbase Total Trading Volume']:
        m = re.search('^'+label+r' ([\d., ]+)$', text, re.M)
        if m and len(periods) == len(m[1].split()) == 5:
            for end, raw in zip(periods, m[1].split()):
                yield dict(point(end, 'trading_volume', label, raw, 10**9, True),
                           company='coinbase', form='PDF', publication='', source='',
                           flags=['manual_source_and_date_required'], locator='p. 39 / '+label,
                           method='pdfplumber v1', sha256=hashlib.sha256(path.read_bytes()).hexdigest())
