import json
import unittest
from pathlib import Path

from memesis.mimbo.memory import recall


class MemoryTests(unittest.TestCase):
    def test_actual_history_recalls_repeated_jokes_and_feedback(self):
        state = json.loads(Path("examples/live/run-52757724776-1.json").read_text())["checkpoint"]
        memory = recall(state["generations"])
        self.assertEqual(memory["rounds_observed"], 5)
        self.assertEqual(memory, recall(state["generations"]))
        self.assertLessEqual(len(memory["past_punchlines"]), 6)
        self.assertLessEqual(len(memory["higher_rated_examples"]), 2)
        self.assertLessEqual(len(memory["lower_rated_examples"]), 2)
        self.assertGreater(memory["higher_rated_examples"][0]["score"], memory["lower_rated_examples"][0]["score"])
        self.assertTrue(any(x["births"] > 1 for x in memory["past_punchlines"]))
        self.assertLess(len(json.dumps(memory)), 2500)

    def test_empty_memory_is_explicit(self):
        memory = recall([])
        self.assertEqual(memory["rounds_observed"], 0)
        self.assertEqual(memory["past_punchlines"], [])
        self.assertEqual(memory["higher_rated_examples"], [])
