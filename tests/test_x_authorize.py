import base64
import hashlib
import unittest
from urllib.parse import parse_qs, urlsplit
from scripts.x_authorize import make_authorization, callback_code, REDIRECT, SCOPES


class XAuthorizationTests(unittest.TestCase):
    def test_pkce_uses_s256_and_offline_scope(self):
        url, state, verifier = make_authorization("demo")
        params = parse_qs(urlsplit(url).query)
        expected = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
        self.assertEqual(params["code_challenge"], [expected])
        self.assertEqual(params["code_challenge_method"], ["S256"])
        self.assertEqual(params["state"], [state])
        self.assertEqual(params["scope"], [SCOPES])
        self.assertEqual(params["redirect_uri"], [REDIRECT])
        self.assertNotIn(verifier, url)
        self.assertNotEqual(make_authorization("demo")[1], state)

    def test_callback_validation(self):
        self.assertEqual(callback_code("/callback?code=abc&state=valid", "valid"), "abc")
        for path in ("/callback?code=abc&state=wrong", "/other?code=abc&state=valid",
                     "/callback?code=abc&code=def&state=valid", "/callback?error=denied&state=valid"):
            self.assertIsNone(callback_code(path, "valid"))

    def test_diagnostics_redact_provider_body(self):
        from io import BytesIO
        from unittest.mock import patch
        from urllib.error import HTTPError
        from urllib.request import Request
        from scripts.x_authorize import fetch_json, AuthorizationError
        error = HTTPError("https://example.test/?secret=private", 401, "private",
                          {}, BytesIO(b'{"error":"invalid_client","error_description":"private"}'))
        with patch("scripts.x_authorize.urlopen", side_effect=error):
            with self.assertRaisesRegex(AuthorizationError, r"^Token exchange: HTTP 401 \(invalid_client\)\.$"):
                fetch_json(Request("https://example.test"), "Token exchange")
