import json
from pathlib import Path
import unittest

from memesis.mimbo.review import audit_review


class ReviewTest(unittest.TestCase):
    def test_recorded_review(self):
        root = Path(__file__).resolve().parents[1] / "examples/mimbo"
        folder = root / "review"
        archive = json.loads((root / "history.json").read_text())
        batch = (folder / "batch.json").read_bytes()
        review = json.loads((folder / "assessments.json").read_text())
        expected = json.loads((folder / "summary.json").read_text())
        self.assertEqual(audit_review(archive, batch, review), expected)
        review["assessments"][0]["total"] += 1
        with self.assertRaises(ValueError):
            audit_review(archive, batch, review)
