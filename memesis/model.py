"""Minimal chat-completions compatible HTTP adapter (standard library only)."""
import json
import hashlib
import os
import math
import time
from email.utils import parsedate_to_datetime
from datetime import datetime, timezone
from . import __version__
from urllib.parse import urlparse
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError, URLError
from .backend import validate_candidates
from .prompts import GENERATOR, JUDGE, payload
from .types import Evaluation
from .mimbo_schema import structured_output, object_schema


def social_schema(name, field, kind):
    return {"type": "json_schema", "json_schema": {"name": name,
            "strict": True, "schema": object_schema({field: {"type": kind}})}}

class NoRedirect(HTTPRedirectHandler):
    """Do not forward authorization tokens to redirect destinations."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def http_failure(exc: HTTPError) -> str:
    """Classify a bounded provider error without logging its untrusted body."""
    prefix = f"Model endpoint returned HTTP {exc.code}"
    try:
        body = exc.read(8192).decode("utf-8", errors="replace")
    except (OSError, AttributeError):
        return prefix
    lower = body.casefold()
    try:
        result = json.loads(body)
    except (ValueError, TypeError):
        if "cloudflare" in lower or "<html" in lower or "<!doctype" in lower:
            return prefix + " (HTML/gateway response, not a model JSON error)"
        return prefix + " (non-JSON response)"
    if not isinstance(result, dict) or not isinstance(result.get("error"), dict):
        return prefix + " (unrecognized JSON error)"
    # Do not echo the error fields: providers may return key fragments, account
    # identifiers, or other private details in free-form error messages.
    error = result["error"]
    details = " ".join(str(error.get(key, "")) for key in ("code", "type", "message")).casefold()
    categories = [
        (("model_terms", "terms of service", "model terms", "accept the terms"), "model terms not accepted"),
        (("region", "country", "location", "geo"), "region/access restriction"),
        (("invalid_api_key", "api key", "authentication", "credential"), "API credential access"),
        (("model_permission", "model_not_found", "model is not allowed", "model access",
          "model permissions", "restricted model", "permission"), "model or project permission"),
        (("billing", "payment", "plan", "subscription"), "account/plan restriction"),
        (("quota", "rate_limit", "rate limit"), "usage limit"),
    ]
    for clues, label in categories:
        if any(clue in details for clue in clues):
            return prefix + " (provider JSON: " + label + ")"
    return prefix + " (provider JSON error; exact cause not classified)"


class RequestBudget:
    """Bound transport attempts and wait between calls to the same model."""

    def __init__(self, limit, interval=65, retries=1, max_wait=120):
        self.limit = limit
        self.interval = interval
        self.retries = retries
        self.max_wait = max_wait
        self.attempts = 0
        self.rate_limits = 0
        self.last = {}

    def before(self, key):
        if self.attempts >= self.limit:
            raise RuntimeError("HTTP attempt budget exhausted")
        if key in self.last:
            delay = self.interval - (time.monotonic() - self.last[key])
            if delay > 0:
                time.sleep(delay)
        self.last[key] = time.monotonic()
        self.attempts += 1

    def retry_delay(self, exc, retry):
        if exc.code != 429:
            return None
        self.rate_limits += 1
        if retry >= self.retries or self.attempts >= self.limit:
            return None
        header = (exc.headers or {}).get("Retry-After")
        try:
            delay = float(header) if header is not None else 65
        except (ValueError, TypeError):
            try:
                delay = (parsedate_to_datetime(header) - datetime.now(timezone.utc)).total_seconds()
            except (ValueError, TypeError, OverflowError):
                delay = 65
        if not math.isfinite(delay) or delay > self.max_wait:
            return None
        return max(1, delay)




class ModelBackend:
    name = "model"

    def __init__(self, endpoint: str, model: str, api_key: str = "", timeout: float = 90):
        parts = urlparse(endpoint)
        if parts.scheme not in ("http", "https") or not parts.hostname or parts.username or parts.password:
            raise ValueError("Endpoint must be an HTTP(S) URL without embedded credentials")
        if parts.scheme == "http" and parts.hostname not in ("localhost", "127.0.0.1", "::1"):
            raise ValueError("Non-local endpoints must use HTTPS")
        if not model.strip():
            raise ValueError("Model name is required")
        if not 0 < timeout <= 600:
            raise ValueError("Model timeout must be 0–600 seconds")
        self.endpoint, self.model, self.api_key, self.timeout = endpoint, model, api_key, timeout
        self.usage = {"requests": 0, "responses_with_usage": 0,
                      "prompt_tokens": 0, "completion_tokens": 0}
        # Opt-in, shared by trial adapters to preserve the exact call order.
        self.trace: list[dict] | None = None
        self.transport_budget: RequestBudget | None = None
        self.max_output_tokens = int(os.getenv("MEMESIS_MAX_OUTPUT_TOKENS", "4000"))
        if not 128 <= self.max_output_tokens <= 32000:
            raise ValueError("MEMESIS_MAX_OUTPUT_TOKENS must be 128–32000")

    @classmethod
    def from_env(cls):
        return cls(os.getenv("MEMESIS_ENDPOINT", "http://localhost:11434/v1/chat/completions"),
                   os.getenv("MEMESIS_MODEL", ""), os.getenv("MEMESIS_API_KEY", ""))

    def request_body(self, system: str, data: dict, temperature: float) -> dict:
        body = {"model": self.model, "temperature": temperature, "max_tokens": self.max_output_tokens,
                "messages": [{"role": "system", "content": system},
                             {"role": "user", "content": payload(data)}]}
        if urlparse(self.endpoint).hostname == "api.groq.com":
            body["max_completion_tokens"] = body.pop("max_tokens")
            body["response_format"] = {"type": "json_object"}
            if self.model in ("openai/gpt-oss-20b", "openai/gpt-oss-120b"):
                body["reasoning_effort"] = "low"
                body["include_reasoning"] = False
                structured = structured_output(data)
                if structured is not None:
                    body["response_format"], instructions = structured
                    body["messages"][0]["content"] += "\n" + instructions
        elif urlparse(self.endpoint).hostname == "openrouter.ai":
            # OpenRouter's unified chat API; require upstream support rather
            # than silently accepting a provider that ignores response schemas.
            body["provider"] = {"require_parameters": True}
            body["response_format"] = {"type": "json_object"}
            if self.model in ("openai/gpt-oss-20b", "openai/gpt-oss-120b"):
                body["reasoning"] = {"effort": "low", "exclude": True}
                structured = structured_output(data)
                if structured is not None:
                    body["response_format"], instructions = structured
                    body["messages"][0]["content"] += "\n" + instructions
                elif "editorial" in data and "kind" in data:
                    body["response_format"] = social_schema("mimbo_post", "text", "string")
                elif "editorial" in data and "candidate" in data:
                    body["response_format"] = social_schema("mimbo_review", "approved", "boolean")
        return body

    def _open(self, request):
        budget = self.transport_budget
        retry = 0
        while True:
            if budget is not None:
                budget.before((self.endpoint, self.model))
            try:
                return build_opener(NoRedirect()).open(request, timeout=self.timeout)
            except HTTPError as exc:
                delay = budget.retry_delay(exc, retry) if budget is not None else None
                if delay is None:
                    raise
                exc.close()
                retry += 1
                time.sleep(delay)

    def _call(self, system: str, data: dict, temperature: float) -> dict:
        body = self.request_body(system, data, temperature)
        headers = {"Content-Type": "application/json", "Accept": "application/json",
                   "User-Agent": f"Memesis/{__version__} (model client)"}
        if self.api_key:
            headers["Authorization"] = "Bearer " + self.api_key
        self.usage["requests"] += 1
        try:
            with self._open(Request(self.endpoint, data=json.dumps(body).encode(), headers=headers)) as res:
                raw = res.read(2_000_001)
                if len(raw) > 2_000_000:
                    raise ValueError("Model response exceeds 2 MB")
                outer = json.loads(raw)
            usage = outer.get("usage") if isinstance(outer, dict) else None
            recorded_usage = None
            if isinstance(usage, dict):
                values = [usage.get("prompt_tokens"), usage.get("completion_tokens")]
                if all(type(value) is int and value >= 0 for value in values):
                    recorded_usage = {"prompt_tokens": values[0], "completion_tokens": values[1]}
                    self.usage["responses_with_usage"] += 1
                    self.usage["prompt_tokens"] += values[0]
                    self.usage["completion_tokens"] += values[1]
            content = outer["choices"][0]["message"]["content"].strip()
            if content.startswith("```json") and content.endswith("```"):
                content = content[7:-3].strip()
            decoded = json.loads(content)
            if not isinstance(decoded, dict):
                raise ValueError("Model response must be a JSON object")
            if self.trace is not None:
                def receipt_field(key):
                    value = outer.get(key)
                    return value if isinstance(value, str) and len(value) <= 256 else None
                provider_id = receipt_field("id")
                self.trace.append({
                    "request": body, "response": decoded,
                    "provider_response_id_sha256": hashlib.sha256(provider_id.encode()).hexdigest() if provider_id else None,
                    "provider_model": receipt_field("model"),
                    "usage": recorded_usage,
                    "response_sha256": hashlib.sha256(raw).hexdigest(),
                })
            return decoded
        except HTTPError as exc:
            raise RuntimeError(http_failure(exc)) from None
        except (URLError, TimeoutError):
            raise RuntimeError("Model endpoint unavailable or timed out") from None
        except (KeyError, IndexError, TypeError, AttributeError, json.JSONDecodeError) as exc:
            raise ValueError("Model returned an invalid chat-completions response") from exc

    def generate(self, slots: list[dict], seed: int) -> list[dict]:
        raw = self._call(GENERATOR, {"slots": slots, "variation_hint": seed}, 0.9)
        return validate_candidates(raw.get("candidates"), len(slots))

    def judge(self, candidates: list[dict], seed: int) -> dict[str, Evaluation]:
        raw = self._call(JUDGE, {"candidates": candidates}, 0.1)
        entries = raw.get("evaluations")
        if not isinstance(entries, list):
            raise ValueError("Judge must return evaluations")
        expected = {c["id"] for c in candidates}
        result = {}
        for entry in entries:
            if not isinstance(entry, dict) or entry.get("id") not in expected or entry["id"] in result:
                raise ValueError("Judge returned missing, duplicate, or unknown candidate IDs")
            result[entry["id"]] = Evaluation.parse(entry)
        if set(result) != expected:
            raise ValueError("Judge omitted candidate evaluations")
        return result
