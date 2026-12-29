"""Rebuild private evidence, unique candidate and exception reports offline."""
import csv
import json
from collections import defaultdict
from decimal import Decimal
from datetime import date

from app.config.registry import LAUNCH
from app.ingestion.launch_facts import financials
from app.ingestion.launch_operating import coinbase_pdf, operating
from app.ingestion.launch_sources import ROOT, TICKERS, read_snapshot


def reconcile(rows):
    groups = defaultdict(list)
    for r in rows:
        key = tuple(r[k] for k in ('company','metric','scope','basis','start','end','frequency','currency'))
        groups[key].append(r)
    for group in groups.values():
        if len({Decimal(r['value']) for r in group}) > 1:
            for r in group:
                r['flags'].append('conflicting_disclosures')
        clean = [r for r in group if not r['flags']]
        if clean:
            winner = min(clean, key=lambda r: (r['form']=='8-K',r['publication'],r['locator']))
            yield dict(winner, evidence_count=len({r['source'] for r in group}))


def write(name, rows):
    tmp = ROOT / (name+'.tmp')
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with tmp.open('w', newline='') as out:
        csvout = csv.DictWriter(out, fieldnames=keys)
        csvout.writeheader()
        for row in rows:
            csvout.writerow({k: '|'.join(v) if isinstance(v, list) else v for k,v in row.items()})
    tmp.replace(ROOT / (name+'.csv'))


def checks(rows, candidates):
    # One source per filing, not one vote per duplicated fact.
    clean = defaultdict(dict)
    for r in rows:
        if not r['flags'] and r['company'] == 'paypal' and r['metric'] == 'revenue':
            clean[r['end'],r['frequency']][r['form']] = Decimal(r['value'])
    for (end, freq), by_form in sorted(clean.items()):
        if '10-Q' in by_form and '8-K' in by_form:
            yield dict(check='PayPal 10-Q vs 8-K', end=end, difference=by_form['10-Q']-by_form['8-K'])
        if '10-K' in by_form:
            quarters = [v['8-K'] for (d,f),v in clean.items()
                        if f == 'quarter' and d[:4] == end[:4] and '8-K' in v]
            if len(quarters) == 4:
                yield dict(check='PayPal 10-K vs four 8-K quarters', end=end,
                           difference=by_form['10-K']-sum(quarters))
    groups = defaultdict(list)
    for r in candidates:
        if r['basis'] == 'operational':
            groups[r['company'],r['scope']].append(r)
    for (company,scope), group in groups.items():
        series = sorted(group, key=lambda r:r['end'])
        for a,b in zip(series,series[1:]):
            days = (date.fromisoformat(b['end'])-date.fromisoformat(a['end'])).days
            if not 80 <= days <= 100 or Decimal(b['value']) > Decimal(a['value'])*3:
                yield dict(check='Review gap or large increase', company=company, scope=scope,
                           start=a['end'], end=b['end'])


def main():
    manifest = json.loads((ROOT / 'manifest.json').read_text())
    sectors = {i:s for s,ids in LAUNCH.items() for i in ids.split()}
    if set(TICKERS) != set(sectors) or set(manifest) != set(sectors):
        raise ValueError('Incomplete launch manifest')
    rows = []
    for company, row in manifest.items():
        if row.get('facts'):
            rows.extend(financials(company, row))
            rows.extend(operating(company, row))
    rows.extend(coinbase_pdf())
    candidates = list(reconcile(rows))
    coverage = []
    for company, row in manifest.items():
        selected = [r for r in candidates if r['company'] == company]
        fin = [r for r in selected if r['basis'] != 'operational']
        ops = [r for r in selected if r['basis'] == 'operational']
        dates = sorted(r['end'] for r in selected)
        coverage.append(dict(company=company, sector=sectors[company], symbol=row['symbol'],
            issuer=row.get('issuer'), exchange=row.get('exchange'), cik=row.get('cik'),
            year_end=read_snapshot(row['submissions'])['fiscalYearEnd'] if row.get('submissions') else '',
            financial=len(fin), operational=len(ops), earliest=min(dates,default=''),
            latest=max(dates,default=''), metrics='|'.join(sorted({r['metric'] for r in selected})),
            status=row.get('issue') or ('pending review' if dates else 'all held or unavailable')))
    write('checks', list(checks(rows, candidates)))
    write('coverage', coverage)
    write('evidence', rows)
    write('review', candidates)
    write('exceptions', [r for r in rows if r['flags']])
    print(len(rows), 'evidence rows;', len(candidates), 'unique candidates')
    for r in coverage:
        print(r['company'],r['financial'],r['operational'],r['earliest'],r['latest'])


if __name__ == '__main__':
    main()
