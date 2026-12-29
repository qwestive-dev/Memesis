import unittest
from unittest.mock import Mock

from memesis.mimbo.genome import DEFAULT, TRAITS, PERSONAS
from memesis.mimbo.model_backend import MimboModels
from memesis.mimbo_schema import structured_output
from memesis.model import ModelBackend
from memesis.types import WEIGHTS


class StructuredMimboTests(unittest.TestCase):
    def test_creator_exact_slots(self):
        data = {"allowed_traits": {**TRAITS, "persona": PERSONAS}, "slots": [{}, {}, {}]}
        adapter = ModelBackend("https://api.groq.com/openai/v1/chat/completions", "openai/gpt-oss-20b")
        body = adapter.request_body("Return JSON", data, .9)
        schema = body["response_format"]["json_schema"]
        self.assertTrue(schema["strict"])
        slots = schema["schema"]["properties"]["genomes"]
        self.assertEqual(slots["required"], ["slot_1", "slot_2", "slot_3"])
        self.assertFalse(slots["additionalProperties"])
        self.assertIn("persona", slots["properties"]["slot_1"]["required"])
        self.assertIn("slot_3", body["messages"][0]["content"])

    def test_keyed_responses_are_reordered_and_validated(self):
        backend = Mock()
        backend.model = "test"
        a = {**DEFAULT.to_dict(), "persona": "curious"}
        b = {**a, "persona": "deadpan"}
        backend._call.return_value = {"genomes": {"slot_2": b, "slot_1": a}}
        models = MimboModels(backend, gene_pool="expanded")
        self.assertEqual([g.persona for g in models.generate([{}, {}])], ["curious", "deadpan"])
        backend._call.return_value = {"genomes": {"slot_2": b}}
        with self.assertRaisesRegex(ValueError, "missing or unknown"):
            models.generate([{}, {}])

    def test_exact_judgment_ids(self):
        batch = [{"id": "c1", "ascii": "robot"}, {"id": "c2", "ascii": "robot"}]
        output, _ = structured_output({"candidates": batch})
        self.assertEqual(output["json_schema"]["schema"]["properties"]["evaluations"]["required"], ["c1", "c2"])
        backend = Mock()
        backend.model = "test"
        result = {"scores": dict.fromkeys(WEIGHTS, 7), "reason": "test only"}
        backend._call.return_value = {"evaluations": {"c2": result, "c1": result}}
        scores = MimboModels(backend).judge(batch)
        self.assertEqual(set(scores), {"c1", "c2"})
        self.assertEqual(scores["c1"]["score"], 70)
        backend._call.return_value = {"evaluations": {"c1": result}}
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            MimboModels(backend).judge(batch)
