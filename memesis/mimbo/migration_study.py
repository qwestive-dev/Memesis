"""Matched rings, differing only in whether migration is enabled."""

from statistics import mean
from pathlib import Path

from .engine import new_experiment, next_generation
from .fitness import evaluate
from .genome import Genome
from .islands import evolve_islands, island_rows, winner
from ..state import save


def compare_migration(seeds: list[int], count: int, generations: int,
                      population: int, interval: int, out: Path) -> dict:
    if not 2 <= count <= 8 or not 2 <= generations <= 500 or not 4 <= population <= 12:
        raise ValueError("Choose 2–8 islands, 2–500 generations, and 4–12 candidates")
    if not 1 <= len(seeds) <= 20 or len({seed+i for seed in seeds for i in range(count)}) != len(seeds)*count:
        raise ValueError("Choose 1–20 nonoverlapping groups of seeds")
    if not 2 <= interval < generations:
        raise ValueError("Migration interval must leave time for at least one migration")
    reference_state = next_generation(new_experiment(-999, 8))
    reference = [Genome.parse(c["genome"]).text()
                 for c in reference_state["generations"][0]["candidates"]]
    rows = []
    groups = []
    for seed in seeds:
        arms = {}
        for name, period in (("control", None), ("migration", interval)):
            states = evolve_islands(seed, count, generations, population, period)
            details = island_rows(states)
            for index, (state, row) in enumerate(zip(states, details)):
                row["fixed_reference_fitness"] = evaluate(
                    Genome.parse(winner(state)["genome"]), reference
                )["score"]
                save(out / f"{seed}" / name / f"island-{index}.json", state)
            arms[name] = details
        # The island is paired by seed; groups are the independent units, not
        # each individual candidate or interacting island.
        for control, migration in zip(arms["control"], arms["migration"]):
            rows.append({
                "group_seed": seed,
                "island": control["island"],
                "seed": control["seed"],
                "control": control,
                "migration": migration,
                "reference_delta": round(migration["fixed_reference_fitness"] -
                                         control["fixed_reference_fitness"], 4),
                "caption_delta": migration["distinct_captions"] - control["distinct_captions"],
            })
        pairs = rows[-count:]
        groups.append({
            "seed": seed,
            "control_reference_mean": round(mean(r["control"]["fixed_reference_fitness"] for r in pairs), 4),
            "migration_reference_mean": round(mean(r["migration"]["fixed_reference_fitness"] for r in pairs), 4),
            "reference_delta": round(mean(r["reference_delta"] for r in pairs), 4),
            "caption_delta": round(mean(r["caption_delta"] for r in pairs), 4),
            "migrations": sum(r["migration"]["migrations"] for r in pairs),
            "migration_wins_at_birth": sum(r["migration"]["migration_wins_at_birth"] for r in pairs),
        })
    result = {
        "kind": "matched-migration-study",
        "seeds": seeds,
        "islands_per_ring": count,
        "generations": generations,
        "population": population,
        "interval": interval,
        "reference": reference,
        "rows": rows,
        "groups": groups,
        "summary": {
            "mean_reference_delta": round(mean(g["reference_delta"] for g in groups), 4),
            "mean_caption_delta": round(mean(g["caption_delta"] for g in groups), 4),
            "positive_groups": sum(g["reference_delta"] > 0 for g in groups),
            "negative_groups": sum(g["reference_delta"] < 0 for g in groups),
            "tied_groups": sum(g["reference_delta"] == 0 for g in groups),
            "migrations": sum(g["migrations"] for g in groups),
            "migration_wins_at_birth": sum(g["migration_wins_at_birth"] for g in groups),
        },
        "score_source": "calculated local fitness; not humor ratings",
    }
    save(out / "summary.json", result)
    return result
