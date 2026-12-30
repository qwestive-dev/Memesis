import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from scripts.x_publish_test import publish, validate_text, AuthorizationError


class PublishTest(unittest.TestCase):
    def test_reject_links(self):
        for text in ("Hello https://example.com", "Hello @anyone there", "Look at example.com"):
            with self.assertRaises(AuthorizationError):
                validate_text(text)

    def test_one_post_and_refresh_saved(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            creds, marker = root / "creds", root / "marker"
            creds.write_text(json.dumps(dict(username="mimboai", user_id="123",
                client_id="demo", client_secret="secret", refresh_token="old")))
            def respond(req, stage):
                if stage == "Token refresh":
                    return dict(access_token="access", refresh_token="new")
                if stage == "Account verification":
                    self.assertEqual(json.loads(creds.read_text())["refresh_token"], "new")
                    return {"data": {"username":"mimboai", "id":"123"}}
                self.assertEqual(json.loads(marker.read_text())["status"], "attempting")
                return {"data": {"id":"456"}}
            with patch("scripts.x_publish_test.fetch_json", side_effect=respond) as call:
                self.assertEqual(publish(creds, marker, "Hello from the experiment."), "456")
                with self.assertRaises(FileExistsError):
                    publish(creds, marker, "Hello from the experiment.")
                self.assertEqual(call.call_count, 3)
            self.assertEqual(json.loads(marker.read_text())["status"], "published")
