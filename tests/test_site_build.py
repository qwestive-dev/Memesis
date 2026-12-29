import json
import tempfile
import unittest
from pathlib import Path

from scripts.build_site import build


class SiteBuildTests(unittest.TestCase):
    def test_static_bundle_matches_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            data = build(out)
            self.assertEqual(len(data["history"]), 100)
            self.assertEqual(data["history"][0]["generation"], 1)
            self.assertEqual(data["history"][-1]["generation"], 100)
            self.assertEqual(data["statistics"]["candidates"], 701)
            self.assertEqual(len(data["worlds"]), 3)
            self.assertTrue(all(len(row["genome_id"]) == 64 for row in data["history"]))
            self.assertEqual(json.loads((out / "data.json").read_text()), data)
            for name in ("index.html", "style.css", "app.js", ".nojekyll"):
                self.assertTrue((out / name).is_file())
