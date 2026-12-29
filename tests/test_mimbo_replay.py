import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from memesis.cli import main
from memesis.mimbo.engine import new_experiment, next_generation
from memesis.mimbo.policy import Policy
from memesis.mimbo.replay import verify_replay
from memesis.state import save


class ReplayTests(unittest.TestCase):
    def checkpoint(self, policy=None):
        state = new_experiment(seed=71, policy=policy)
        for _ in range(8):
            state = next_generation(state)
        return state

    def test_classic_and_adaptive_runs(self):
        for policy in (None, Policy("adaptive", "expanded")):
            with self.subTest(policy=policy):
                self.assertEqual(verify_replay(self.checkpoint(policy)), 8)

    def test_modified_seed(self):
        state = self.checkpoint()
        state["seed"] += 1
        with self.assertRaisesRegex(ValueError, "generation 1"):
            verify_replay(state)

    def test_modified_search_decision(self):
        state = self.checkpoint(Policy("adaptive", "expanded"))
        state["generations"][3]["search_decision"]["reason"] = "edited"
        with self.assertRaisesRegex(ValueError, "generation 4: search_decision"):
            verify_replay(state)

    def test_non_replayable_checkpoints(self):
        state = self.checkpoint()
        state["backend"] = "model"
        with self.assertRaisesRegex(ValueError, "local Mimbo"):
            verify_replay(state)
        state = self.checkpoint()
        state["generations"][2]["candidates"][-1]["migration"] = {"source_island": 2}
        with self.assertRaisesRegex(ValueError, "migrated"):
            verify_replay(state)
        with self.assertRaisesRegex(ValueError, "completed generation"):
            verify_replay(new_experiment())

    def test_malformed_checkpoint(self):
        state = self.checkpoint()
        del state["generations"][0]["candidates"]
        with self.assertRaisesRegex(ValueError, "Invalid Mimbo checkpoint"):
            verify_replay(state)

    def test_cli_and_read_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "state.json"
            save(path, self.checkpoint())
            original = path.read_bytes()
            with contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(main(["mimbo-replay", "--state", str(path)]), 0)
            self.assertIn("8 generations match exactly", output.getvalue())
            self.assertEqual(path.read_bytes(), original)
