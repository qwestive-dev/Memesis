import tempfile
import unittest
from pathlib import Path
from memesis.mimbo.benchmark import run_benchmark


class BenchmarkTests(unittest.TestCase):
    def test_matched_conditions(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = run_benchmark([11, 22], 5, 6, Path(tmp))
            self.assertEqual(len(result["rows"]), 8)
            self.assertEqual(len(result["summary"]), 4)
            self.assertTrue(all(r["candidates_created"] == 26 for r in result["rows"]))
            self.assertTrue(all(0 <= r["fixed_reference_fitness"] <= 100 for r in result["rows"]))
