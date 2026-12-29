import unittest

from memesis.mimbo.audit import audit
from memesis.mimbo.engine import new_experiment, next_generation
from memesis.mimbo.policy import Policy


class PolicyTests(unittest.TestCase):
    def test_adaptive_expanded_reproducible_and_distinct(self):
        initial = new_experiment(42, 8, policy=Policy("adaptive", "expanded"))
        state = initial
        for _ in range(30):
            state = next_generation(state)
            self.assertEqual(len(state["generations"][-1]["candidates"]), 8)
        self.assertEqual(audit(state), [])
        self.assertEqual(state["generations"][24]["search_decision"]["reason"], "periodic diversity reset")
        self.assertEqual(next_generation(initial), next_generation(initial))
        for generation in state["generations"]:
            self.assertEqual(len({repr(sorted(c["genome"].items())) for c in generation["candidates"]}), 8)

    def test_fresh_challenger_control(self):
        state = next_generation(next_generation(new_experiment(policy=Policy("fresh"))))
        second = state["generations"][-1]
        self.assertEqual(sum(c["origin"] == "fresh" for c in second["candidates"] if c["birth"] == 2), 7)
        self.assertEqual(audit(state), [])

    def test_tournament_stays_auditable(self):
        state = new_experiment(17, 5, policy=Policy("tournament"))
        for _ in range(8):
            state = next_generation(state)
        self.assertEqual(audit(state), [])
