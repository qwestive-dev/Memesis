import unittest
from unittest.mock import Mock
from memesis.mimbo import engine
from memesis.mimbo.audit import audit
from memesis.mimbo.genome import DEFAULT
from memesis.mimbo.model_backend import MimboModels
from memesis.types import WEIGHTS


class PanelTests(unittest.TestCase):
    def judge(self, name, favorite):
        backend = Mock()
        backend.model = name

        def reply(system, data, temp):
            if "slots" in data:
                return {"genomes": [DEFAULT.to_dict() for _ in data["slots"]]}
            return {"evaluations": [{"id": c["id"], "scores": dict.fromkeys(
                WEIGHTS, 8 if c["id"] == favorite else 5), "reason": "test ballot"}
                for c in data["candidates"]]}
        backend._call.side_effect = reply
        return backend

    def test_plurality_and_audit(self):
        creator = self.judge("a", "c1")
        models = MimboModels(creator, [self.judge("b", "c2"), self.judge("c", "c2")])
        state = engine.next_generation(engine.new_experiment(3, 5, "model", models.identity), models)
        gen = state["generations"][0]
        self.assertEqual(gen["evaluations"][gen["champion"]]["votes"], 2)
        self.assertEqual(audit(state), [])
        gen["evaluations"][gen["champion"]]["ballots"][0]["voted"] = True
        self.assertTrue(audit(state))
