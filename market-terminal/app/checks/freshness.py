"""Which signals have stopped updating.

Every scheduled import rewrites its signals, which sets calculated_at, so a
signal not rewritten for over a week has stopped: its import is failing or was
taken off the schedule. Signals untouched for longer than LONG_AGO_DAYS are
treated as retired or run by hand, and listed separately.

Writes a table to the run's summary page on GitHub (or prints it locally) and a
warning for each stopped signal. It warns rather than fails: a failing import
already fails the run, and this catches the rarer case of one that stops quietly.

    python -m app.checks.freshness
"""
import os
from datetime import datetime

from app.ingestion.agentic import connect

STALE_DAYS = 8
LONG_AGO_DAYS = 45

QUERY = """
    SELECT signal_name, MAX(date), MAX(calculated_at)
    FROM signals
    GROUP BY signal_name
    ORDER BY MAX(calculated_at);
"""


def classify(rows: list, now: datetime) -> tuple:
    """Splits (name, latest date, last calculated) rows into stopped, long ago and current."""
    stopped, long_ago, current = [], [], []
    for name, latest, calculated in rows:
        age = (now - calculated).days if calculated else None
        if age is None or age > LONG_AGO_DAYS:
            long_ago.append((name, latest, age))
        elif age > STALE_DAYS:
            stopped.append((name, latest, age))
        else:
            current.append((name, latest, age))
    return stopped, long_ago, current


def report(stopped: list, long_ago: list, current: list) -> str:
    lines = [f"## Data freshness\n\n{len(current)} signals updated in the last {STALE_DAYS} days."]
    if stopped:
        lines.append(f"\n**{len(stopped)} stopped updating** (last rewritten {STALE_DAYS}–{LONG_AGO_DAYS} days ago):\n")
        lines.append("| Signal | Latest date | Days since rewritten |\n|---|---|---|")
        lines += [f"| {n} | {d} | {a} |" for n, d, a in stopped]
    if long_ago:
        lines.append(f"\n{len(long_ago)} not rewritten for over {LONG_AGO_DAYS} days (retired or run by hand): "
                     + ", ".join(n for n, _, _ in long_ago))
    return "\n".join(lines) + "\n"


def main() -> None:
    conn = connect()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT NOW()::timestamp;")
            now = cur.fetchone()[0]
            cur.execute(QUERY)
            rows = cur.fetchall()
    finally:
        conn.close()
    stopped, long_ago, current = classify(rows, now)
    text = report(stopped, long_ago, current)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a") as f:
            f.write(text)
    print(text)
    for name, _, age in stopped:
        print(f"::warning title=Signal stopped updating::{name} was last rewritten {age} days ago")


if __name__ == "__main__":
    main()
