import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from memesis.mimbo.engine import new_experiment, next_generation
from memesis.mimbo.matches import elo_update, run_matches


class MatchTests(unittest.TestCase):
    def test_elo_is_zero_sum(self):
        a, b = elo_update(1000, 1000, 1)
        self.assertEqual((a, b), (1016, 984))
        self.assertEqual(a + b, 2000)

    def test_round_robin_saves_each_decision(self):
        state = new_experiment()
        for _ in range(6):
            state = next_generation(state)
        judge = Mock()
        judge.model = "test-judge"
        judge._call.return_value = {"winner": "A", "reason": "test comparison"}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "matches.json"
            with self.assertRaises(ValueError):
                run_matches(state, 4, judge, 1, 5, path)
            judge._call.assert_not_called()
            result = run_matches(state, 4, judge, 1, 6, path)
            self.assertEqual(len(result["matches"]), 6)
            self.assertTrue(result["complete"])
            self.assertAlmostEqual(sum(result["ratings"].values()), 4000, places=3)
            for call in judge._call.call_args_list:
                self.assertEqual(set(call.args[1]), {"A", "B"})
                self.assertEqual(set(call.args[1]["A"]), {"ascii", "setup", "punchline"})

    def test_published_pairwise_ratings(self):
        import json
        from memesis.mimbo.matches import verify_round_robin
        root = Path(__file__).resolve().parents[1] / "examples/experiments/pairwise"
        batch = json.loads((root / "batch.json").read_text())
        result = json.loads((root / "judgments.json").read_text())
        self.assertEqual(verify_round_robin(batch, result), result["ratings"])
        result["matches"][0]["winner"] = "unknown"
        with self.assertRaises(ValueError):
            verify_round_robin(batch, result)
