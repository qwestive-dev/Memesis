import json
import unittest
from unittest.mock import Mock
from memesis.model import ModelBackend
from memesis.mimbo.reflection import experiment, _reviews

def review(key, score, approved=True):
    return {"id": key, "humor": score, "originality": score, "clarity": score,
            "approved": approved, "advice": "novelty"}

class ReflectionTests(unittest.TestCase):
    def setUp(self):
        self.creator = ModelBackend("https://api.groq.com/openai/v1/chat/completions", "openai/gpt-oss-20b", "test-secret")
        self.judge = ModelBackend(self.creator.endpoint, "openai/gpt-oss-120b", "test-secret")
        self.context = {"source_digest": "0"*64, "generations": 1}
        self.drafts = ["my battery needs a vacation", "the server is afraid of meetings", "my keyboard has a secret hobby"]
        self.revision = "the server schedules a meeting to avoid another meeting"
        self.creator._call = Mock(side_effect=[{"drafts": self.drafts}, {"draft": self.revision}])
        def judge(prompt, data, temp):
            return {"reviews": [review(j["id"], 9 if j["text"] == self.revision else 7 if j["text"] == self.drafts[1] else 4)
                                for j in data["jokes"]]}
        self.judge._call = Mock(side_effect=judge)

    def run_trial(self):
        return experiment(self.creator, self.judge, self.context, "computing", interval=0)

    def test_success_blind_scores_and_no_text(self):
        r = self.run_trial()
        self.assertEqual(r["selected_initial_id"], "B")
        self.assertEqual(r["revision_delta"], 2)
        self.assertTrue(r["revision_accepted"])
        self.assertEqual(self.creator._call.call_count, 2)
        self.assertEqual(self.judge._call.call_count, 2)
        self.assertIs(self.creator.transport_budget, self.judge.transport_budget)
        self.assertEqual(self.creator.transport_budget.limit, 4)
        for t in [*self.drafts, self.revision, "test-secret"]:
            self.assertNotIn(t, json.dumps(r))
        self.assertTrue(all(set(x) == {"id", "text"} for x in self.judge._call.call_args.args[1]["jokes"]))

    def test_rejected_candidates_stop_before_revision(self):
        self.judge._call = Mock(return_value={"reviews": [review(k, 5, False) for k in "ABC"]})
        with self.assertRaises(ValueError):
            self.run_trial()
        self.assertEqual(self.creator._call.call_count, 1)

    def test_duplicate_revision_stops(self):
        self.creator._call = Mock(side_effect=[{"drafts": self.drafts}, {"draft": self.drafts[0]}])
        with self.assertRaises(ValueError):
            self.run_trial()

    def test_bad_score_and_duplicate_id(self):
        for rows in [[review("A", float("nan"))], [review("A", 8), review("A", 8)]]:
            with self.assertRaises(ValueError):
                _reviews({"reviews": rows}, ["A"])

    def test_credentials_rejected(self):
        self.creator._call = Mock(return_value={"drafts": ["test-secret in output", *self.drafts[1:]]})
        with self.assertRaises(ValueError):
            self.run_trial()
        self.judge._call.assert_not_called()

    def test_oversize_input_stops(self):
        self.context["large"] = "x"*20000
        with self.assertRaises(ValueError):
            self.run_trial()
        self.creator._call.assert_not_called()
