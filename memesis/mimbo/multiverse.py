"""Run three Mimbo lineages and collect their final champions."""

from pathlib import Path

from .islands import run_islands, winner
from ..state import load, save


def multiverse(out: Path, seed: int = 42, generations: int = 20) -> dict:
    summary = run_islands(seed, 3, generations, 8, 5, out)
    champions = []
    for row in summary["rows"]:
        state = load(out / f"island-{row['island']}.json")
        candidate = winner(state)
        champions.append({
            "world": row["island"] + 1,
            "seed": row["seed"],
            "id": candidate["id"],
            "genome": candidate["genome"],
            "ascii": candidate["ascii"],
            "fitness": row["latest_champion_fitness"],
            "migrations": row["migrations"],
            "candidates_created": row["candidates_created"],
        })
    result = {"kind": "mimbo-multiverse", "generations_per_world": generations,
              "score_source": "calculated local fitness; not humor ratings",
              "champions": champions}
    save(out / "champions.json", result)
    return result
