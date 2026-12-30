import unittest
from scripts.x_cloud_check import parse_credentials, rotate_and_verify
from scripts.x_authorize import AuthorizationError


class CloudCheckTests(unittest.TestCase):
    def setUp(self):
        self.data = dict(client_id="demo", client_secret="secret", refresh_token="old",
                         user_id="123", username="mimboai")

    def test_rotation_before_account_request(self):
        saved = []
        def request(req, stage):
            if stage == "Token refresh":
                self.assertEqual(saved[-1]["refresh_token"], "old")
                return dict(access_token="access", refresh_token="new")
            self.assertEqual(saved[-1]["refresh_token"], "new")
            return {"data": {"username": "mimboai", "id": "123"}}
        rotate_and_verify(self.data, saved.append, request)
        self.assertEqual(len(saved), 2)

    def test_secret_write_failure_prevents_refresh(self):
        def fail(_):
            raise AuthorizationError("write failed")
        def request(*_):
            self.fail("must not consume refresh token")
        with self.assertRaises(AuthorizationError):
            rotate_and_verify(self.data, fail, request)

    def test_invalid_secret(self):
        with self.assertRaises(AuthorizationError):
            parse_credentials("{}")
