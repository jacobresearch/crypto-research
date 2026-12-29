import importlib
import os
import unittest

from app.config.metrics import definitions
from app.config.registry import ALIASES, registry


class Registry(unittest.TestCase):
    def test_coverage(self):
        companies, rows = registry()
        self.assertEqual((len(companies), len(rows)), (332, 364))
        self.assertEqual(len({(i, s) for i, s, _, launch in rows if launch}), 40)
        self.assertEqual({s for i, s, _, _ in rows if i == "circle"}, {"payments", "tokenization"})
        self.assertTrue(set(ALIASES.values()) <= companies.keys())
        self.assertEqual(sum(i == "tesla" for i, *_ in rows), 2)

    def test_metrics(self):
        names = [name for name, *_ in definitions()]
        self.assertEqual(len(names), len(set(names)))
        self.assertTrue({"ai_capex", "capex", "tokenized_aum", "traditional_aum"} <= set(names))


@unittest.skipUnless(os.getenv("TEST_DATABASE_URL"), "requires disposable PostgreSQL")
class Migration(unittest.TestCase):
    def test_replay_and_review(self):
        import psycopg2
        apply = importlib.import_module("migrations.006_intelligence").apply
        db = psycopg2.connect(os.environ["TEST_DATABASE_URL"])
        self.addCleanup(db.close)  # rollback all fixtures and DDL
        c = db.cursor()
        c.execute("SELECT to_regnamespace('intelligence')")
        self.assertIsNone(c.fetchone()[0], "Use an empty test database")
        apply(c)
        apply(c)

        def scalar(sql):
            c.execute(sql)
            return c.fetchone()[0]

        def blocked(sql):
            c.execute("SAVEPOINT probe")
            with self.assertRaises(psycopg2.IntegrityError):
                c.execute(sql)
            c.execute("ROLLBACK TO probe")

        self.assertEqual(scalar("SELECT count(*) FROM companies"), 332)
        self.assertEqual(scalar("SELECT count(*) FROM company_categories"), 364)
        self.assertEqual(scalar("SELECT count(*) FROM companies WHERE ingestion_enabled"), 0)
        blocked("UPDATE companies SET ingestion_enabled=true WHERE id='visa'")
        c.execute("""
            UPDATE companies SET entity_type='company',listing='public',ticker='TEST',
            exchange='test',legal_identity='test',ownership='test',reporting_calendar='test',
            availability='test',verification_url='https://example.org',verified_at=now(),
            ingestion_enabled=true WHERE id='visa';
            INSERT INTO ingestion_runs(adapter,version) VALUES ('fixture','1');
            INSERT INTO source_documents(company_id,run_id,source_url,sha256,published,document_type)
            VALUES ('visa',1,'https://example.org',repeat('a',64),'2024-04-30','release');
            INSERT INTO company_metrics VALUES ('visa','revenue','group',1,'GAAP','test');
        """)
        insert = """INSERT INTO financial_observations(company_id,document_id,run_id,
            metric_id,scope,definition_version,basis,period_start,period_end,frequency,
            fiscal_year,fiscal_quarter,original_value,original_unit,currency,
            normalized_value,normalization,locator,extraction_method,revision)
            VALUES ('visa',1,1,'revenue','group',1,'GAAP','2024-01-01','2024-03-31',
            'quarter',2024,1,'1','USD','USD',1,'identity','p1','fixture',1)"""
        c.execute(insert)
        blocked(insert)
        count = "SELECT count(*) FROM publishable_observations"
        self.assertEqual(scalar(count), 0)
        blocked("UPDATE financial_observations SET validation_status='approved'")
        approve = """UPDATE financial_observations SET validation_status='approved',
                     reviewer='test',reviewed_at=now()"""
        c.execute(approve)
        self.assertEqual(scalar(count), 0)
        c.execute("UPDATE source_documents SET publication_cleared=true")
        self.assertEqual(scalar(count), 1)
        c.execute(insert[:-2] + "2)")
        blocked(approve)
        c.execute("UPDATE financial_observations SET validation_status='superseded' WHERE revision=1")
        c.execute(approve + " WHERE revision=2")
        self.assertEqual(scalar("SELECT revision FROM publishable_observations"), 2)
