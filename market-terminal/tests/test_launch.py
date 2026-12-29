import unittest
from collections import Counter

from bs4 import BeautifulSoup

from app.config.registry import LAUNCH
from app.ingestion.launch_sources import TICKERS
from app.ingestion.launch_facts import duration
from app.ingestion.launch_operating import tables, narrative
from app.ingestion.launch_review import reconcile


class Launch(unittest.TestCase):
    def test_universe(self):
        self.assertEqual(set(TICKERS), {i for ids in LAUNCH.values() for i in ids.split()})
        self.assertEqual(len(TICKERS), 40)
        self.assertEqual(Counter(t for t in TICKERS.values() if t).most_common(1)[0][1], 1)

    def test_duration(self):
        self.assertEqual(duration(None, '2024-01-31'), 'instant')
        self.assertEqual(duration('2024-02-01', '2024-04-30'), 'quarter')
        self.assertEqual(duration('2024-01-01', '2024-09-30'), 'nine_month_ytd')
        self.assertEqual(duration('2023-01-29', '2024-02-03'), 'annual')
        self.assertEqual(duration('2024-01-01', '2024-01-31'), 'irregular')

    def test_revision(self):
        r = dict(company='sample', metric='revenue', scope='group', basis='GAAP',
                 start='2023-01-01', end='2023-03-31', frequency='quarter', currency='USD',
                 value='20', flags=[], source='a', publication='2023-05-01', locator='tag', form='10-Q')
        result = list(reconcile([r,dict(r, source='b')]))
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]['evidence_count'], 2)
        self.assertEqual(list(reconcile([r,dict(r,value='21',flags=[])])), [])
        self.assertIn('conflicting_disclosures', r['flags'])

    def test_payment_scale_and_header(self):
        table = """<table><tr><td>Three Months Ended</td></tr>
        <tr><td>December 31, 2024 September 30, 2024 June 30, 2024 March 31, 2024 December 31, 2023</td></tr>
        <tr><td>(In millions)</td></tr><tr><td>TPV (4) $ 1,200 $ 900 $ 800 $ 700 $ 600</td></tr></table>"""
        rows = list(tables('PYPL', BeautifulSoup(table,'html.parser')))
        self.assertEqual(len(rows),5)
        self.assertEqual(rows[0][1]['value'],'1200000000')
        self.assertEqual(rows[-1][1]['start'],'2023-10-01')
        self.assertEqual(list(tables('PYPL', BeautifulSoup(table.replace('millions','thousands'),'html.parser'))), [])

    def test_exclude_preliminary(self):
        text = 'Results for quarter ended June 30, 2024. The Company placed 100 da Vinci surgical systems.'
        self.assertEqual(list(narrative('ISRG', 'Preliminary '+text)), [])
        self.assertEqual(list(narrative('ISRG',text))[0][1]['metric'],'robot_placements')
