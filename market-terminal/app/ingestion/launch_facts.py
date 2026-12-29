"""Evidence-preserving candidates, never direct writes to approved observations."""
from datetime import date
from decimal import Decimal

from app.ingestion.launch_sources import history, read_snapshot
from app.ingestion.sec_common import VALID_FORMS
from app.ingestion.sec_financials import CAPEX_CONCEPTS, REVENUE_CONCEPTS

US = {
    **dict.fromkeys(REVENUE_CONCEPTS, 'revenue'),
    **dict.fromkeys(CAPEX_CONCEPTS, 'capex'),
    'GrossProfit': 'gross_profit',
    'OperatingIncomeLoss': 'operating_income',
    'NetIncomeLoss': 'net_income',
    'NetCashProvidedByUsedInOperatingActivities': 'operating_cash_flow',
    'ResearchAndDevelopmentExpense': 'rd_expense',
    'CashAndCashEquivalentsAtCarryingValue': 'cash_equivalents',
}
IFRS = {
    'Revenue': 'revenue', 'GrossProfit': 'gross_profit',
    'ProfitLossFromOperatingActivities': 'operating_income',
    'ProfitLoss': 'net_income', 'CashFlowsFromUsedInOperatingActivities': 'operating_cash_flow',
    'PurchaseOfPropertyPlantAndEquipment': 'capex',
    'CashAndCashEquivalents': 'cash_equivalents',
    'ResearchAndDevelopmentExpense': 'rd_expense',
}


def duration(start, end):
    if not start:
        return 'instant'
    days = (date.fromisoformat(end) - date.fromisoformat(start)).days + 1
    for low, high, label in [(80, 100, 'quarter'), (170, 195, 'half'),
                             (260, 290, 'nine_month_ytd'), (350, 380, 'annual')]:
        if low <= days <= high:
            return label
    return 'irregular'


def filing(cik, accession):
    return ('https://www.sec.gov/Archives/edgar/data/' + str(int(cik)) + '/'
            + accession.replace('-', '') + '/' + accession + '-index.htm')


def financials(company, row):
    data = read_snapshot(row['facts'])
    sub = read_snapshot(row['submissions'])
    if not (int(data['cik']) == int(row['cik']) == int(sub['cik'])):
        raise ValueError(company)
    recent = history(row)
    filings = {a: (recent['reportDate'][i], recent['form'][i], recent['filingDate'][i])
               for i, a in enumerate(recent['accessionNumber'])}
    listing = list(zip(sub['tickers'], sub['exchanges']))
    for taxonomy, concepts, basis in [('us-gaap', US, 'GAAP'), ('ifrs-full', IFRS, 'IFRS')]:
        for tag, metric in concepts.items():
            concept = data['facts'].get(taxonomy, {}).get(tag, {})
            for currency, entries in concept.get('units', {}).items():
                for item in entries:
                    form, end, accession = item['form'], item['end'], item['accn']
                    if end < '2023-01-01' or form.split('/')[0] not in VALID_FORMS:
                        continue
                    issues = []
                    start = item.get('start')
                    freq = duration(start, end)
                    if (row['symbol'], row['exchange']) not in listing:
                        issues.append('listing')
                    if filings.get(accession) != (end, form, item['filed']):
                        # Comparative FY/FP fields refer to the filing, not the prior column.
                        issues.append('comparative_or_missing_filing')
                    if not item.get('fy') or item.get('fp') not in ('Q1','Q2','Q3','FY'):
                        issues.append('fiscal_label')
                    if item['filed'] < end or end > date.today().isoformat():
                        issues.append('chronology')
                    if company == 'tsmc' and currency != 'TWD':
                        issues.append('parallel_reporting_currency')
                    if currency not in ('USD','EUR','TWD','BRL','GBP','JPY','SEK'):
                        issues.append('currency')
                    if freq == 'irregular' or (freq == 'instant') != (metric == 'cash_equivalents'):
                        issues.append('duration')
                    if freq == 'quarter' and item.get('fp') == 'FY':
                        issues.append('quarter_in_annual_filing')
                    if freq == 'annual' and item.get('fp') != 'FY':
                        issues.append('annual_alignment')
                    if freq in ('half','nine_month_ytd'):
                        issues.append('interim_cumulative')
                    if company in ('securitize','blackrock','franklin-resources'):
                        issues.append('issuer_history')
                    if company == 'bullish' and metric == 'revenue':
                        issues.append('gross_vs_net')
                    value = Decimal(str(item['val']))
                    if not value.is_finite() or (metric in ('cash_equivalents','capex') and value < 0):
                        issues.append('value')
                    yield dict(company=company, metric=metric, scope='consolidated', basis=basis,
                               start=start or end, end=end, frequency=freq, filing_fy=item.get('fy'),
                               filing_fp=item.get('fp'), raw=str(item['val']), unit=currency,
                               value=str(value), currency=currency, source=filing(row['cik'], accession),
                               publication=item['filed'], locator=taxonomy + ':' + tag, form=form,
                               sha256=row['facts'], method='SEC Company Facts v1', flags=issues)
