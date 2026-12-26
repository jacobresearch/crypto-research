import os

import psycopg2
from dotenv import load_dotenv

SCHEMA_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS raw_investor_decks (
        id SERIAL PRIMARY KEY,
        ticker TEXT NOT NULL,
        filing_date DATE NOT NULL,
        exhibit_description TEXT,
        local_file_path TEXT NOT NULL,
        sec_url TEXT NOT NULL,
        downloaded_at TIMESTAMP DEFAULT NOW(),
        UNIQUE (sec_url)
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
        print("Migration 004_raw_investor_decks applied successfully.")
    finally:
        conn.close()


if __name__ == "__main__":
    run_migration()
