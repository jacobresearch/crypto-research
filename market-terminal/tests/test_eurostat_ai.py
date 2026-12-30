import unittest
from datetime import date

from app.ingestion import eurostat_ai as ea

TODAY = date(2026, 12, 30)


def jsonstat(dimensions: dict, values: dict, status=None):
    """A small JSON-stat response: `dimensions` maps each dimension to its codes,
    `values` maps a tuple of codes (in dimension order) to a value."""
    ids = list(dimensions)
    sizes = [len(dimensions[d]) for d in ids]
    out, flags = {}, {}
    for codes, value in values.items():
        p = 0
        for d, c in zip(ids, codes):
            p = p * len(dimensions[d]) + dimensions[d].index(c)
        out[str(p)] = value
        if status and codes in status:
            flags[str(p)] = status[codes]
    return {
        "id": ids,
        "size": sizes,
        "value": out,
        "status": flags,
        "updated": "2026-06-15",
        "dimension": {
            d: {"category": {"index": {c: i for i, c in enumerate(cs)}, "label": {c: f"label {c}" for c in cs}}}
            for d, cs in dimensions.items()
        },
        "extension": {"status": {"label": {"b": "break in time series"}}},
    }


HEADLINE = jsonstat(
    {"indic_is": ["E_AI_TANY"], "unit": ["PC_ENT"], "size_emp": ["GE10", "GE250"], "geo": ["EU27_2020", "NL"], "time": ["2024", "2025"]},
    {
        ("E_AI_TANY", "PC_ENT", "GE10", "EU27_2020", "2024"): 13.48,
        ("E_AI_TANY", "PC_ENT", "GE10", "EU27_2020", "2025"): 19.95,
        ("E_AI_TANY", "PC_ENT", "GE250", "EU27_2020", "2025"): 55.03,
        ("E_AI_TANY", "PC_ENT", "GE10", "NL", "2025"): 33.21,
    },
    status={("E_AI_TANY", "PC_ENT", "GE10", "NL", "2025"): "b"},
)
TECHNOLOGIES = jsonstat(
    {"indic_is": ["E_AI_TANY", "E_AI_TTM", "E_AI_TPVSG"], "time": ["2024", "2025"]},
    {
        ("E_AI_TANY", "2024"): 13.48,
        ("E_AI_TTM", "2024"): 6.88,
        ("E_AI_TTM", "2025"): 11.75,
        ("E_AI_TPVSG", "2025"): 9.55,
    },
)
TECHNOLOGIES["dimension"]["indic_is"]["category"]["label"]["E_AI_TPVSG"] = (
    "Enterprises using AI technologies generating pictures, videos, sound/audio"
)


class BuildMetadata(unittest.TestCase):
    def setUp(self):
        self.m = ea.build_metadata(HEADLINE, TECHNOLOGIES, TODAY)

    def test_shares_by_country_size_and_year(self):
        self.assertEqual(self.m["shares"]["EU27_2020"]["GE10"], {"2024": 13.48, "2025": 19.95})
        self.assertEqual(self.m["shares"]["EU27_2020"]["GE250"], {"2025": 55.03})

    def test_break_flags(self):
        self.assertEqual(self.m["flags"], {"NL": {"2025": "b"}})

    def test_added_technologies(self):
        self.assertEqual(
            self.m["technologies_added"],
            [{"year": "2025", "code": "E_AI_TPVSG", "technology": "generating pictures, videos, sound/audio"}],
        )

    def test_latest_eu_share(self):
        self.assertEqual(ea.eu_latest(self.m), ("2025", 19.95))


class FindProblems(unittest.TestCase):
    def metadata(self, countries=30, years=("2023", "2024", "2025"), value=20.0):
        shares = {f"C{i}": {"GE10": {y: value for y in years}} for i in range(countries)}
        shares["EU27_2020"] = {"GE10": {y: value for y in years}}
        return {"shares": shares}

    def test_checks(self):
        self.assertEqual(ea.find_problems(self.metadata(), None, TODAY), [])
        for bad, stored, expected in (
            (self.metadata(countries=5), None, "only 6 countries"),
            (self.metadata(years=("2025",)), None, "only 1 years"),
            (self.metadata(value=140.0), None, "not a percentage"),
            (self.metadata(years=("2019", "2020", "2021")), None, "latest year"),
            (self.metadata(countries=25), self.metadata(countries=40), "dropped from"),
        ):
            self.assertIn(expected, " ".join(ea.find_problems(bad, stored, TODAY)))


if __name__ == "__main__":
    unittest.main()
