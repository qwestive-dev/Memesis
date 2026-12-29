"""Synchronous populations with recorded ring migrations."""
from .audit import audit
from .engine import new_experiment, next_generation
from .policy import Policy
from .statistics import summarize
from ..state import save


def winner(state: dict, index: int = -1) -> dict:
    generation = state["generations"][index]
    return next(c for c in generation["candidates"] if c["id"] == generation["champion"])


def audit_migrations(states: list[dict]) -> list[str]:
    errors = []
    for i, state in enumerate(states):
        errors.extend(f"island {i}: {e}" for e in audit(state))
        for generation in state["generations"]:
            for candidate in generation["candidates"]:
                marker = candidate.get("migration")
                if marker is None or candidate["birth"] != generation["number"]:
                    continue
                try:
                    source = marker["source_island"]
                    number = marker["source_generation"]
                    if not 0 <= source < len(states) or source == i or number != generation["number"] - 1:
                        raise ValueError("Invalid migration source")
                    donor = winner(states[source], number - 1)
                    if candidate["origin"] != "fresh" or candidate["parents"] or donor["id"] != marker["source_id"] or donor["genome"] != candidate["genome"]:
                        raise ValueError("Migration does not match donor")
                except (ValueError, KeyError, IndexError, TypeError) as exc:
                    errors.append(f"island {i} generation {generation['number']}: {exc}")
    return errors


def evolve_islands(seed: int, count: int, generations: int, population: int,
                   interval: int | None) -> list[dict]:
    """Run a ring; None is the matched control with no migration."""
    if not 2 <= count <= 8 or not 2 <= generations <= 500:
        raise ValueError("Choose 2–8 islands and 2–500 generations")
    if interval is not None and not 2 <= interval <= generations:
        raise ValueError("Invalid migration interval")
    states = [new_experiment(seed + i, population, policy=Policy("adaptive", "expanded")) for i in range(count)]
    for number in range(1, generations + 1):
        migrate = interval is not None and number > 1 and (number - 1) % interval == 0
        # Read donors from a frozen prior generation, not a partially updated ring.
        donors = [winner(state) for state in states] if migrate else []
        next_states = []
        for index, state in enumerate(states):
            source = (index - 1) % count
            immigrant = (source, donors[source]) if migrate else None
            next_states.append(next_generation(state, migrant=immigrant))
        states = next_states
    errors = audit_migrations(states)
    if errors:
        raise RuntimeError(errors[0])
    return states


def island_rows(states: list[dict]) -> list[dict]:
    rows = []
    for i, state in enumerate(states):
        markers = [c for g in state["generations"] for c in g["candidates"]
                   if c["birth"] == g["number"] and "migration" in c]
        wins = sum(any(c["id"] == g["champion"] and c["birth"] == g["number"] and "migration" in c
                       for c in g["candidates"]) for g in state["generations"])
        rows.append({"island": i, "seed": state["seed"], "migrations": len(markers),
                     "migration_wins_at_birth": wins, **summarize(state)})
    return rows


def run_islands(seed: int, count: int, generations: int, population: int,
                interval: int, out) -> dict:
    states = evolve_islands(seed, count, generations, population, interval)
    for i, state in enumerate(states):
        save(out / f"island-{i}.json", state)
    result = {"kind": "mimbo-islands", "interval": interval, "rows": island_rows(states),
              "score_source": "calculated local fitness"}
    save(out / "summary.json", result)
    return result
