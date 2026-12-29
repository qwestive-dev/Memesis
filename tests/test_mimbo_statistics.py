import unittest

from memesis.mimbo.engine import new_experiment, next_generation
from memesis.mimbo.statistics import summarize


class StatisticsTests(unittest.TestCase):
    def test_empty_run(self):
        stats = summarize(new_experiment())
        self.assertEqual(stats["candidates_created"], 0)
        self.assertEqual(stats["current_streak"], 0)
        self.assertIsNone(stats["mean_champion_fitness"])

    def test_counts_incumbent_once(self):
        state = new_experiment(seed=99, population=8)
        for _ in range(10):
            state = next_generation(state)
        stats = summarize(state)
        self.assertEqual(stats["generations"], 10)
        self.assertEqual(stats["candidates_created"], 71)
        self.assertLessEqual(stats["distinct_phenotypes"], 71)
        self.assertEqual(stats["latest_champion_fitness"],
                         state["generations"][-1]["evaluations"][state["generations"][-1]["champion"]]["score"])
        self.assertGreaterEqual(stats["current_streak"], 1)
