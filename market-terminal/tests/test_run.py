import contextlib
import io
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from unittest import mock

import psycopg2

from app import run
from app.ingestion import agentic


class FakeCursor:
    def __init__(self, calls, fail_on=None):
        self.calls, self.fail_on = calls, fail_on

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, sql, params=None):
        if self.fail_on and self.fail_on in sql:
            raise RuntimeError("database is down")
        self.calls.append((" ".join(sql.split()), params))

    def fetchone(self):
        return (42,)


class FakeConn:
    def __init__(self, calls, fail_on=None):
        self.calls, self.fail_on, self.autocommit = calls, fail_on, False

    def cursor(self):
        return FakeCursor(self.calls, self.fail_on)

    def close(self):
        pass


def go(args, fail_on=None, connect_fails=False, local_path=None):
    calls = []
    local_path = local_path or Path(tempfile.mkdtemp()) / "runs.jsonl"

    def connect():
        if connect_fails:
            raise RuntimeError("no DATABASE_URL")
        return FakeConn(calls, fail_on)

    err = io.StringIO()
    with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
        code = run.main(["tests.fixtures.run_target"] + args, log=run.RunLog(connect, local_path))
    updates = [p for s, p in calls if s.startswith("UPDATE agent_runs")]
    return code, updates, err.getvalue()


class Run(unittest.TestCase):
    def test_success_is_recorded(self):
        code, updates, _ = go(["ok"])
        self.assertEqual(code, 0)
        self.assertEqual(updates, [("succeeded", 0, None, 42)])

    def test_explicit_zero_exit_succeeds(self):
        code, updates, _ = go(["exit0"])
        self.assertEqual((code, updates[0][0]), (0, "succeeded"))

    def test_exception_fails_with_traceback(self):
        code, updates, err = go(["raise"])
        self.assertEqual(code, 1)
        status, exit_code, error, _ = updates[0]
        self.assertEqual((status, exit_code), ("failed", 1))
        self.assertIn("source returned nothing", error)
        self.assertIn("source returned nothing", err)

    def test_exit_code_passes_through(self):
        code, updates, _ = go(["exit3"])
        self.assertEqual(code, 3)
        self.assertEqual(updates[0][:3], ("failed", 3, "Exited with code 3"))

    def test_unreachable_database_does_not_change_result(self):
        self.assertEqual(go(["ok"], connect_fails=True)[0], 0)
        code, updates, err = go(["exit3"], connect_fails=True)
        self.assertEqual((code, updates), (3, []))
        self.assertIn("Could not record the start", err)

    def test_failed_finish_write_does_not_change_result(self):
        code, _, err = go(["raise"], fail_on="UPDATE")
        self.assertEqual(code, 1)
        self.assertIn("Could not record the end", err)

    def test_string_exit_is_failure(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(run.exit_code_of(SystemExit("bad input")), 1)
        self.assertEqual(run.exit_code_of(SystemExit(None)), 0)


class LocalLog(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "logs/runs.jsonl"
        patcher = mock.patch.dict("os.environ")
        patcher.start()
        self.addCleanup(patcher.stop)
        run.os.environ.pop("GITHUB_ACTIONS", None)

    def only(self):
        return run.unrecorded_runs(self.path)["tests.fixtures.run_target"]

    def test_recorded_runs_are_not_kept_locally(self):
        go(["raise"], local_path=self.path)
        self.assertEqual(run.unrecorded_runs(self.path), {})

    def test_failure_with_database_down_is_kept(self):
        go(["raise"], connect_fails=True, local_path=self.path)
        self.assertEqual((self.only()["status"], self.only()["run_id"]), ("failed", None))
        self.assertIn("source returned nothing", self.only()["error"])

    def test_failed_finish_write_is_kept_with_its_row(self):
        go(["raise"], fail_on="UPDATE", local_path=self.path)
        self.assertEqual((self.only()["status"], self.only()["run_id"]), ("failed", 42))

    def test_latest_wins_and_broken_lines_are_skipped(self):
        go(["raise"], connect_fails=True, local_path=self.path)
        with open(self.path, "a") as f:
            f.write('{"agent": "cut sho\n')
        go(["ok"], connect_fails=True, local_path=self.path)
        self.assertEqual(self.only()["status"], "succeeded")

    def test_github_keeps_nothing(self):
        run.os.environ["GITHUB_ACTIONS"] = "true"
        go(["raise"], connect_fails=True, local_path=self.path)
        self.assertFalse(self.path.exists())

    def test_supersedes(self):
        go(["raise"], connect_fails=True, local_path=self.path)
        entry = self.only()
        started = entry["started_at"]
        self.assertTrue(run.supersedes(entry, None, None))
        self.assertTrue(run.supersedes(entry, 7, started - timedelta(hours=1)))
        self.assertFalse(run.supersedes(entry, 7, started + timedelta(hours=1)))
        self.assertTrue(run.supersedes({**entry, "run_id": 7}, 7, started + timedelta(seconds=1)))


class ConnectRetries(unittest.TestCase):
    def attempt(self, results, waits=(5, 15)):
        with mock.patch.dict("os.environ", {"DATABASE_URL": "postgresql://test"}), \
                mock.patch("psycopg2.connect", side_effect=results) as connect, \
                mock.patch.object(agentic.time, "sleep") as sleep, contextlib.redirect_stderr(io.StringIO()):
            try:
                result = agentic.connect(waits=waits)
            except psycopg2.OperationalError:
                result = "failed"
        return result, connect.call_count, [c.args[0] for c in sleep.call_args_list]

    def test_recovers_after_a_drop(self):
        self.assertEqual(self.attempt([psycopg2.OperationalError("down"), "conn"]), ("conn", 2, [5]))

    def test_gives_up_after_the_last_wait(self):
        self.assertEqual(self.attempt([psycopg2.OperationalError("down")] * 3), ("failed", 3, [5, 15]))

    def test_no_waits_tries_once(self):
        self.assertEqual(self.attempt([psycopg2.OperationalError("down")], waits=()), ("failed", 1, []))


if __name__ == "__main__":
    unittest.main()
