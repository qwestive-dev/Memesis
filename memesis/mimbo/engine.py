"""Advance the Mimbo population by one generation."""

from random import Random
from typing import TypedDict

from .fitness import evaluate
from .genome import DEFAULT, Genome
from .grammar import fresh, mutate, expanded_fresh, expanded_mutate, controlled_mutate
from .policy import Policy, settings, parents_for_policy
from .panel import rank_evaluations
from .model_backend import MimboModels
from .memory import VERSION as MEMORY_VERSION, recall
from .personality import profile


class Candidate(TypedDict):
    id: str
    birth: int
    genome: dict[str, str]
    ascii: str
    origin: str
    parents: list[str]


class Slot(TypedDict):
    kind: str
    parents: list[Candidate]


def new_experiment(
    seed: int = 42,
    population: int = 8,
    mode: str = "heuristic",
    model: str | None = None,
    policy: Policy | None = None,
) -> dict:
    if not 4 <= population <= 12:
        raise ValueError("Population must be between 4 and 12")
    if mode not in ("heuristic", "model"):
        raise ValueError("Unknown Mimbo backend")

    state = {
        "kind": "mimbo",
        "schema_version": 1,
        "seed": seed,
        "population": population,
        "backend": mode,
        "model": model,
        "generations": [],
    }
    if policy is not None and policy != Policy():
        state["policy"] = policy.to_dict()
    return state


def record(
    genome: Genome,
    generation: int,
    index: int,
    origin: str,
    parents: tuple[str, ...] | list[str] = (),
) -> Candidate:
    return {
        "id": f"mimbo-{generation:05d}-{index:02d}",
        "birth": generation,
        "genome": genome.to_dict(),
        "ascii": genome.phenotype(),
        "origin": origin,
        "parents": list(parents),
    }


def _plan_population(
    previous: dict | None, generation: int, size: int
) -> tuple[list[Candidate], list[Slot]]:
    if previous is None:
        founder = record(DEFAULT, generation, 0, "founder")
        return [founder], [{"kind": "fresh", "parents": []} for _ in range(size - 1)]

    by_id = {candidate["id"]: candidate for candidate in previous["candidates"]}
    winner, runner_up = (by_id[key] for key in previous["ranking"][:2])

    # Keep one incumbent and reserve two slots for gene mixing and exploration.
    # The remaining slots explore small changes to last round's winner.
    slots: list[Slot] = [
        {"kind": "mutation", "parents": [winner]} for _ in range(size - 3)
    ]
    slots.append({"kind": "crossover", "parents": [winner, runner_up]})
    slots.append({"kind": "fresh", "parents": []})
    return [winner], slots


def _spawn_local(slots: list[Slot], rng: Random) -> list[Genome]:
    children = []
    for slot in slots:
        parents = [Genome.parse(parent["genome"]) for parent in slot["parents"]]
        if not parents:
            child = fresh(rng)
        elif len(parents) == 1:
            child = mutate(parents[0], rng)
        else:
            child = parents[0].cross(parents[1], rng)
        children.append(child)
    return children


def _plan_variant(history: list[dict], number: int, size: int, policy: Policy,
                  rng: Random, decision: dict) -> tuple[list[Candidate], list[Slot]]:
    if not history:
        return _plan_population(None, number, size)
    previous = history[-1]
    incumbent = next(c for c in previous["candidates"] if c["id"] == previous["champion"])
    parents = parents_for_policy(previous, rng, policy)
    count_fresh = decision["fresh_slots"]
    count_mutations = max(0, size - 2 - count_fresh)
    slots = [{"kind": "mutation", "parents": [parents[0]]} for _ in range(count_mutations)]
    if size - 1 - count_fresh > count_mutations:
        slots.append({"kind": "crossover", "parents": parents})
    slots.extend({"kind": "fresh", "parents": []} for _ in range(count_fresh))
    return [incumbent], slots


def _spawn_variant(slots: list[Slot], rng: Random, policy: Policy, decision: dict,
                   incumbents: list[Candidate]) -> list[Genome]:
    expanded = policy.gene_pool == "expanded"
    seen = {Genome.parse(c["genome"]) for c in incumbents}
    children = []
    for slot in slots:
        parents = [Genome.parse(parent["genome"]) for parent in slot["parents"]]
        for _ in range(30):
            if not parents:
                child = expanded_fresh(rng) if expanded else fresh(rng)
            elif len(parents) == 1:
                change = expanded_mutate if expanded else controlled_mutate
                child = change(parents[0], rng, decision["mutation_strength"])
            else:
                child = parents[0].cross(parents[1], rng)
                # Crossover can replay an existing parent; try a small repair.
                if child in seen:
                    change = expanded_mutate if expanded else controlled_mutate
                    child = change(child, rng, 1)
            if child not in seen:
                break
        else:
            raise ValueError("Could not generate a distinct genome after 30 attempts")
        seen.add(child)
        children.append(child)
    return children


def _spawn_model(
    slots: list[Slot], previous: dict | None, models: MimboModels, memory: dict | None = None,
    personality: dict | None = None
) -> list[Genome]:
    request = []
    for slot in slots:
        parents = slot["parents"]
        feedback = [] if previous is None else [
            previous["evaluations"][parent["id"]] for parent in parents
        ]
        request.append({
            "kind": slot["kind"],
            "parents": [parent["genome"] for parent in parents],
            "feedback": feedback,
        })
    context = {}
    if memory is not None:
        context["memory"] = memory
    if personality is not None:
        context["personality"] = personality
    return models.generate(request, **context)


def _champion_archive(history: list[dict]) -> list[str]:
    out = []
    for generation in history:
        winner_id = generation["ranking"][0]
        winner = next(c for c in generation["candidates"] if c["id"] == winner_id)
        out.append(Genome.parse(winner["genome"]).text())
    return out


def _blind_batch(
    population: list[Candidate], rng: Random
) -> tuple[list[dict], dict[str, str]]:
    shuffled = list(population)
    rng.shuffle(shuffled)

    # These IDs belong to the judge's batch, not the family tree. In particular,
    # they don't tell the judge which candidate was the incumbent.
    aliases = {}
    batch = []
    for index, candidate in enumerate(shuffled, 1):
        alias = f"c{index}"
        aliases[alias] = candidate["id"]
        batch.append({
            "id": alias,
            "ascii": candidate["ascii"],
            "setup": candidate["genome"]["setup"],
            "punchline": candidate["genome"]["punchline"],
        })
    return batch, aliases


def next_generation(state: dict, models: MimboModels | None = None,
                    migrant: tuple[int, Candidate] | None = None, *, memory: bool = False,
                    personality: bool = False) -> dict:
    if state.get("kind") != "mimbo":
        raise ValueError("Not a Mimbo experiment")
    if (models is None) != (state["backend"] == "heuristic"):
        raise ValueError("Backend does not match experiment")
    if memory and models is None:
        raise ValueError("Evolutionary memory requires a model backend")
    if personality and (models is None or models.gene_pool != "expanded"):
        raise ValueError("Personality development requires expanded model genomes")
    if models is not None and models.identity != state["model"]:
        raise ValueError("Model identity changed")

    history = state["generations"]
    number = len(history) + 1
    # Derive a fresh seed from the round number so resuming does not require
    # saving Python's RNG state.
    rng = Random(state["seed"] + number * 100003)
    previous = history[-1] if history else None
    policy = Policy.from_state(state)
    variant = policy != Policy()
    decision = settings(history, policy, state["population"])
    if variant:
        population, slots = _plan_variant(history, number, state["population"], policy, rng, decision)
    else:
        population, slots = _plan_population(previous, number, state["population"])

    before = models.usage_snapshot() if models is not None else None
    if models is not None:
        genomes = _spawn_model(slots, previous, models, recall(history) if memory else None,
                               profile(history) if personality else None)
    elif variant:
        genomes = _spawn_variant(slots, rng, policy, decision, population)
    else:
        genomes = _spawn_local(slots, rng)
    migration = None
    if migrant is not None:
        if models is not None or not variant or number == 1:
            raise ValueError("Migration requires a local variant search and an existing generation")
        source, candidate = migrant
        incoming = Genome.parse(candidate["genome"])
        # Replace only a fresh challenger, never an incumbent or its child.
        if incoming not in genomes and all(incoming != Genome.parse(c["genome"]) for c in population):
            index = max(i for i, slot in enumerate(slots) if slot["kind"] == "fresh")
            genomes[index] = incoming
            migration = index + 1, {"source_island": source, "source_id": candidate["id"],
                                    "source_generation": number - 1}
    if len(genomes) != len(slots):
        raise ValueError("Generator returned the wrong number of children")
    for index, (genome, slot) in enumerate(zip(genomes, slots), 1):
        child = record(genome, number, index, slot["kind"],
                       [parent["id"] for parent in slot["parents"]])
        if migration is not None and migration[0] == index:
            child["migration"] = migration[1]
        population.append(child)

    if models is None:
        archive = _champion_archive(history)
        evaluations = {
            candidate["id"]: evaluate(Genome.parse(candidate["genome"]), archive)
            for candidate in population
        }
    else:
        batch, aliases = _blind_batch(population, rng)
        scores = models.judge(batch)
        if set(scores) != set(aliases):
            raise ValueError("Incomplete blind judge batch")
        evaluations = {aliases[key]: value for key, value in scores.items()}

    ranking = rank_evaluations(evaluations)
    generation = {
        "number": number,
        "candidates": population,
        "evaluations": evaluations,
        "ranking": ranking,
        "champion": ranking[0],
        "previous": previous["champion"] if previous else None,
    }
    if variant:
        generation["search_decision"] = decision
    if memory:
        generation["memory_version"] = MEMORY_VERSION
    if personality:
        generation["personality"] = profile([*history, generation])
    if before is not None:
        after = models.usage_snapshot()
        generation["model_usage"] = {key: after[key] - before[key] for key in before}
    return {**state, "generations": [*history, generation]}
