import contextlib
import io
import unittest

from app import run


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


def go(args, fail_on=None, connect_fails=False):
    calls = []

    def connect():
        if connect_fails:
            raise RuntimeError("no DATABASE_URL")
        return FakeConn(calls, fail_on)

    err = io.StringIO()
    with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
        code = run.main(["tests.fixtures.run_target"] + args, log=run.RunLog(connect))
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


if __name__ == "__main__":
    unittest.main()
