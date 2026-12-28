"""Autonomous evolution: elitism, mutations, crossover, and immigration."""
from .backend import Backend, validate_candidates
from .selection import blind, rank
from .types import Meme

def evolve(state: dict, backend: Backend) -> dict:
    generation = len(state["generations"]) + 1
    seed = state["seed"] + generation * 104729
    size = state["population"]
    previous = state["generations"][-1] if state["generations"] else None
    population = []
    slots = []
    lineage = []
    if previous is None:
        slots = [{"kind": "seed", "parents": []} for _ in range(size)]
        lineage = [() for _ in slots]
    else:
        previous_memes = {m["id"]: Meme.from_dict(m) for m in previous["memes"]}
        champion = previous_memes[previous["champion"]]
        population.append(champion)
        runner = previous_memes[previous["ranking"][1]]
        feedback = previous["evaluations"][champion.id]
        for i in range(size - 1):
            if i == size - 2:
                slots.append({"kind": "fresh", "parents": []})
                lineage.append(())
            elif i == size - 3 and size >= 4:
                slots.append({"kind": "crossover", "parents": [champion.public(), runner.public()],
                              "feedback": feedback})
                lineage.append((champion.id, runner.id))
            else:
                slots.append({"kind": "mutation", "parents": [champion.public()], "feedback": feedback})
                lineage.append((champion.id,))
    generated = validate_candidates(backend.generate(slots, seed), len(slots))
    for i, (candidate, slot, parents) in enumerate(zip(generated, slots, lineage), start=1):
        population.append(Meme(f"g{generation:05d}-m{i:02d}", generation, **candidate,
                               parents=parents, origin=slot["kind"]))
    batch, identities = blind(population, seed + 1)
    judgments = backend.judge(batch, seed + 2)
    if set(judgments) != set(identities):
        raise ValueError("Judge returned incomplete results")
    evaluations = {identities[k]: v for k, v in judgments.items()}
    ranking = rank(population, evaluations)
    record = {"number": generation, "memes": [m.to_dict() for m in population],
              "evaluations": {k: {"scores": v.scores, "reason": v.reason, "total": v.total}
                              for k, v in evaluations.items()},
              "ranking": [m.id for m in ranking], "champion": ranking[0].id,
              "previous_champion": previous["champion"] if previous else None,
              "new_candidates": len(generated)}
    return {**state, "generations": [*state["generations"], record]}
