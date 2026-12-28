import tempfile
from pathlib import Path
import unittest
from memesis.demo import DemoBackend
from memesis.evolution import evolve
from memesis.state import new_state
from memesis.report import summary, lineage, export

class ReportTests(unittest.TestCase):
    def test_exports_are_labeled(self):
        state = evolve(new_state("demo",None,4,5),DemoBackend())
        self.assertIn("DEMO", summary(state))
        self.assertIn("DEMO", lineage(state))
        with tempfile.TemporaryDirectory() as d:
            f = Path(d)/"champion.md"
            export(state,f)
            self.assertIn("synthetic scores", f.read_text())
    def test_empty_report(self):
        with self.assertRaises(ValueError):
            summary(new_state("demo",None,4,5))
