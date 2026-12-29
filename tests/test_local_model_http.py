"""Exercise actual HTTP serialization against a loopback test service, not an LLM."""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
import unittest

from memesis.model import ModelBackend
from memesis.mimbo.engine import new_experiment, next_generation
from memesis.mimbo.model_backend import MimboModels
from memesis.mimbo.audit import audit
from memesis.mimbo.genome import DEFAULT
from memesis.types import WEIGHTS


class LocalHTTPTests(unittest.TestCase):
    def test_full_round_over_http(self):
        captured = []

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                captured.append(body)
                data = json.loads(body["messages"][1]["content"])
                if "slots" in data:
                    answer = {"genomes": [DEFAULT.to_dict() for _ in data["slots"]]}
                else:
                    answer = {"evaluations": [{"id": c["id"], "scores": dict.fromkeys(WEIGHTS, 5),
                                              "reason": "loopback test response"}
                                             for c in data["candidates"]]}
                raw = json.dumps({"choices": [{"message": {"content": json.dumps(answer)}}],
                                  "usage": {"prompt_tokens": 11, "completion_tokens": 7}}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        server = HTTPServer(("127.0.0.1", 0), Handler)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            adapter = ModelBackend(f"http://127.0.0.1:{server.server_port}/v1/chat/completions", "loopback-test")
            models = MimboModels(adapter)
            state = next_generation(new_experiment(3, 5, "model", models.identity), models)
            self.assertEqual(audit(state), [])
            self.assertEqual(len(captured), 2)
            self.assertEqual(state["generations"][0]["model_usage"]["prompt_tokens"], 22)
            self.assertEqual(state["generations"][0]["model_usage"]["requests"], 2)
        finally:
            server.shutdown()
            thread.join()
            server.server_close()
