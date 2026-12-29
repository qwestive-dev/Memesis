"""Compare search policies at a fixed population, seeds and fitness function."""
from statistics import mean
from .audit import audit
from .engine import new_experiment, next_generation
from .fitness import evaluate
from .genome import Genome
from .policy import Policy, STRATEGIES
from .statistics import summarize
from ..state import save


def run_benchmark(seeds: list[int], generations: int, population: int, out,
                  strategies: tuple[str, ...] = STRATEGIES) -> dict:
    if not 1 <= len(seeds) <= 20 or len(seeds) != len(set(seeds)):
        raise ValueError("Provide 1–20 distinct seeds")
    if not 2 <= generations <= 500 or not strategies or len(set(strategies)) != len(strategies):
        raise ValueError("Invalid benchmark configuration")
    # Fixed out-of-run reference corpus. All policies get the same reference.
    reference = next_generation(new_experiment(-999, 8))
    fixed = [Genome.parse(c["genome"]).text() for c in reference["generations"][0]["candidates"]]
    rows = []
    for strategy in strategies:
        policy = Policy(strategy, "classic")
        for seed in seeds:
            state = new_experiment(seed, population, policy=policy)
            for _ in range(generations):
                state = next_generation(state)
            errors = audit(state)
            if errors:
                raise RuntimeError(errors[0])
            last = state["generations"][-1]
            champion = next(c for c in last["candidates"] if c["id"] == last["champion"])
            reference_score = evaluate(Genome.parse(champion["genome"]), fixed)["score"]
            save(out / f"{strategy}-{seed}.json", state)
            rows.append({"strategy": strategy, "seed": seed,
                         "fixed_reference_fitness": reference_score, **summarize(state)})
    summary = []
    for strategy in strategies:
        subset = [r for r in rows if r["strategy"] == strategy]
        summary.append({"strategy": strategy,
                        "mean_reference_fitness": round(mean(r["fixed_reference_fitness"] for r in subset), 4),
                        "mean_distinct_captions": round(mean(r["distinct_captions"] for r in subset), 2),
                        "mean_distinct_phenotypes": round(mean(r["distinct_phenotypes"] for r in subset), 2)})
    result = {"kind": "policy-benchmark", "generations": generations, "population": population,
              "seeds": seeds, "reference": fixed, "rows": rows, "summary": summary,
              "score_source": "calculated fitness; no model or human humor judgments"}
    save(out / "summary.json", result)
    return result
