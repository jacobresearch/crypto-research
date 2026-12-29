"""Run from market-terminal with python -m migrations.006_intelligence."""
import os
from pathlib import Path

import psycopg2
from psycopg2.extras import execute_values

from app.config.metrics import definitions
from app.config.registry import ALIASES, registry


def apply(cur):
    entities, categories = registry()
    cur.execute(Path(__file__).with_suffix(".sql").read_text())
    execute_values(cur, """INSERT INTO intelligence.companies (id,display_name)
        VALUES %s ON CONFLICT (id) DO NOTHING""", list(entities.items()))
    execute_values(cur, """INSERT INTO intelligence.company_categories
        VALUES %s ON CONFLICT DO NOTHING""", categories)
    execute_values(cur, """INSERT INTO intelligence.company_aliases
        VALUES %s ON CONFLICT DO NOTHING""", list(ALIASES.items()))
    execute_values(cur, """INSERT INTO intelligence.metric_definitions
        VALUES %s ON CONFLICT DO NOTHING""", list(definitions()))


if __name__ == "__main__":
    conn = psycopg2.connect(os.environ["DATABASE_URL"])
    try:
        with conn, conn.cursor() as cursor:
            apply(cursor)
    finally:
        conn.close()
