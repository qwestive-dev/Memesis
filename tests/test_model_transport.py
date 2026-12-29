import json
import unittest
from unittest.mock import MagicMock, patch
from memesis.model import ModelBackend


class TransportTests(unittest.TestCase):
    def test_records_actual_reported_usage(self):
        model = ModelBackend("http://127.0.0.1:11434/v1/chat/completions", "example")
        response = MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps({
            "choices": [{"message": {"content": '{"ok":true}'}}],
            "usage": {"prompt_tokens": 20, "completion_tokens": 7},
        }).encode()
        with patch("memesis.model.build_opener") as opener:
            opener.return_value.open.return_value = response
            self.assertEqual(model._call("test", {}, .1), {"ok": True})
        self.assertEqual(model.usage, {"requests": 1, "responses_with_usage": 1,
                                      "prompt_tokens": 20, "completion_tokens": 7})

    def test_response_bound(self):
        model = ModelBackend("http://localhost:11434/v1/chat/completions", "example")
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b"a" * 2_000_001
        with patch("memesis.model.build_opener") as opener:
            opener.return_value.open.return_value = response
            with self.assertRaises(ValueError):
                model._call("test", {}, .1)
        self.assertEqual(model.usage["requests"], 1)
