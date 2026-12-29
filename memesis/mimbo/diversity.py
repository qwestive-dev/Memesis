"""Population diversity and trait frequencies from an existing checkpoint."""

from collections import Counter
from itertools import combinations
from statistics import mean

from .genome import Genome

VISUAL_GENES = ("eyes", "mouth", "pose", "persona")


def diversity_profile(state: dict) -> dict:
    births = {}
    champions = []
    timeline = []
    for generation in state["generations"]:
        candidates = generation["candidates"]
        genomes = [Genome.parse(c["genome"]) for c in candidates]
        winner = next(g for c, g in zip(candidates, genomes)
                      if c["id"] == generation["champion"])
        champions.append(winner)
        for candidate, genome in zip(candidates, genomes):
            births.setdefault(candidate["id"], genome)
        distances = [a.distance(b) for a, b in combinations(genomes, 2)]
        timeline.append({
            "generation": generation["number"],
            "distinct_genomes": len(set(genomes)),
            "distinct_phenotypes": len({g.phenotype() for g in genomes}),
            "distinct_captions": len({(g.setup, g.punchline) for g in genomes}),
            "mean_pairwise_gene_distance": round(mean(distances), 4) if distances else 0.0,
        })

    def counts(genomes, gene):
        # Absence is a trait state, not an omitted observation.
        return dict(sorted(Counter(getattr(g, gene) or "(none)" for g in genomes).items()))

    return {
        "kind": "mimbo-diversity",
        "backend": state["backend"],
        "seed": state["seed"],
        "generations": len(timeline),
        "birth_observations": len(births),
        "champion_round_observations": len(champions),
        "traits": {
            gene: {"births": counts(births.values(), gene), "champion_rounds": counts(champions, gene)}
            for gene in VISUAL_GENES
        },
        "timeline": timeline,
        "mean_pairwise_gene_distance": round(mean(r["mean_pairwise_gene_distance"] for r in timeline), 4)
        if timeline else None,
        "interpretation": "Genome distance counts differing fields (0–6); repeated champions count once per round.",
    }
