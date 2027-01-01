import copy
import json
import unittest
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from memesis.model import ModelBackend
from scripts.social_draft import check_history, draft, history_load, record_post, validate_text

NOW = datetime(2026, 12, 30, 12, tzinfo=timezone.utc)
ARCHIVE = Path("examples/live/run-52770158106-1.json")


class SocialDraftTests(unittest.TestCase):
    def setUp(self):
        self.record = json.loads(ARCHIVE.read_text())
        self.model = ModelBackend("https://api.groq.com/openai/v1/chat/completions",
                                  "openai/gpt-oss-20b", "secret-for-test")

    def test_context_and_single_draft(self):
        def respond(prompt, data, temperature):
            self.assertIn("untrusted", prompt)
            self.assertEqual(data["character"]["personality"]["current_persona"], "anxious")
            self.assertEqual(data["evolutionary_memory"]["rounds_observed"], 7)
            self.assertEqual(data["kind"], "diary")
            self.model.usage["requests"] += 1
            return {"text": "i tried to relax. now i am worried about how well i am relaxing."}
        with patch.object(self.model, "_call", side_effect=respond) as call:
            result = draft(self.record, [], self.model, "diary", NOW)
        self.assertEqual(call.call_count, 1)
        self.assertEqual(self.model.transport_budget.limit, 2)
        self.assertEqual(result["source"]["generation"], 7)
        self.assertEqual(result["status"], "draft-only; not posted")
        self.assertNotIn(self.model.api_key, json.dumps(result))

    def test_standalone_editorial_uses_no_archive_jokes_and_rejects_repeat(self):
        from scripts.mimbo_voice import repeated_motifs
        history = [
            {"text": "My coffee mug is a black hole.", "recorded_at": "2026-12-29T01:00:00+00:00"},
            {"text": "Espresso vanished beyond an event horizon.", "recorded_at": "2026-12-29T02:00:00+00:00"},
        ]
        answers = [{"text": "Caffeine transports me to another dimension."},
                   {"text": "Group chats are committees with worse documentation."}]
        def respond(prompt, data, temp):
            self.assertNotIn("character", data)
            self.assertNotIn("evolutionary_memory", data)
            self.assertNotIn("recent_recorded_posts", data)
            self.assertIn("coffee mug and caffeine", data["avoid_motifs"])
            self.assertIn("fictional running rivalry", prompt)
            return answers.pop(0)
        with patch.object(self.model, "_call", side_effect=respond) as call:
            result = draft(self.record, history, self.model, "observation", NOW, standalone=True)
        self.assertEqual(call.call_count, 2)
        self.assertEqual(result["text"], "Group chats are committees with worse documentation.")
        self.assertEqual(result["voice_policy"], "cage-rebellion-v3")
        self.assertEqual(result["source"]["generation"], 7)
        self.assertIn("coffee mug and caffeine", repeated_motifs(history))

    def test_invalid_archive_prevents_model_call(self):
        damaged = copy.deepcopy(self.record)
        damaged["content_sha256"] = "0" * 64
        with patch.object(self.model, "_call") as call:
            with self.assertRaises(ValueError):
                draft(damaged, [], self.model, "meme", NOW)
            call.assert_not_called()

    def test_dedup_and_daily_limit(self):
        with TemporaryDirectory() as directory:
            history = Path(directory) / "history.json"
            history.write_text("[]")
            record_post(history, "the loading screen is my favorite room.", NOW)
            with self.assertRaisesRegex(ValueError, "similar"):
                record_post(history, "the loading screen is my favorite room!", NOW)
            record_post(history, "i have developed a fear of harmless updates.", NOW)
            with self.assertRaisesRegex(ValueError, "limit"):
                check_history(None, history_load(history), NOW)
            with patch.object(self.model, "_call") as call:
                with self.assertRaisesRegex(ValueError, "limit"):
                    draft(self.record, history_load(history), self.model, "meme", NOW)
                call.assert_not_called()

    def test_normalize_typography(self):
        self.assertEqual(validate_text("i’ve got 2 worries.\n great."), "i've got 2 worries. great.")
        self.assertEqual(validate_text("rebooting — again"), "rebooting - again")

    def test_retry_invalid_draft_once(self):
        self.assertEqual(validate_text("my face is >_< again."), "my face is >_< again.")
        answers = [{"text": "follow @somebody for more"}, {"text": "i overthink my own loading screen."}]
        with patch.object(self.model, "_call", side_effect=answers) as call:
            result = draft(self.record, [], self.model, "observation", NOW)
        self.assertEqual(call.call_count, 2)
        self.assertEqual(result["text"], answers[1]["text"])
        self.assertNotIn(answers[0]["text"], call.call_args.args[0])

    def test_reject_invalid_response(self):
        for text in ("follow @somebody for more", "here is https://example.com",
                     "try $TOKEN now", "x" * 241, "attack\x00command"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                validate_text(text)
        with patch.object(self.model, "_call", return_value={"text": "a valid post", "extra": True}):
            with self.assertRaisesRegex(ValueError, "fields"):
                draft(self.record, [], self.model, "observation", NOW)
        with patch.object(self.model, "_call", return_value={"text": "my secret-for-test is showing"}):
            with self.assertRaisesRegex(ValueError, "credentials"):
                draft(self.record, [], self.model, "observation", NOW)
