"""Reproducible blinding, selection and ancestry helpers."""
import random
from .types import Meme, Evaluation

def blind(population: list[Meme], seed: int) -> tuple[list[dict], dict[str, str]]:
    candidates = list(population)
    rng = random.Random(seed)
    rng.shuffle(candidates)
    pairs = {}
    batch = []
    for i, candidate in enumerate(candidates):
        opaque = f"candidate-{i+1}"
        pairs[opaque] = candidate.id
        batch.append({"id": opaque, "content": candidate.public()})
    return batch, pairs

def rank(population: list[Meme], evaluations: dict[str, Evaluation]) -> list[Meme]:
    if len({m.id for m in population}) != len(population) or set(evaluations) != {m.id for m in population}:
        raise ValueError("Evaluation coverage does not match population")
    # Stable ID tie-breaker: deterministic even if provider output is reordered.
    return sorted(population, key=lambda m: (-evaluations[m.id].total, m.id))
