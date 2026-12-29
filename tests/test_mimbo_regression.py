import json
import unittest
from pathlib import Path

from memesis.mimbo.engine import new_experiment, next_generation


class SearchRegressionTest(unittest.TestCase):
    def test_published_champion_history_is_reproducible(self):
        root = Path(__file__).resolve().parents[1]
        expected = json.loads((root / "examples/mimbo/history.json").read_text())
        state = new_experiment(expected["seed"], expected["population"])

        # Pin the whole published run, not just its final score.
        for saved in expected["history"]:
            state = next_generation(state)
            round_ = state["generations"][-1]
            champion = round_["champion"]
            self.assertEqual(champion, saved["champion"])
            self.assertEqual(round_["evaluations"][champion]["score"], saved["fitness"])
            candidate = next(c for c in round_["candidates"] if c["id"] == champion)
            self.assertEqual(candidate["genome"], saved["genes"])
            self.assertEqual(candidate["ascii"], saved["ascii"])
