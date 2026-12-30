import json
import unittest
from pathlib import Path

from memesis.mimbo.personality import character_card, profile


class PersonalityTests(unittest.TestCase):
    def test_verified_archive_profile(self):
        state = json.loads(Path("examples/live/run-52770158106-1.json").read_text())["checkpoint"]
        history = state["generations"]
        result = profile(history)
        self.assertEqual(result["rounds_observed"], 7)
        self.assertEqual(result["current_persona"], "anxious")
        self.assertEqual(result["current_streak"], 5)
        self.assertEqual(result["traits"]["anxious"]["champion_rounds"], 5)
        self.assertEqual(result["dominant_persona"], "anxious")
        self.assertEqual(sum(x["births"] for x in result["traits"].values()), 35)
        self.assertEqual(profile(history), result)
        card = character_card(history)
        self.assertEqual(card["latest_champion"]["id"], history[-1]["champion"])
        self.assertEqual(card["personality"], result)
        self.assertIn("Draft only", card["account_rules"][-1])

    def test_empty_and_tied_profiles(self):
        self.assertIsNone(profile([])["dominant_persona"])
        self.assertEqual(profile([])["current_streak"], 0)
        a = {"id": "a", "genome": {"persona": "curious"}}
        b = {"id": "b", "genome": {"persona": "sleepy"}}
        g = {"candidates": [a,b], "evaluations": {"a": {"score": 90}, "b": {"score": 70}}}
        summary = profile([{**g, "champion": "a"}, {**g, "champion": "b"}])
        self.assertIsNone(summary["dominant_persona"])
        self.assertEqual(summary["traits"]["curious"]["births"], 1)
        self.assertEqual(summary["current_streak"], 1)
        self.assertEqual(summary["traits"]["curious"]["mean_first_rating"], 90)
