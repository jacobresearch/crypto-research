import unittest

from app import drafts


class FakeConn:
    """Stands in for a connection and its cursor; the kind rule reads as `definition`."""

    def __init__(self, definition):
        self.definition, self.executed = definition, []

    def cursor(self):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, sql, params=None):
        self.executed.append(sql)

    def fetchone(self):
        return (self.definition,) if self.definition else None

    def commit(self):
        pass


def rule(kinds):
    return "CHECK ((kind = ANY (ARRAY[" + ", ".join(f"'{k}'::text" for k in kinds) + "])))"


class KindRule(unittest.TestCase):
    def altered(self, definition):
        conn = FakeConn(definition)
        drafts.ensure_schema(conn)
        return sum("ALTER TABLE" in s for s in conn.executed)

    def test_current_rule_is_left_alone(self):
        self.assertEqual(self.altered(rule(drafts.KINDS)), 0)

    def test_old_or_missing_rule_is_replaced(self):
        self.assertEqual(self.altered(rule(drafts.KINDS[:-1])), 2)
        self.assertEqual(self.altered(rule(drafts.KINDS + ("linkedin_post",))), 2)
        self.assertEqual(self.altered(None), 2)


if __name__ == "__main__":
    unittest.main()
