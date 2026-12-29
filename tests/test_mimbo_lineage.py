import tempfile
import unittest
from pathlib import Path
from memesis.mimbo.engine import new_experiment, next_generation
from memesis.mimbo.lineage import ancestry, mutation_statistics, mermaid


class LineageTests(unittest.TestCase):
    def test_parent_closure_and_birth_counts(self):
        state = new_experiment(9)
        for _ in range(20):
            state = next_generation(state)
        stats = mutation_statistics(state)
        self.assertEqual(sum(stats["births_by_origin"].values()), 141)
        rows = ancestry(state)
        ids = {c["id"] for c in rows}
        self.assertTrue(all(set(c["parents"]) <= ids for c in rows))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "tree.md"
            mermaid(state, path)
            self.assertIn("graph TD", path.read_text())
        with self.assertRaises(ValueError):
            ancestry(state, "nonexistent")
