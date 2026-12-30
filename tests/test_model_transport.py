import json
import io
from urllib.error import HTTPError
import unittest
from unittest.mock import MagicMock, patch
from memesis.model import ModelBackend, RequestBudget, http_failure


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

    def test_diagnostic_does_not_echo_secret_or_private_error_body(self):
        raw = b'{"error":{"message":"model permissions denied for private-email@example.com and gsk_example_secret"}}'
        err = HTTPError("https://api.groq.com/openai/v1/chat/completions", 403, "", {}, io.BytesIO(raw))
        result = http_failure(err)
        self.assertIn("model or project permission", result)
        self.assertNotIn("private-email", result)
        self.assertNotIn("gsk_", result)

    def test_gateway_diagnostic(self):
        err = HTTPError("https://api.groq.com", 403, "", {}, io.BytesIO(b"<html>Access denied</html>"))
        self.assertIn("HTML/gateway", http_failure(err))

    def test_response_bound(self):
        model = ModelBackend("http://localhost:11434/v1/chat/completions", "example")
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b"a" * 2_000_001
        with patch("memesis.model.build_opener") as opener:
            opener.return_value.open.return_value = response
            with self.assertRaises(ValueError):
                model._call("test", {}, .1)
        self.assertEqual(model.usage["requests"], 1)


    def test_rate_limited_request_recovers_without_extra_logical_response(self):
        model = ModelBackend("https://api.groq.com/openai/v1/chat/completions", "example")
        model.transport_budget = RequestBudget(2, interval=0)
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b'{"choices":[{"message":{"content":"{}"}}]}'
        error = HTTPError(model.endpoint, 429, "", {"Retry-After": "2"}, io.BytesIO(b"{}"))
        with patch("memesis.model.build_opener") as opener, patch("memesis.model.time.sleep") as sleep:
            opener.return_value.open.side_effect = [error, response]
            self.assertEqual(model._call("test", {}, .1), {})
            sleep.assert_called_once_with(2)
        self.assertEqual(model.transport_budget.attempts, 2)
        self.assertEqual(model.transport_budget.rate_limits, 1)
        self.assertEqual(model.usage["requests"], 1)

    def test_long_rate_limit_wait_does_not_retry(self):
        model = ModelBackend("https://api.groq.com/openai/v1/chat/completions", "example")
        model.transport_budget = RequestBudget(3, interval=0)
        error = HTTPError(model.endpoint, 429, "", {"Retry-After": "3600"}, io.BytesIO(b"{}"))
        with patch("memesis.model.build_opener") as opener, patch("memesis.model.time.sleep") as sleep:
            opener.return_value.open.side_effect = error
            with self.assertRaisesRegex(RuntimeError, "HTTP 429"):
                model._call("test", {}, .1)
            sleep.assert_not_called()
        self.assertEqual(model.transport_budget.attempts, 1)

    def test_pacing_is_per_model_and_budget_is_shared(self):
        budget = RequestBudget(3, interval=65)
        with patch("memesis.model.time.monotonic", side_effect=[0, 1, 2, 65]), patch("memesis.model.time.sleep") as sleep:
            budget.before("creator")
            budget.before("judge")
            budget.before("creator")
            sleep.assert_called_once_with(63)
        with self.assertRaisesRegex(RuntimeError, "budget exhausted"):
            budget.before("judge")
