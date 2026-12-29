import tempfile
import unittest
from pathlib import Path

from memesis.mimbo.islands import evolve_islands, island_rows
from memesis.mimbo.migration_study import compare_migration
from memesis.state import load


class MigrationStudyTests(unittest.TestCase):
    def test_control_matches_until_first_migration(self):
        control = evolve_islands(31, 3, 6, 5, None)
        migrating = evolve_islands(31, 3, 6, 5, 3)
        for left, right in zip(control, migrating):
            self.assertEqual(left["generations"][:3], right["generations"][:3])
        self.assertTrue(all(r["migrations"] == 0 for r in island_rows(control)))
        self.assertGreater(sum(r["migrations"] for r in island_rows(migrating)), 0)

    def test_paired_rows_and_checkpoints(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            result = compare_migration([11, 21], 2, 6, 4, 2, out)
            self.assertEqual(len(result["rows"]), 4)
            self.assertEqual(len(result["groups"]), 2)
            self.assertEqual(sum(result["summary"][key] for key in
                                 ("positive_groups", "negative_groups", "tied_groups")), 2)
            for row in result["rows"]:
                control, migration = row["control"], row["migration"]
                self.assertEqual(control["seed"], migration["seed"])
                self.assertEqual(control["candidates_created"], migration["candidates_created"])
                self.assertEqual(control["migrations"], 0)
                self.assertAlmostEqual(row["reference_delta"],
                                       migration["fixed_reference_fitness"] -
                                       control["fixed_reference_fitness"], places=4)
                for arm in ("control", "migration"):
                    state = load(out / str(row["group_seed"]) / arm / f"island-{row['island']}.json")
                    self.assertEqual(len(state["generations"]), 6)

    def test_reject_overlapping_seed_groups_and_no_migration(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            with self.assertRaises(ValueError):
                compare_migration([11, 12], 2, 6, 4, 2, out)
            with self.assertRaises(ValueError):
                compare_migration([11], 2, 6, 4, 6, out)
