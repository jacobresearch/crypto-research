"""MCP servers in the official Model Context Protocol Registry, by month first published.

The registry (https://registry.modelcontextprotocol.io) lists every published
version of every server. This import keeps one row per server name in
mcp_registry_servers: when it first appeared, and whether its latest version
offers a remote (hosted) endpoint, a package to run locally, or both. Counting
names rather than versions keeps a server that publishes often from counting
as many integrations.

The first run reads the whole registry. Later runs ask only for entries
updated since the last one, so they take a few requests. The signal then
holds the monthly counts the chart needs.

A listing is not proof that a server is used: the registry measures supply.

Data: MCP Registry, public API.

    python -m app.ingestion.mcp_registry                      # update the table and the signal
    python -m app.ingestion.mcp_registry --preview out.json   # read the whole registry, no database
"""
from collections import defaultdict
from datetime import date, datetime, timedelta
from typing import Iterable, Optional

from app.ingestion.agentic import get_json, run, shrank

API_URL = "https://registry.modelcontextprotocol.io/v0.1/servers"
SOURCE_URL = "https://registry.modelcontextprotocol.io"
SIGNAL_NAME = "mcp_registry_servers"
META = "io.modelcontextprotocol.registry/official"
PAGE_SIZE = 100
# Ask for a little more than a day back, so an entry updated during the last run is not missed.
OVERLAP = timedelta(days=1)
# Far more pages than the registry has: a cursor that never ends means a broken API.
MAX_PAGES = 20_000

# Limits outside which the data must be wrong.
MIN_SERVERS = 1_000
MAX_SHRINKAGE = 0.10

SCHEMA_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS mcp_registry_servers (
        name TEXT PRIMARY KEY,
        first_published TIMESTAMPTZ NOT NULL,
        updated_at TIMESTAMPTZ NOT NULL,
        status TEXT,
        remote BOOLEAN,
        package BOOLEAN,
        last_seen DATE NOT NULL
    );
    """,
]

# Keeps the earliest first appearance and the latest version's details.
UPSERT_SERVER_SQL = """
    INSERT INTO mcp_registry_servers AS t (name, first_published, updated_at, status, remote, package, last_seen)
    VALUES (%(name)s, %(first_published)s, %(updated_at)s, %(status)s, %(remote)s, %(package)s, %(last_seen)s)
    ON CONFLICT (name) DO UPDATE SET
        first_published = LEAST(t.first_published, EXCLUDED.first_published),
        updated_at = GREATEST(t.updated_at, EXCLUDED.updated_at),
        status = COALESCE(EXCLUDED.status, t.status),
        remote = COALESCE(EXCLUDED.remote, t.remote),
        package = COALESCE(EXCLUDED.package, t.package),
        last_seen = EXCLUDED.last_seen;
"""


def parse_time(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def fetch_entries(updated_since: Optional[datetime] = None) -> Iterable[dict]:
    cursor, pages, seen = None, 0, set()
    while True:
        params = {"limit": PAGE_SIZE}
        if cursor:
            params["cursor"] = cursor
        if updated_since:
            params["updated_since"] = updated_since.isoformat().replace("+00:00", "Z")
        page = get_json(API_URL, params)
        yield from page.get("servers") or []
        cursor, pages = (page.get("metadata") or {}).get("nextCursor"), pages + 1
        if not cursor:
            return
        if cursor in seen or pages >= MAX_PAGES:
            raise SystemExit(f"MCP Registry pagination did not end after {pages} pages")
        seen.add(cursor)


def merge(entries: Iterable[dict], today: date) -> dict:
    """Server name to its row, from any number of its versions."""
    servers = {}
    for entry in entries:
        server, meta = entry.get("server") or {}, (entry.get("_meta") or {}).get(META) or {}
        name, published = server.get("name"), meta.get("publishedAt")
        if not name or not published:
            continue
        updated = meta.get("updatedAt") or published
        row = servers.setdefault(name, {"name": name, "first_published": published, "updated_at": updated,
                                        "status": None, "remote": None, "package": None, "last_seen": today})
        row["first_published"] = min(row["first_published"], published, key=parse_time)
        row["updated_at"] = max(row["updated_at"], updated, key=parse_time)
        if meta.get("isLatest"):
            row["status"] = meta.get("status")
            row["remote"] = bool(server.get("remotes"))
            row["package"] = bool(server.get("packages"))
    return servers


def build_metadata(rows: Iterable[dict], today: date) -> dict:
    """`rows`: one per server, with first_published as text or a datetime."""
    months = defaultdict(lambda: {"all": 0, "remote": 0})
    totals = {"servers": 0, "remote": 0, "package": 0, "both": 0, "new_30d": 0}
    for r in rows:
        if r["status"] == "deleted":
            continue
        first = r["first_published"]
        first = parse_time(first) if isinstance(first, str) else first
        month = months[first.strftime("%Y-%m")]
        month["all"] += 1
        totals["servers"] += 1
        totals["new_30d"] += (today - first.date()).days < 30
        if r["remote"]:
            month["remote"] += 1
            totals["remote"] += 1
        if r["package"]:
            totals["package"] += 1
        if r["remote"] and r["package"]:
            totals["both"] += 1
    return {
        "as_of": today.isoformat(),
        **totals,
        # The current month is still running.
        "new_by_month": dict(sorted(months.items())),
        "source": SOURCE_URL,
    }


def find_problems(metadata: dict, stored: Optional[dict]) -> list:
    problems = []
    if metadata["servers"] < MIN_SERVERS:
        problems.append(f"only {metadata['servers']} servers")
    if stored and shrank(metadata["servers"], stored.get("servers"), MAX_SHRINKAGE):
        problems.append(f"servers fell from {stored['servers']} to {metadata['servers']}")
    return problems


def update_table(conn, today: date) -> list:
    """Bring the table up to date and return every row."""
    from psycopg2.extras import RealDictCursor, execute_batch

    with conn.cursor() as cur:
        for statement in SCHEMA_STATEMENTS:
            cur.execute(statement)
        cur.execute("SELECT MAX(updated_at) FROM mcp_registry_servers;")
        newest = cur.fetchone()[0]
    servers = merge(fetch_entries(newest - OVERLAP if newest else None), today)
    with conn.cursor() as cur:
        execute_batch(cur, UPSERT_SERVER_SQL, list(servers.values()), page_size=500)
    conn.commit()
    print(f"MCP Registry: {len(servers):,} servers {'updated' if newest else 'loaded from the full registry'}")
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("SELECT name, first_published, status, remote, package FROM mcp_registry_servers;")
        return cur.fetchall()


def build(today: date, stored: Optional[dict], conn) -> tuple:
    rows = update_table(conn, today) if conn else list(merge(fetch_entries(), today).values())
    metadata = build_metadata(rows, today)
    return metadata["servers"], metadata


def describe(m: dict) -> str:
    return f"{m['servers']:,} servers ({m['remote']:,} remote, {m['package']:,} with a package), {m['new_30d']:,} new in 30 days"


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
