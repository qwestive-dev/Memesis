import tempfile
from pathlib import Path
import unittest
from caption_stub import CaptionStub
from memesis.evolution import evolve
from memesis.state import new_state
from memesis.report import summary, lineage, export

class ReportTests(unittest.TestCase):
    def test_exports_are_labeled(self):
        state = evolve(new_state("model", "unit-test",4,5),CaptionStub())
        self.assertIn("MODEL", summary(state))
        self.assertIn("MODEL", lineage(state))
        with tempfile.TemporaryDirectory() as d:
            f = Path(d)/"champion.md"
            export(state,f)
            self.assertIn("AI estimates", f.read_text())
    def test_empty_report(self):
        with self.assertRaises(ValueError):
            summary(new_state("model", "unit-test",4,5))
