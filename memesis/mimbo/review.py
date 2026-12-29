"""Reproduce the review batch and check the recorded model judgments."""
import argparse
import hashlib
import json
from pathlib import Path
from random import Random
from statistics import mean

from ..types import Evaluation


def make_batch(history: list[dict], seed: int = 20261228) -> tuple[list[dict], dict]:
    if len(history) < 20:
        raise ValueError("Review requires at least 20 generations")
    rng = Random(seed)
    selected = rng.sample(history[:10], 8) + rng.sample(history[-10:], 8)
    rng.shuffle(selected)
    batch, mapping = [], {}
    for i, champion in enumerate(selected, 1):
        key = f"R{i:02d}"
        genes = champion["genes"]
        batch.append({"id": key, "ascii": champion["ascii"],
                      "setup": genes["setup"], "punchline": genes["punchline"]})
        mapping[key] = champion["generation"]
    return batch, mapping


def audit_review(archive: dict, batch_bytes: bytes, review: dict) -> dict:
    batch, mapping = make_batch(archive["history"])
    if json.loads(batch_bytes) != batch:
        raise ValueError("Batch does not match archive and sampling seed")
    if review["provenance"]["batch_sha256"] != hashlib.sha256(batch_bytes).hexdigest():
        raise ValueError("Batch digest mismatch")
    totals = {}
    for row in review["assessments"]:
        key = row["id"]
        if key not in mapping or key in totals:
            raise ValueError("Unexpected or duplicate judgment")
        score = Evaluation.parse(row).total
        if row["total"] != score:
            raise ValueError("Incorrect weighted total")
        totals[key] = score
    if set(totals) != set(mapping):
        raise ValueError("Missing judgment")
    early = [totals[key] for key, generation in mapping.items() if generation <= 10]
    late = [totals[key] for key, generation in mapping.items() if generation > len(archive["history"]) - 10]
    return {"sample_size": len(totals), "early_mean": round(mean(early), 4),
            "late_mean": round(mean(late), 4),
            "difference": round(mean(late) - mean(early), 4),
            "best": max(totals, key=totals.get), "generation_map": mapping}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("review_dir", type=Path)
    args = parser.parse_args()
    print(json.dumps(audit_review(
        json.loads(args.archive.read_text()),
        (args.review_dir / "batch.json").read_bytes(),
        json.loads((args.review_dir / "assessments.json").read_text()),
    ), indent=2))


if __name__ == "__main__":
    main()
