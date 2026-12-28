import unittest
from unittest.mock import patch
from memesis.model import ModelBackend
from memesis.types import WEIGHTS

class ModelTests(unittest.TestCase):
    def setUp(self):
        self.model = ModelBackend("http://localhost:11434/v1/chat/completions", "test")
    def test_http_rejects_nonlocal(self):
        with self.assertRaises(ValueError):
            ModelBackend("http://example.com/v1", "test")
    def test_generator_adapter(self):
        raw = {"candidates":[{"caption":"x", "premise":"y", "format":"z"}]}
        with patch.object(self.model,"_call",return_value=raw):
            self.assertEqual(self.model.generate([{"kind":"seed"}],1), raw["candidates"])
    def test_judge_requires_all_ids(self):
        batch = [{"id":"1","content":{}},{"id":"2","content":{}}]
        e = {"id":"1","scores":dict.fromkeys(WEIGHTS,5),"reason":"ok"}
        with patch.object(self.model,"_call",return_value={"evaluations":[e,e]}):
            with self.assertRaises(ValueError):
                self.model.judge(batch,1)
        with patch.object(self.model,"_call",return_value={"evaluations":[e,{**e,"id":"2"}]}):
            self.assertEqual(set(self.model.judge(batch,1)),{"1","2"})
