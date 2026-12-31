"""Creates documents and items, the shared store for sources and what agents extract.

app.documents.ensure_schema also creates the tables if it is missing, so running this first is
optional. The definitions live in app/documents.py, so the two never drift.
"""
import os
import sys
from pathlib import Path

import psycopg2
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.documents import SCHEMA_STATEMENTS  # noqa: E402


def run_migration():
    load_dotenv()
    database_url = os.environ["DATABASE_URL"]

    conn = psycopg2.connect(database_url)
    try:
        with conn:
            with conn.cursor() as cur:
                for statement in SCHEMA_STATEMENTS:
                    cur.execute(statement)
        print("Migration 009_documents_items applied successfully.")
    finally:
        conn.close()


if __name__ == "__main__":
    run_migration()
