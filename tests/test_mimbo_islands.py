import tempfile
import unittest
from pathlib import Path
from memesis.mimbo.islands import run_islands, audit_migrations
from memesis.state import load


class IslandTests(unittest.TestCase):
    def test_migration_replays_from_prior_island(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            result = run_islands(9, 3, 12, 6, 4, out)
            self.assertGreater(sum(row["migrations"] for row in result["rows"]), 0)
            states = [load(out / f"island-{i}.json") for i in range(3)]
            self.assertEqual(audit_migrations(states), [])
            for state in states:
                for generation in state["generations"]:
                    for candidate in generation["candidates"]:
                        if "migration" in candidate:
                            candidate["migration"]["source_island"] = 99
                            self.assertTrue(audit_migrations(states))
                            return
            self.fail("Expected a migration record")
