import copy
import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from unittest import TestCase
from unittest.mock import patch

from memesis.mimbo.genome import DEFAULT
from memesis.types import WEIGHTS
from memesis.model import ModelBackend
from scripts.live_trial import digest, run_trial
from scripts.verify_live_trial import verify


class LiveTrialTests(TestCase):
    def test_groq_request_has_no_credentials_or_reasoning(self):
        backend = ModelBackend("https://api.groq.com/openai/v1/chat/completions",
                               "openai/gpt-oss-20b", "secret-example")
        body = backend.request_body("Return JSON.", {"example": "mimbo"}, .2)
        self.assertEqual(body["response_format"], {"type": "json_object"})
        self.assertIn("max_completion_tokens", body)
        self.assertNotIn("max_tokens", body)
        self.assertEqual(body["reasoning_effort"], "low")
        self.assertFalse(body["include_reasoning"])
        self.assertNotIn("secret-example", json.dumps(body))

    def test_http_trial_and_offline_verification(self):
        requests = []

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                requests.append(body)
                data = json.loads(body["messages"][1]["content"])
                if "slots" in data:
                    answer = {"genomes": [{**DEFAULT.to_dict(), "persona": "curious"}
                                          for _ in data["slots"]]}
                else:
                    answer = {"evaluations": [
                        {"id": c["id"], "scores": dict.fromkeys(WEIGHTS, 5), "reason": "HTTP test only"}
                        for c in data["candidates"]]}
                raw = json.dumps({"id": f"test-{len(requests)}", "model": "loopback",
                                  "choices": [{"message": {"content": json.dumps(answer)}}],
                                  "usage": {"prompt_tokens": 11, "completion_tokens": 7}}).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        server = HTTPServer(("127.0.0.1", 0), Handler)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with TemporaryDirectory() as tmp, patch.dict(os.environ, {
                "MEMESIS_ENDPOINT": f"http://127.0.0.1:{server.server_port}/v1/chat/completions",
                "MEMESIS_MODEL": "creator-test", "MEMESIS_JUDGE_MODEL": "judge-test",
                "MEMESIS_API_KEY": "secret-never-in-ledger",
            }, clear=True):
                path = Path(tmp) / "run.json"
                with self.assertRaisesRegex(ValueError, "external HTTPS"):
                    run_trial(path, 2, 99, 4, require_external=True)
                self.assertEqual(requests, [])
                record = run_trial(path, 2, 99, 4, creative_v2=False)
                self.assertEqual(record["execution"], "local or mixed endpoint")
                self.assertEqual(len(requests), 4)
                self.assertEqual(verify(record), 2)
                continued = run_trial(Path(tmp) / "continued.json", 2, 100, 6, resume=path, memory=True, personality=True)
                self.assertEqual(verify(continued), 4)
                self.assertEqual(continued["checkpoint"]["generations"][:2], record["checkpoint"]["generations"])
                self.assertEqual(continued["calls"][:4], record["calls"])
                self.assertEqual(continued["configuration"]["memory_from_generation"], 3)
                self.assertNotIn("memory_version", continued["checkpoint"]["generations"][1])
                self.assertEqual(continued["checkpoint"]["generations"][2]["memory_version"], 1)
                creator_data = json.loads(continued["calls"][4]["request"]["messages"][1]["content"])
                judge_data = json.loads(continued["calls"][5]["request"]["messages"][1]["content"])
                self.assertEqual(creator_data["historical_memory"]["rounds_observed"], 2)
                self.assertNotIn("historical_memory", judge_data)
                self.assertEqual(continued["configuration"]["personality_from_generation"], 3)
                self.assertNotIn("personality", continued["checkpoint"]["generations"][1])
                self.assertEqual(creator_data["personality_history"]["rounds_observed"], 2)
                self.assertNotIn("personality_history", judge_data)
                self.assertNotIn("creative_v2_from_generation", record["configuration"])
                self.assertEqual(continued["configuration"]["creative_v2_from_generation"], 3)
                lenses = [slot["creative_lens"] for slot in creator_data["slots"]]
                self.assertEqual(len(set(lenses)), len(lenses))
                old_data = json.loads(record["calls"][0]["request"]["messages"][1]["content"])
                self.assertNotIn("creative_lens", old_data["slots"][0])
                self.assertEqual(set(judge_data), {"candidates"})
                self.assertIn("full 0–10 scale", continued["calls"][5]["request"]["messages"][0]["content"])
                bad_creative = copy.deepcopy(continued)
                bad_creative["configuration"]["creative_v2_from_generation"] = 4
                with self.assertRaisesRegex(ValueError, "request differs"):
                    verify(bad_creative)
                self.assertEqual(continued["checkpoint"]["generations"][2]["personality"]["rounds_observed"], 3)
                bad_personality = copy.deepcopy(continued)
                bad_personality["configuration"]["personality_from_generation"] = 4
                with self.assertRaisesRegex(ValueError, "request differs"):
                    verify(bad_personality)
                bad_memory = copy.deepcopy(continued)
                bad_memory["configuration"]["memory_from_generation"] = 4
                with self.assertRaisesRegex(ValueError, "request differs"):
                    verify(bad_memory)
                self.assertEqual(continued["checkpoint"]["seed"], 99)
                self.assertEqual(continued["checkpoint"]["population"], 4)
                self.assertEqual(continued["transport"]["attempts_this_run"], 4)
                self.assertEqual(continued["resumed_from"]["generations"], 2)
                bad_prefix = copy.deepcopy(continued)
                bad_prefix["resumed_from"]["content_sha256"] = "0" * 64
                with self.assertRaisesRegex(ValueError, "prefix digest"):
                    verify(bad_prefix)
                self.assertEqual(len(requests), 8)
                # These are loopback test fixtures, not external experiments.
                # Exercise the planner's external-only gate with fixture metadata.
                from scripts.autonomous import plan
                fixture_dir = Path(tmp) / "planner-fixtures"
                fixture_dir.mkdir()
                for name, fixture in (("run-1-1.json", record), ("run-2-1.json", continued)):
                    (fixture_dir / name).write_text(json.dumps({**fixture, "execution": "external HTTPS endpoint"}))
                self.assertEqual(plan(fixture_dir, "1-1"), ("2-1", 2))
                with patch.dict(os.environ, {"MEMESIS_JUDGE_MODEL": "other-judge"}):
                    with self.assertRaisesRegex(ValueError, "same models"):
                        run_trial(Path(tmp) / "wrong.json", 1, 99, 4, resume=path)
                self.assertEqual(len(requests), 8)

                extended = run_trial(Path(tmp) / "extended.json", 1, 99, 4,
                                     resume=Path(tmp) / "continued.json")
                self.assertEqual(verify(extended), 5)
                self.assertEqual(extended["configuration"]["creative_v2_from_generation"], 3)
                self.assertEqual(extended["configuration"]["memory_from_generation"], 3)
                self.assertEqual(extended["configuration"]["personality_from_generation"], 3)
                self.assertEqual(len(requests), 10)
                self.assertNotIn("secret-never-in-ledger", path.read_text())
                self.assertEqual(len(record["calls"][0]["provider_response_id_sha256"]), 64)
                altered = copy.deepcopy(record)
                altered["calls"][1]["response"]["evaluations"][0]["scores"]["humor"] = 9
                altered["content_sha256"] = digest({"checkpoint": altered["checkpoint"], "calls": altered["calls"]})
                with self.assertRaisesRegex(ValueError, "do not reproduce|request differs"):
                    verify(altered)
        finally:
            server.shutdown()
            thread.join()
            server.server_close()
