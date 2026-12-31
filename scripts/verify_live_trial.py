"""Replay recorded model responses without contacting a provider.

This verifies the ledger and evolution, not the identity of the remote server.
"""

import argparse
import json
import re
from pathlib import Path

from memesis.mimbo.audit import audit
from memesis.mimbo.engine import new_experiment, next_generation
from memesis.mimbo.model_backend import MimboModels
from memesis.mimbo.policy import Policy
from memesis.model import ModelBackend
from memesis.split import SplitBackend
from scripts.live_trial import digest


class Playback(ModelBackend):
    def __init__(self, model, calls, max_tokens, host):
        super().__init__("https://" + host, model)
        self.max_output_tokens = max_tokens
        self.calls = calls

    def _call(self, system, data, temperature):
        entry = next(self.calls)
        expected = self.request_body(system, data, temperature)
        if entry["request"] != expected:
            raise ValueError("Recorded request differs from the engine prompt")
        if not re.fullmatch(r"[0-9a-f]{64}", entry["response_sha256"]):
            raise ValueError("Invalid response digest")
        self.usage["requests"] += 1
        usage = entry["usage"]
        if usage is not None:
            if set(usage) != {"prompt_tokens", "completion_tokens"} or any(
                type(n) is not int or n < 0 for n in usage.values()
            ):
                raise ValueError("Invalid token usage")
            self.usage["responses_with_usage"] += 1
            for key in usage:
                self.usage[key] += usage[key]
        return entry["response"]


def verify(record):
    if record["format"] != "memesis-live-trial-v1" or record["status"] != "complete":
        raise ValueError("Expected a completed live trial")
    state, entries = record["checkpoint"], record["calls"]
    config = record["configuration"]
    if state["backend"] != "model" or audit(state):
        raise ValueError("Invalid model checkpoint")
    if record["content_sha256"] != digest({"checkpoint": state, "calls": entries}):
        raise ValueError("Archive digest mismatch")
    count = len(state["generations"])
    if not 1 <= count <= 100 or count != config["generations"] or len(entries) != count * 2 or config["request_budget"] != len(entries):
        raise ValueError("Incomplete call ledger")

    if "resumed_from" in record:
        origin = record["resumed_from"]
        prefix = origin["generations"]
        if type(prefix) is not int or not 1 <= prefix < count:
            raise ValueError("Invalid resumed generation count")
        earlier = {**state, "generations": state["generations"][:prefix]}
        if origin["content_sha256"] != digest({"checkpoint": earlier, "calls": entries[:prefix * 2]}):
            raise ValueError("Resumed lineage prefix digest mismatch")

    memory_from = config.get("memory_from_generation")
    if memory_from is not None and (type(memory_from) is not int or not 1 <= memory_from <= count):
        raise ValueError("Invalid memory activation generation")
    personality_from = config.get("personality_from_generation")
    if personality_from is not None and (type(personality_from) is not int or not 1 <= personality_from <= count):
        raise ValueError("Invalid personality activation generation")
    creative_from = config.get("creative_v2_from_generation")
    if creative_from is not None and (type(creative_from) is not int or not 1 <= creative_from <= count):
        raise ValueError("Invalid creative V2 activation generation")
    calls = iter(entries)
    creator = Playback(config["creator"], calls, config["max_output_tokens"], config["creator_host"])
    judge = Playback(config["judge"], calls, config["max_output_tokens"], config["judge_host"])
    backend = SplitBackend(creator, judge) if config["separate_judge"] else creator
    models = MimboModels(backend, gene_pool="expanded")
    result = new_experiment(state["seed"], state["population"], "model", models.identity,
                            Policy("adaptive", "expanded"))
    try:
        for number in range(1, count + 1):
            models.creative_round = number if creative_from is not None and number >= creative_from else None
            result = next_generation(result, models, memory=memory_from is not None and number >= memory_from,
                                     personality=personality_from is not None and number >= personality_from)
    except StopIteration as exc:
        raise ValueError("Missing recorded model response") from exc
    if result != state or next(calls, None) is not None:
        raise ValueError("Recorded responses do not reproduce the checkpoint")
    return count


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trial", type=Path)
    args = parser.parse_args()
    try:
        count = verify(json.loads(args.trial.read_text(encoding="utf-8")))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.exit(1, f"Verification failed: {exc}\n")
    print(f"Verified {count} generations and {count * 2} recorded model responses.")
