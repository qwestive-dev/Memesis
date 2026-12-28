import tempfile
from pathlib import Path
import unittest
from memesis.sweep import sweep
from memesis.state import load
from memesis.audit import audit

class SweepTests(unittest.TestCase):
    def test_replicates_and_aggregate(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d)
            result=sweep([1,2,3],5,5,folder)
            self.assertEqual(len(result["runs"]),3)
            self.assertEqual(result["backend"],"demo")
            self.assertFalse(audit(load(folder/"seed-1.json")))
            self.assertTrue((folder/"summary.json").exists())
    def test_duplicate_seed(self):
        with tempfile.TemporaryDirectory() as d,self.assertRaises(ValueError):
            sweep([1,1],5,5,Path(d))
