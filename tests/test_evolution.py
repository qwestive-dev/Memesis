import unittest
from memesis.state import new_state
from caption_stub import CaptionStub
from memesis.evolution import evolve
from memesis.audit import audit

class EvolutionTests(unittest.TestCase):
    def test_twenty_generations(self):
        initial = new_state("model", "unit-test", 42, 5)
        s = initial
        for i in range(20):
            s = evolve(s, CaptionStub())
            g = s["generations"][-1]
            self.assertEqual(g["number"], i+1)
            self.assertEqual(len(g["memes"]), 5)
            self.assertEqual(len(g["evaluations"]), 5)
            if i:
                self.assertIn(g["previous_champion"], [m["id"] for m in g["memes"]])
                self.assertTrue(any(m["origin"]=="fresh" for m in g["memes"]))
        self.assertEqual(sum(g["new_candidates"] for g in s["generations"]), 81)
        self.assertEqual(audit(s), [])
        self.assertEqual(initial["generations"], [])
    def test_reproducibility(self):
        a = new_state("model", "unit-test", 7, 3)
        self.assertEqual(evolve(a, CaptionStub()), evolve(a, CaptionStub()))
    def test_bad_judge_does_not_mutate_state(self):
        class Bad(CaptionStub):
            def judge(self, candidates, seed):
                return {}
        state = new_state("model", "unit-test", 42, 5)
        with self.assertRaises(ValueError):
            evolve(state, Bad())
        self.assertEqual(state["generations"], [])
