import unittest
from memesis.types import Meme, Evaluation, WEIGHTS

class TypesTests(unittest.TestCase):
    def test_weighted_total(self):
        self.assertEqual(Evaluation({k: 5 for k in WEIGHTS}, "ok").total, 5)
        self.assertEqual(Evaluation({k: 10 if k=="humor" else 0 for k in WEIGHTS}, "ok").total, 4)
    def test_invalid_judge_values(self):
        for bad in (True, float("nan"), -1, 11, "8"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                Evaluation.parse({"scores": {**dict.fromkeys(WEIGHTS, 5), "humor": bad}, "reason": "ok"})
    def test_meme_roundtrip_and_content_boundary(self):
        m = Meme("x", 2, "caption", "premise", "format", ("parent",), "mutation")
        self.assertEqual(Meme.from_dict(m.to_dict()), m)
        self.assertEqual(set(m.public()), {"caption", "premise", "format"})
