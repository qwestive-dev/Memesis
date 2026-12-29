"""Check checkpoints without contacting a provider."""

import math

from .fitness import evaluate
from .genome import Genome
from ..types import Evaluation
from .panel import audit_panel, rank_evaluations


def audit(state: dict) -> list[str]:
    if state.get("kind") != "mimbo":
        return ["Not a Mimbo experiment"]

    if state.get("backend") not in ("heuristic", "model"):
        return ["Unknown Mimbo backend"]

    known = {}
    archive = []
    previous = None
    issues = []
    for number, generation in enumerate(state["generations"], 1):
        try:
            population = generation["candidates"]
            if generation["number"] != number or len(population) != state["population"]:
                raise ValueError("Generation numbering or population mismatch")
            candidates = {candidate["id"]: candidate for candidate in population}
            scores = generation["evaluations"]
            if len(candidates) != len(population) or set(candidates) != set(scores):
                raise ValueError("Candidate/evaluation IDs mismatch")
            if generation["previous"] != previous or (previous and previous not in candidates):
                raise ValueError("Previous champion missing or inconsistent")

            # Mutations refer to historical IDs. An incumbent is the same object
            # carried forward, not a fresh candidate that happens to look alike.
            for key, candidate in candidates.items():
                genome = Genome.parse(candidate["genome"])
                if genome.phenotype() != candidate["ascii"]:
                    raise ValueError("Phenotype does not match genes")
                if candidate["birth"] == number:
                    if key in known or any(parent not in known for parent in candidate["parents"]):
                        raise ValueError("Invalid or reused lineage ID")
                    expected_parent_count = {
                        "founder": 0, "fresh": 0, "mutation": 1, "crossover": 2,
                    }.get(candidate["origin"])
                    if expected_parent_count is None or len(candidate["parents"]) != expected_parent_count:
                        raise ValueError("Invalid origin or parent count")
                elif known.get(key) != candidate:
                    raise ValueError("Inherited candidate changed")

                evaluation = scores[key]
                score = evaluation["score"]
                if type(score) not in (int, float) or not math.isfinite(score) or not 0 <= score <= 100:
                    raise ValueError("Invalid fitness score")
                if state["backend"] == "heuristic":
                    if evaluation != evaluate(genome, archive):
                        raise ValueError("Fitness cannot be reproduced")
                else:
                    recorded = Evaluation.parse({
                        "scores": evaluation["components"],
                        "reason": evaluation["reason"],
                    })
                    if score != round(recorded.total * 10, 4):
                        raise ValueError("Model evaluation total does not match components")

            if state["backend"] == "model":
                audit_panel(scores)
            ranking = rank_evaluations(scores)
            if ranking != generation["ranking"] or ranking[0] != generation["champion"]:
                raise ValueError("Winner or ranking mismatch")
            previous = generation["champion"]
            archive.append(Genome.parse(candidates[previous]["genome"]).text())
            known.update(candidates)
        except (ValueError, KeyError, TypeError, IndexError, AttributeError) as exc:
            issues.append(f"generation {number}: {exc}")
    return issues
