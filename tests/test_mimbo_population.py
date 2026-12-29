import unittest

from memesis.mimbo.engine import new_experiment, next_generation
from memesis.mimbo.report import population_report


class PopulationReportTests(unittest.TestCase):
    def test_ranked_competitors(self):
        state = next_generation(next_generation(new_experiment()))
        text = population_report(state, 1)
        first = state["generations"][0]
        self.assertIn("GEN 00001", text)
        self.assertEqual(text.count("CHAMPION"), 1)
        positions = [text.index(key) for key in first["ranking"]]
        self.assertEqual(positions, sorted(positions))
        self.assertIn("Measured textual novelty", text)
