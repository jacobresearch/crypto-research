import unittest
from datetime import date, datetime, timedelta

from app.checks import freshness

NOW = datetime(2026, 12, 31, 12)


class Freshness(unittest.TestCase):
    def test_classify(self):
        rows = [
            ("daily", date(2026, 12, 31), NOW - timedelta(hours=6)),
            ("weekly", date(2026, 12, 28), NOW - timedelta(days=3)),
            ("broken", date(2026, 12, 15), NOW - timedelta(days=12)),
            ("retired", date(2026, 6, 1), NOW - timedelta(days=200)),
            ("unknown", date(2026, 6, 1), None),
        ]
        stopped, long_ago, current = freshness.classify(rows, NOW)
        self.assertEqual([r[0] for r in stopped], ["broken"])
        self.assertEqual([r[0] for r in long_ago], ["retired", "unknown"])
        self.assertEqual([r[0] for r in current], ["daily", "weekly"])
        text = freshness.report(stopped, long_ago, current)
        self.assertIn("1 stopped updating", text)
        self.assertIn("| broken | 2026-12-15 | 12 |", text)


if __name__ == "__main__":
    unittest.main()
