import unittest
from unittest.mock import Mock
from memesis.mimbo.model_backend import MimboModels
from memesis.mimbo.engine import next_generation,new_experiment
from memesis.mimbo.genome import DEFAULT
from memesis.mimbo.audit import audit
from memesis.types import WEIGHTS

class MimboModelTests(unittest.TestCase):
    def test_blind_model_integration(self):
        backend=Mock()
        backend.model="test-model"
        def fake_call(system,data,temp):
            if "slots" in data:
                return {"genomes":[DEFAULT.to_dict() for s in data["slots"]]}
            candidates=data["candidates"]
            for c in candidates:
                self.assertEqual(set(c),{"id","ascii","setup","punchline"})
            return {"evaluations":[{"id":c["id"],"scores":dict.fromkeys(WEIGHTS,5),"reason":"test double"} for c in candidates]}
        backend._call.side_effect=fake_call
        models=MimboModels(backend)
        state=next_generation(new_experiment(3,5,"model",models.identity),models)
        self.assertEqual(backend._call.call_count,2)
        self.assertEqual(len(state["generations"][0]["evaluations"]),5)
        self.assertEqual(audit(state), [])
        entry = state["generations"][0]["evaluations"][state["generations"][0]["champion"]]
        entry["components"]["humor"] = 4
        self.assertIn("total does not match", audit(state)[0])
    def test_bad_generation(self):
        backend=Mock()
        backend.model="test-model"
        backend._call.return_value={"genomes":[]}
        with self.assertRaises(ValueError):
            next_generation(new_experiment(3,5,"model","test-model"),MimboModels(backend))
