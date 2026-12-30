import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import autonomous


class AutonomousTests(unittest.TestCase):
    def setUp(self):
        original = Path("examples/live") / f"run-{autonomous.ROOT}.json"
        self.record = json.loads(original.read_text())
        # Isolate the anchor so future real scheduled batches do not change
        # these assertions.
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / original.name).write_text(original.read_text())

    def test_existing_verified_root_selected(self):
        root, count = autonomous.plan(self.root)
        self.assertEqual(root, autonomous.ROOT)
        self.assertEqual(count, 2)

    def test_root_id_rejects_path_traversal(self):
        with self.assertRaisesRegex(ValueError, "Invalid"):
            autonomous.plan(self.root, "../bad")

    def test_cap_shrinks_final_batch_and_then_stops(self):
        with patch.object(autonomous, "CAP", 3):
            self.assertEqual(autonomous.plan(self.root)[1], 1)
        with patch.object(autonomous, "CAP", 2):
            self.assertEqual(autonomous.plan(self.root)[1], 0)

    def test_exact_prefix_required_and_matching_extension_verified(self):
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder)
            (directory / f"run-{autonomous.ROOT}.json").write_text(json.dumps(self.record))
            extension = copy.deepcopy(self.record)
            # Deliberately invalid fake extension: even if its prefix matches,
            # it must not pass the actual ledger verifier.
            extension["checkpoint"]["generations"].append(copy.deepcopy(extension["checkpoint"]["generations"][-1]))
            (directory / "run-999-1.json").write_text(json.dumps(extension))
            with self.assertRaises(ValueError):
                autonomous.plan(directory)
            # An unrelated longer trial must not be selected at all.
            extension["checkpoint"]["seed"] += 1
            (directory / "run-999-1.json").write_text(json.dumps(extension))
            self.assertEqual(autonomous.plan(directory), (autonomous.ROOT, 2))
