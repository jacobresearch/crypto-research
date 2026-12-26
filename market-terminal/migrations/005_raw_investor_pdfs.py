import os

import psycopg2
from dotenv import load_dotenv

SCHEMA_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS raw_investor_pdfs (
        id SERIAL PRIMARY KEY,
        ticker TEXT NOT NULL,
        filename TEXT NOT NULL,
        local_file_path TEXT NOT NULL,
        file_size_bytes BIGINT,
        discovered_at TIMESTAMP DEFAULT NOW(),
        UNIQUE (ticker, filename)
    );
    """,
]


def run_migration():
    load_dotenv()
    database_url = os.environ["DATABASE_URL"]

    conn = psycopg2.connect(database_url)
    try:
        with conn:
            with conn.cursor() as cur:
                for statement in SCHEMA_STATEMENTS:
                    cur.execute(statement)
        print("Migration 005_raw_investor_pdfs applied successfully.")
    finally:
        conn.close()


if __name__ == "__main__":
    run_migration()
