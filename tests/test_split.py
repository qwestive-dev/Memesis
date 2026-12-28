import os
import unittest
from unittest.mock import patch
from memesis.split import configured_backend, SplitBackend
from memesis.cli import main
from memesis.model import NoRedirect

class SplitTests(unittest.TestCase):
    def test_judge_key_isolated(self):
        with patch.dict(os.environ, {"MEMESIS_MODEL":"creator","MEMESIS_API_KEY":"secret","MEMESIS_ENDPOINT":"https://example.com/v1",
                                     "MEMESIS_JUDGE_MODEL":"judge","MEMESIS_JUDGE_ENDPOINT":"https://other.example/v1"}, clear=True):
            backend=configured_backend()
        self.assertIsInstance(backend,SplitBackend)
        self.assertEqual(backend.creator.api_key,"secret")
        self.assertEqual(backend.evaluator.api_key,"")
        self.assertIn("judge:judge",backend.model)
    def test_budget_blocks_before_http(self):
        with patch("memesis.cli.configured_backend") as backend:
            self.assertEqual(main(["run","--backend","model","--generations","6","--max-model-calls","10"]),1)
            backend.assert_not_called()
    def test_no_redirect(self):
        self.assertIsNone(NoRedirect().redirect_request(None,None,302,"",{},"https://other.example"))
