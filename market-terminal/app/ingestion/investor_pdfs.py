import os
from pathlib import Path

import psycopg2
from dotenv import load_dotenv
from psycopg2.extras import execute_values

ENV_PATH = Path(__file__).resolve().parents[2] / ".env"

# PDFs are dropped in here manually (investor.coinbase.com and similar IR
# sites are Cloudflare-protected and not fetchable via plain HTTP requests).
# This script only catalogs whatever is already on disk — one subfolder
# per ticker, discovered automatically, no hardcoded company list.
DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "investor_pdfs"

UPSERT_SQL = """
    INSERT INTO raw_investor_pdfs (ticker, filename, local_file_path, file_size_bytes)
    VALUES %s
    ON CONFLICT (ticker, filename) DO NOTHING;
"""


def find_local_pdfs() -> list:
    if not DATA_DIR.exists():
        return []

    found = []
    for ticker_dir in sorted(DATA_DIR.iterdir()):
        if not ticker_dir.is_dir():
            continue
        ticker = ticker_dir.name
        for pdf_path in sorted(ticker_dir.glob("*.pdf")):
            found.append(
                {
                    "ticker": ticker,
                    "filename": pdf_path.name,
                    "local_file_path": str(pdf_path),
                    "file_size_bytes": pdf_path.stat().st_size,
                }
            )
    return found


def load_existing_keys(conn) -> set:
    with conn.cursor() as cur:
        cur.execute("SELECT ticker, filename FROM raw_investor_pdfs;")
        return {(row[0], row[1]) for row in cur.fetchall()}


def register_new_pdfs(conn, pdfs: list) -> int:
    if not pdfs:
        return 0
    rows = [
        (p["ticker"], p["filename"], p["local_file_path"], p["file_size_bytes"])
        for p in pdfs
    ]
    with conn.cursor() as cur:
        execute_values(cur, UPSERT_SQL, rows)
    conn.commit()
    return len(rows)


def main():
    load_dotenv(ENV_PATH)
    database_url = os.environ["DATABASE_URL"]

    conn = psycopg2.connect(database_url)
    try:
        existing = load_existing_keys(conn)
        local_pdfs = find_local_pdfs()
        new_pdfs = [p for p in local_pdfs if (p["ticker"], p["filename"]) not in existing]
        registered = register_new_pdfs(conn, new_pdfs)
    finally:
        conn.close()

    print(f"Found {len(local_pdfs)} PDF(s) on disk under {DATA_DIR}")
    print(f"Newly registered: {registered}")
    if new_pdfs:
        print("\nNewly registered files:")
        for p in new_pdfs:
            print(f"  {p['ticker']}: {p['filename']} ({p['file_size_bytes']:,} bytes)")

    already_tracked = len(local_pdfs) - len(new_pdfs)
    if already_tracked:
        print(f"\n{already_tracked} file(s) already tracked from a previous run.")


if __name__ == "__main__":
    main()
