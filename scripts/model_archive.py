"""Public, credential-free projection of recorded model trials."""

import json
from pathlib import Path

from memesis.mimbo.audit import audit
from scripts.live_trial import digest
from scripts.verify_live_trial import verify

DIMENSIONS = ("humor", "originality", "relatability", "shareability", "clarity")


def project(record: dict, *, partial: bool = False) -> dict:
    state, calls = record["checkpoint"], record["calls"]
    config, source = record["configuration"], record["source"]
    if record["execution"] != "external HTTPS endpoint":
        raise ValueError("Expected external model execution")
    if record["content_sha256"] != digest({"checkpoint": state, "calls": calls}):
        raise ValueError("Trial digest mismatch")
    if partial:
        if record["status"] != "incomplete" or state["backend"] != "model" or audit(state):
            raise ValueError("Expected an intact incomplete model checkpoint")
    else:
        verify(record)
    rounds = []
    for row in state["generations"]:
        candidates = {c["id"]: c for c in row["candidates"]}
        ranked = []
        for cid in row["ranking"]:
            c, e = candidates[cid], row["evaluations"][cid]
            ranked.append({
                "id": cid, "ascii": c["ascii"], "genes": c["genome"],
                "parents": c["parents"], "origin": c["origin"], "score": e["score"],
                "components": {key: e["components"][key] for key in DIMENSIONS},
                "reason": e["reason"],
            })
        rounds.append({"number": row["number"], "champion": row["champion"], "candidates": ranked})
    return {
        "run_id": str(source["GITHUB_RUN_ID"]), "attempt": str(source["GITHUB_RUN_ATTEMPT"]),
        "finished_at": record["finished_at"], "status": record["status"],
        "verification": "checkpoint integrity checked; replay not verified" if partial else "replay verified",
        "creator": config["creator"], "judge": config["judge"], "planned_generations": config["generations"],
        **({"trigger": source["GITHUB_EVENT_NAME"]} if "GITHUB_EVENT_NAME" in source else {}),
        **({"transport": record["transport"]} if "transport" in record else {}),
        **({"resumed_from": record["resumed_from"]} if "resumed_from" in record else {}),
        **({"creative_v2_from_generation": config["creative_v2_from_generation"]}
           if "creative_v2_from_generation" in config else {}),
        "response_count": len(calls), "content_sha256": record["content_sha256"], "rounds": rounds,
    }


def load_trials(root: Path) -> list:
    # Incomplete runs are explicitly labeled curated projections, not replay-certified ledgers.
    trials = []
    for path in sorted((root / "examples/live").glob("partial-*.json")):
        row = json.loads(path.read_text(encoding="utf-8"))
        if row["status"] != "incomplete" or not row["rounds"] or row["verification"] != "checkpoint integrity checked; replay not verified":
            raise ValueError("Invalid partial trial projection")
        trials.append(row)
    for path in sorted((root / "examples/live").glob("run-*.json")):
        trials.append(project(json.loads(path.read_text(encoding="utf-8"))))
    return sorted(trials, key=lambda row: row["finished_at"], reverse=True)
