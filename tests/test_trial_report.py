import copy
import json
import unittest
from pathlib import Path

from scripts.trial_report import analyze, caption_key, load, punchline_key, render, usage_summary

DIRECTORY = Path("examples/live")


class TrialReportTests(unittest.TestCase):
    def test_latest_seed_100_findings_match_recorded_candidates(self):
        record = json.loads((DIRECTORY / "run-52667472897-1.json").read_text())
        report = analyze(record)
        first, second = report["rounds"]
        self.assertEqual(first["unique_captions"], 6)
        self.assertEqual(second["unique_captions"], 2)
        self.assertEqual(second["new_distinct_captions"], 0)
        self.assertEqual(second["unique_punchlines"], 2)
        self.assertEqual(second["new_distinct_punchlines"], 0)
        self.assertEqual(second["recycled_punchline_births"], 5)
        self.assertEqual(second["parent_caption_copies"], 4)
        self.assertEqual(second["inherited_candidates"], 4)
        self.assertEqual(second["retained_score_mean_abs_change"], 18.5)
        self.assertEqual(second["champion_origin"], "fresh")
        total = sum(report[role][field] for role in ("creator", "judge")
                    for field in ("prompt", "completion"))
        self.assertEqual(total, 8310)

    def test_same_punchline_with_different_setup_and_punctuation(self):
        first = {"genome": {"setup": "First setup", "punchline": "Ｈello, WORLD!"}}
        second = {"genome": {"setup": "Another setup", "punchline": "hello world"}}
        self.assertNotEqual(caption_key(first), caption_key(second))
        self.assertEqual(punchline_key(first), punchline_key(second))
        self.assertNotEqual(punchline_key(first), punchline_key(
            {"genome": {"punchline": "world hello"}}))

    def test_missing_usage_is_explicit(self):
        u = usage_summary([{"usage": None}, {"usage": {"prompt_tokens": 3, "completion_tokens": 5}}])
        self.assertEqual(u, {"responses": 2, "reported": 1, "prompt": 3, "completion": 5})

    def test_caption_normalization(self):
        a = {"genome": {"setup": "  MIMBO  tests ", "punchline": "Ａ"}}
        b = {"genome": {"setup": "mimbo tests", "punchline": "a"}}
        self.assertEqual(caption_key(a), caption_key(b))

    def test_altered_and_incomplete_ledger_are_not_reported(self):
        record = json.loads((DIRECTORY / "run-52667472897-1.json").read_text())
        altered = copy.deepcopy(record)
        altered["checkpoint"]["generations"][0]["evaluations"][altered["checkpoint"]["generations"][0]["champion"]]["score"] = 100
        with self.assertRaises(ValueError):
            analyze(altered)
        record["status"] = "incomplete"
        with self.assertRaises(ValueError):
            analyze(record)

    def test_committed_report_matches_verified_archive(self):
        self.assertEqual(render(load(DIRECTORY)), (DIRECTORY / "diagnostics.md").read_text())
