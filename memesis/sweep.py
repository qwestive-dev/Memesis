"""Repeat Mimbo's actual genetic search with independent seeds."""
import json
from pathlib import Path
from statistics import mean, pstdev

from .mimbo.audit import audit
from .mimbo.engine import new_experiment, next_generation
from .state import save


def sweep(seeds: list[int], generations: int, population: int, out: Path) -> dict:
    if not seeds or len(seeds) > 50 or len(set(seeds)) != len(seeds):
        raise ValueError("Supply 1–50 distinct seeds")
    if not 1 <= generations <= 500:
        raise ValueError("Sweep requires 1–500 generations")
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for seed in seeds:
        state = new_experiment(seed, population)
        for _ in range(generations):
            state = next_generation(state)
        errors = audit(state)
        if errors:
            raise RuntimeError(f"Seed {seed} failed audit: {errors[0]}")
        save(out / f"seed-{seed}.json", state)
        history = state["generations"]
        winners = [g["champion"] for g in history]
        created = {c["id"]: c for g in history for c in g["candidates"]}
        visual_count = len({c["ascii"] for c in created.values()})
        final = history[-1]["evaluations"][winners[-1]]["score"]
        rows.append({
            "seed": seed,
            "candidates_created": len(created),
            "distinct_phenotypes": visual_count,
            "unique_champions": len(set(winners)),
            "champion_changes": sum(a != b for a, b in zip(winners, winners[1:])),
            "final_fitness": final,
        })
    scores = [row["final_fitness"] for row in rows]
    result = {
        "backend": "heuristic",
        "provenance": "Executed Mimbo genetic searches; calculated text fitness, not humor ratings.",
        "generations_per_seed": generations,
        "population": population,
        "runs": rows,
        "mean_final_fitness": round(mean(scores), 4),
        "final_fitness_stddev": round(pstdev(scores), 4),
    }
    (out / "summary.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result
