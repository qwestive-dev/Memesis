"""Check the direct LLM pilot's records, not the validity of its opinions."""

import argparse
import json
from pathlib import Path

from .genome import Genome
from ..types import Evaluation


def audit_pilot(data: dict) -> dict:
    if data.get("provenance", {}).get("kind") != "direct_llm_assessment":
        raise ValueError("Missing direct assessment provenance")

    known = {}
    winner = None
    rounds = data["rounds"]
    for number, round_ in enumerate(rounds, 1):
        if round_["number"] != number:
            raise ValueError("Non-contiguous round")

        records = round_["candidates"]
        ids = {record["id"] for record in records}
        if not records or len(ids) != len(records) or (winner and winner not in ids):
            raise ValueError("Duplicate candidate or missing previous winner")

        for candidate in records:
            key = candidate["id"]
            genome = Genome.parse(candidate["genome"])
            if candidate["ascii"] != genome.phenotype():
                raise ValueError("Phenotype mismatch")
            evaluation = Evaluation.parse({
                "scores": candidate["scores"],
                "reason": candidate["reason"],
            })
            if candidate["total"] != evaluation.total:
                raise ValueError("Weighted score mismatch")

            if key in known and known[key] != genome:
                raise ValueError("Incumbent genome modified")
            if key not in known and any(parent not in known for parent in candidate["parents"]):
                raise ValueError("Unexpected parent")

        ranking = sorted(records, key=lambda candidate: (-candidate["total"], candidate["id"]))
        winner = ranking[0]["id"]
        if round_["winner"] != winner:
            raise ValueError("Winner does not match ranking")
        known.update({candidate["id"]: Genome.parse(candidate["genome"]) for candidate in records})

    return {
        "rounds": len(rounds),
        "unique_candidates": len(known),
        "evaluations": sum(len(round_["candidates"]) for round_ in rounds),
        "winner": winner,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit a direct LLM pilot record")
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    data = json.loads(args.path.read_text(encoding="utf-8"))
    print(json.dumps(audit_pilot(data), indent=2))


if __name__ == "__main__":
    main()
