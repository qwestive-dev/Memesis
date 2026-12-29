import json
import tempfile
import unittest
from pathlib import Path

from scripts.build_site import ROOT, build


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
            self.assertEqual(json.loads((out / "records.json").read_text()), data)
            for name in ("index.html", "lab.css", "evolution.js", "live.js", "lab.js", ".nojekyll"):
                self.assertTrue((out / name).is_file())

    def test_committed_static_payload_and_public_copy(self):
        committed = ROOT / "site"
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            build(out)
            self.assertEqual((out / "records.json").read_bytes(), (committed / "records.json").read_bytes())
            for filename in ("index.html", "lab.js", "lab.css"):
                self.assertNotIn("github", (out / filename).read_text().casefold())
            page = (out / "index.html").read_text()
            self.assertIn("4rHDzksmiLC7Lr9T1uxim9bmFHz7d5Y4wNMWe67zpump", page)
            self.assertIn('id="archive-search"', page)
            self.assertIn('id="dna-dialog"', page)
            self.assertIn('id="live-lab"', page)
            self.assertEqual(len(build(out)["browser_genes"]["persona"]), 5)
