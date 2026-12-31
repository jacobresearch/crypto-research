import unittest

from app import research

SOURCES = [{"id": "doc1", "title": "A", "url": "u1", "text": "Banks restricted services in 6 countries."},
           {"id": "doc2", "title": "B", "url": "u2", "text": "Rates rose."}]


class Research(unittest.TestCase):
    def test_check_drops_unknown_citations_and_hypotheses_and_flags_numbers(self):
        answer = {
            "summary": "Banks in 6 countries restricted services.",
            "narratives": [{"theme": "Cyber", "momentum": "emerging", "explanation": "In 6 countries [1].", "cites": [1]},
                           {"theme": "Ghost", "momentum": "fading", "explanation": "x", "cites": [9]}],
            "contradictions": [],
            "updates": [{"hypothesis_id": 99, "evidence": [], "confidence": "low", "suggested_status": "open"},
                        {"hypothesis_id": 1, "evidence": [{"direction": "for", "text": "Losses hit $40bn.", "cites": [1]}],
                         "confidence": "medium", "suggested_status": "supported"}],
            "new_hypotheses": [{"statement": "S", "categories": [], "test": "t", "data_needed": "d", "confidence": "low",
                                "evidence": [{"direction": "for", "text": "x", "cites": [5]}]}],
            "agenda": [],
        }
        clean, dropped, flagged = research.check(answer, SOURCES, [], {1})
        self.assertEqual([n["theme"] for n in clean["narratives"]], ["Cyber"])
        self.assertEqual([u["hypothesis_id"] for u in clean["updates"]], [1])
        self.assertEqual(clean["new_hypotheses"], [])
        self.assertTrue(any("40" in f for f in flagged))
        self.assertEqual(len(dropped), 4)  # ghost narrative, unknown hypothesis, bad evidence, empty new hypothesis


if __name__ == "__main__":
    unittest.main()
