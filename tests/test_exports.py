import csv
from pathlib import Path
import tempfile
import unittest
from memesis.csv_export import export_csv
from memesis.graph import export_graph
from memesis.state import new_state
from memesis.evolution import evolve
from caption_stub import CaptionStub

class ExportTests(unittest.TestCase):
    def test_csv_graph(self):
        s = new_state("model", "unit-test",42,5)
        for _ in range(2):
            s = evolve(s,CaptionStub())
        with tempfile.TemporaryDirectory() as d:
            f = Path(d)/"data.csv"
            export_csv(s,f)
            with f.open() as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows),10)
            self.assertEqual({r["backend"] for r in rows},{"model"})
            g = Path(d)/"graph.md"
            export_graph(s,g)
            self.assertIn("-->",g.read_text())
