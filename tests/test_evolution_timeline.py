import copy
import json
import unittest
from pathlib import Path

from scripts.evolution_timeline import markdown, timeline


class EvolutionTimelineTests(unittest.TestCase):
    def setUp(self):
        self.record = json.loads(Path("examples/live/run-52770158106-1.json").read_text())

    def test_verified_timeline_snapshot(self):
        data = timeline(self.record)
        rows = data["generations"]
        self.assertEqual(len(rows), 7)
        self.assertIn("persona changed", rows[2]["events"])
        self.assertEqual(rows[3]["events"], ["champion retained"])
        self.assertEqual(rows[5]["model_rating"], 70)
        self.assertIn("memory activated", rows[5]["events"])
        self.assertIn("champion retained", rows[-1]["events"])
        self.assertEqual(markdown(data), Path("examples/live/timeline.md").read_text())

    def test_modified_source_rejected(self):
        bad = copy.deepcopy(self.record)
        bad["content_sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            timeline(bad)
