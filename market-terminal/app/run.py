"""Runs an import, signal or check and records the run in agent_runs.

    python -m app.run app.ingestion.fred [args...]

The module runs exactly as it would with `python -m`, and the process exits with
the module's own exit code. Recording is best effort: if the database cannot be
reached to log the run, a warning is printed and the module's result stands, so
logging can never be the reason a run fails.

Each run gets one row: the module, where it ran (GitHub Actions or this machine),
when it started and finished, its status (running, succeeded, failed) and, for a
failure, the end of the traceback. Later agents add counts and cost to the same row.
"""
import os
import runpy
import socket
import sys
import traceback
from typing import Optional

SCHEMA_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS agent_runs (
        id BIGSERIAL PRIMARY KEY,
        agent TEXT NOT NULL,
        host TEXT NOT NULL,
        started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        finished_at TIMESTAMPTZ,
        status TEXT NOT NULL DEFAULT 'running'
            CHECK (status IN ('running', 'succeeded', 'failed')),
        exit_code INTEGER,
        error TEXT,
        items_in INTEGER,
        items_out INTEGER,
        cost_usd NUMERIC(10, 4),
        run_url TEXT,
        metadata JSONB
    );
    """,
    "CREATE INDEX IF NOT EXISTS agent_runs_agent_started ON agent_runs (agent, started_at DESC);",
    "CREATE INDEX IF NOT EXISTS agent_runs_status_started ON agent_runs (status, started_at DESC);",
]

ERROR_CHARS = 4000


def host() -> str:
    if os.environ.get("GITHUB_ACTIONS") == "true":
        return "github-actions"
    return socket.gethostname()


def run_url() -> Optional[str]:
    server, repo, run_id = (os.environ.get(k) for k in ("GITHUB_SERVER_URL", "GITHUB_REPOSITORY", "GITHUB_RUN_ID"))
    if server and repo and run_id:
        return f"{server}/{repo}/actions/runs/{run_id}"
    return None


def exit_code_of(exc: SystemExit) -> int:
    """The process exit code a SystemExit would produce."""
    code = exc.code
    if code is None:
        return 0
    if isinstance(code, int):
        return code
    print(code, file=sys.stderr)  # sys.exit("message") prints the message and exits 1
    return 1


def execute(module: str, args: list) -> tuple:
    """Runs `module` as __main__. Returns (exit code, error text or None)."""
    saved_argv = sys.argv
    sys.argv = [module] + args
    try:
        runpy.run_module(module, run_name="__main__", alter_sys=True)
        return 0, None
    except SystemExit as exc:
        code = exit_code_of(exc)
        return code, (None if code == 0 else f"Exited with code {code}")
    except BaseException:  # noqa: BLE001 - recorded, then reported with the usual traceback
        text = traceback.format_exc()
        print(text, file=sys.stderr, end="")
        return 1, text[-ERROR_CHARS:]
    finally:
        sys.argv = saved_argv


class RunLog:
    """Writes the agent_runs row. Every method swallows database errors with a warning."""

    def __init__(self, connect=None):
        self.connect = connect
        self.conn = None
        self.run_id = None

    def _warn(self, action: str, exc: Exception) -> None:
        message = f"Could not {action} in agent_runs: {exc}".replace("\n", " ")
        prefix = "::warning title=Run not recorded::" if os.environ.get("GITHUB_ACTIONS") == "true" else "Warning: "
        print(prefix + message, file=sys.stderr)

    def start(self, agent: str) -> None:
        try:
            if self.connect is None:
                from app.ingestion.agentic import connect
                self.connect = connect
            self.conn = self.connect()
            self.conn.autocommit = True
            with self.conn.cursor() as cur:
                for statement in SCHEMA_STATEMENTS:
                    cur.execute(statement)
                cur.execute(
                    "INSERT INTO agent_runs (agent, host, run_url) VALUES (%s, %s, %s) RETURNING id;",
                    (agent, host(), run_url()),
                )
                self.run_id = cur.fetchone()[0]
        except Exception as exc:  # noqa: BLE001
            self._warn("record the start of the run", exc)
            self.close()

    def finish(self, exit_code: int, error: Optional[str]) -> None:
        if self.run_id is None:
            return
        try:
            with self.conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE agent_runs
                    SET finished_at = NOW(), status = %s, exit_code = %s, error = %s
                    WHERE id = %s;
                    """,
                    ("succeeded" if exit_code == 0 else "failed", exit_code, error, self.run_id),
                )
        except Exception as exc:  # noqa: BLE001
            self._warn("record the end of the run", exc)
        finally:
            self.close()

    def close(self) -> None:
        if self.conn is not None:
            try:
                self.conn.close()
            except Exception:  # noqa: BLE001
                pass
            self.conn = None


def main(argv: list, log: Optional[RunLog] = None) -> int:
    if not argv:
        print("Usage: python -m app.run <module> [args...]", file=sys.stderr)
        return 2
    module, args = argv[0], argv[1:]
    log = log or RunLog()
    log.start(module)
    # The connection is closed while the module runs, so a long import does not
    # hold one open; finish() reconnects.
    log.close()
    code, error = execute(module, args)
    if log.run_id is not None:
        try:
            log.conn = log.connect()
            log.conn.autocommit = True
        except Exception as exc:  # noqa: BLE001
            log._warn("record the end of the run", exc)
            return code
    log.finish(code, error)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
