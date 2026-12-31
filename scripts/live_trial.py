"""Run a bounded model-backed experiment and save an auditable call ledger."""

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

from memesis.mimbo.audit import audit
from memesis.mimbo.engine import new_experiment, next_generation
from memesis.mimbo.model_backend import MimboModels
from memesis.mimbo.policy import Policy
from memesis.split import SplitBackend, configured_backend
from memesis.state import save
from memesis.model import RequestBudget


def digest(value):
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def now():
    return datetime.now(timezone.utc).isoformat()


def run_trial(path: Path, generations: int, seed: int, population: int,
              require_external: bool = False, *, resume: Path | None = None,
              pace_seconds: int = 0, retry_429: bool = False, memory: bool = False,
              personality: bool = False, creative_v2: bool = True):
    if not 1 <= generations <= 20 or not 4 <= population <= 8:
        raise ValueError("Choose 1–20 generations and 4–8 candidates")
    if path.exists():
        raise ValueError("Choose a new trial output path")
    if os.getenv("MEMESIS_PANEL_MODELS"):
        raise ValueError("Live trial supports one judge; panel mode is available in the CLI")

    backend = configured_backend()
    models = MimboModels(backend, gene_pool="expanded")
    adapters = [models.creator, models.evaluator]
    hosts = [urlparse(adapter.endpoint).hostname for adapter in adapters]
    external = all(urlparse(adapter.endpoint).scheme == "https" and
                   host not in ("localhost", "127.0.0.1", "::1")
                   for adapter, host in zip(adapters, hosts))
    if require_external and not external:
        raise ValueError("Hosted trial requires external HTTPS creator and judge endpoints")
    if not 0 <= pace_seconds <= 120:
        raise ValueError("Pace must be 0–120 seconds")
    budget = RequestBudget(generations * 2 + (2 if retry_429 else 0),
                           interval=pace_seconds, retries=int(retry_429))
    ledger = []
    for adapter in adapters:
        adapter.trace = ledger
        adapter.transport_budget = budget

    state = new_experiment(seed, population, "model", models.identity,
                           Policy("adaptive", "expanded"))
    record = {
        "format": "memesis-live-trial-v1",
        "status": "running",
        "execution": "external HTTPS endpoint" if external else "local or mixed endpoint",
        "started_at": now(),
        "configuration": {
            "generations": generations, "request_budget": generations * 2,
            "creator": models.creator.model, "judge": models.evaluator.model,
            "separate_judge": isinstance(backend, SplitBackend),
            "creator_host": hosts[0], "judge_host": hosts[1],
            "max_output_tokens": models.creator.max_output_tokens,
        },
        "source": {key: os.getenv(key) for key in
                   ("GITHUB_REPOSITORY", "GITHUB_SHA", "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT", "MEMESIS_CHECKOUT_SHA", "GITHUB_EVENT_NAME")
                   if os.getenv(key)},
        "checkpoint": state,
        "calls": ledger,
    }

    memory_from = 1 if memory else None
    personality_from = 1 if personality else None
    creative_from = 1 if creative_v2 else None
    if resume is not None:
        # Import here to avoid a circular import during normal verification.
        from scripts.verify_live_trial import verify
        previous = json.loads(resume.read_text(encoding="utf-8"))
        count = verify(previous)
        if count + generations > 100:
            raise ValueError("A lineage is capped at 100 generations")
        old_config = previous["configuration"]
        same = ("creator", "judge", "separate_judge", "creator_host", "judge_host", "max_output_tokens")
        if (any(old_config[key] != record["configuration"][key] for key in same)
                or previous["execution"] != record["execution"]):
            raise ValueError("Resume requires the same models, endpoints and output limit")
        memory_from = old_config.get("memory_from_generation", count + 1 if memory else None)
        personality_from = old_config.get("personality_from_generation", count + 1 if personality else None)
        creative_from = old_config.get("creative_v2_from_generation", count + 1 if creative_v2 else None)
        state = previous["checkpoint"]
        ledger.extend(previous["calls"])
        record["configuration"]["generations"] = count + generations
        record["configuration"]["request_budget"] = (count + generations) * 2
        record["resumed_from"] = {"content_sha256": previous["content_sha256"],
                                  "generations": count, "source": previous["source"]}

    if memory_from is not None:
        record["configuration"]["memory_from_generation"] = memory_from

    if personality_from is not None:
        record["configuration"]["personality_from_generation"] = personality_from

    if creative_from is not None:
        record["configuration"]["creative_v2_from_generation"] = creative_from

    def checkpoint(status):
        record["transport"] = {"attempts_this_run": budget.attempts,
                               "attempt_limit": budget.limit, "rate_limits": budget.rate_limits,
                               "pace_seconds": pace_seconds}
        record["status"] = status
        record["checkpoint"] = state
        record["content_sha256"] = digest({"checkpoint": state, "calls": ledger})
        if status != "running":
            record["finished_at"] = now()
        serialized = json.dumps(record, ensure_ascii=False)
        if any(adapter.api_key and adapter.api_key in serialized for adapter in adapters):
            raise ValueError("Refusing to save a ledger containing credentials")
        save(path, record)

    checkpoint("running")
    try:
        for _ in range(generations):
            number = len(state["generations"]) + 1
            models.creative_round = number if creative_from is not None and number >= creative_from else None
            state = next_generation(state, models,
                                    memory=memory_from is not None and number >= memory_from,
                                    personality=personality_from is not None and number >= personality_from)
            issues = audit(state)
            if issues:
                raise ValueError("Checkpoint audit failed: " + "; ".join(issues))
            checkpoint("running")
            g = state["generations"][-1]
            print(f"GEN {g['number']:03d} | {g['champion']} | "
                  f"model rating {g['evaluations'][g['champion']]['score']:.2f}/100", flush=True)
        # The archive is marked complete only once all requested generations
        # and the ordered request/response ledger agree.
        if len(ledger) != record["configuration"]["request_budget"]:
            raise ValueError("Unexpected number of model responses")
        checkpoint("complete")
    except BaseException:
        checkpoint("incomplete")
        raise
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--generations", type=int, default=5)
    parser.add_argument("--seed", type=int, default=99)
    parser.add_argument("--population", type=int, default=6)
    parser.add_argument("--require-external", action="store_true")
    parser.add_argument("--resume", type=Path, help="Continue a verified complete trial")
    parser.add_argument("--pace-seconds", type=int, default=0)
    parser.add_argument("--retry-429", action="store_true")
    parser.add_argument("--memory", action="store_true", help="Retrieve past model feedback")
    parser.add_argument("--personality", action="store_true", help="Track and develop inherited persona")
    args = parser.parse_args()
    try:
        run_trial(args.out, args.generations, args.seed, args.population, args.require_external,
                  resume=args.resume, pace_seconds=args.pace_seconds, retry_429=args.retry_429, memory=args.memory,
                  personality=args.personality)
    except (ValueError, RuntimeError, OSError) as exc:
        print(f"Live trial stopped: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
