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
            for name in ("index.html", "lab.css", "evolution.js", "live.js", "model-trials.js", "habitat.js", "habitat.css", "mimbo-mark.svg", "archive-sync.js", "lab.js", "mission.js", "mission.css", "publications.json", ".nojekyll"):
                self.assertTrue((out / name).is_file())

    def test_model_archive_preserves_partial_status_and_ranking(self):
        with tempfile.TemporaryDirectory() as tmp:
            trials = build(Path(tmp))["model_trials"]
            first = next(row for row in trials if row["run_id"] == "52637686405")
            self.assertEqual(first["status"], "incomplete")
            self.assertEqual(first["planned_generations"], 2)
            self.assertEqual(len(first["rounds"]), 1)
            row = first["rounds"][0]
            self.assertEqual(row["champion"], "mimbo-00001-01")
            self.assertEqual(len(row["candidates"]), 6)
            self.assertEqual(row["candidates"][0]["score"], 67)
            self.assertEqual(row["candidates"][0]["components"]["clarity"], 9)
            self.assertNotIn("calls", first)
            self.assertNotIn("replay verified", first["verification"])

    def test_first_complete_trial_is_replayed_and_projected(self):
        with tempfile.TemporaryDirectory() as tmp:
            trial = next(t for t in build(Path(tmp))["model_trials"] if t["run_id"] == "52644148009")
        self.assertEqual(trial["verification"], "replay verified")
        self.assertEqual(trial["response_count"], 4)
        first, second = trial["rounds"]
        self.assertEqual(first["candidates"][0]["score"], 64)
        self.assertEqual(second["candidates"][0]["score"], 66)
        self.assertEqual(second["candidates"][0]["parents"], [first["champion"]])

    def test_rate_limited_trial_is_labeled_incomplete(self):
        with tempfile.TemporaryDirectory() as tmp:
            trial = next(t for t in build(Path(tmp))["model_trials"] if t["run_id"] == "52644629411")
        self.assertEqual(trial["status"], "incomplete")
        self.assertEqual(trial["planned_generations"], 5)
        self.assertEqual(trial["response_count"], 6)
        self.assertEqual([r["candidates"][0]["score"] for r in trial["rounds"]], [59.5, 62, 68])
        self.assertEqual(len(trial["rounds"][-1]["candidates"][0]["parents"]), 2)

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
            self.assertIn('id="habitat"', page)
            self.assertIn('id="arena"', page)
            self.assertIn('id="hab-trial"', page)
            self.assertEqual(len(build(out)["browser_genes"]["persona"]), 5)
