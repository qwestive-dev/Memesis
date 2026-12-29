import json
import tempfile
from pathlib import Path
import unittest
from memesis.sweep import sweep
from memesis.state import load
from memesis.mimbo.audit import audit

class SweepTests(unittest.TestCase):
    def test_replicates_and_aggregate(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d)
            result=sweep([1,2,3],5,5,folder)
            self.assertEqual(len(result["runs"]),3)
            self.assertEqual(result["backend"],"heuristic")
            self.assertFalse(audit(load(folder/"seed-1.json")))
            self.assertTrue((folder/"summary.json").exists())
    def test_published_sweep(self):
        root = Path(__file__).resolve().parents[1]
        expected = json.loads((root / "examples/sweep/summary.json").read_text())
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(sweep([11, 22, 33, 44, 55], 100, 8, Path(d)), expected)

    def test_duplicate_seed(self):
        with tempfile.TemporaryDirectory() as d,self.assertRaises(ValueError):
            sweep([1,1],5,5,Path(d))
