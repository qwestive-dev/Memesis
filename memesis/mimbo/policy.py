"""Adaptive and control search policies. Classic search stays byte-reproducible."""
from dataclasses import asdict, dataclass
from random import Random

STRATEGIES = ("classic", "adaptive", "tournament", "fresh")
GENE_POOLS = ("classic", "expanded")


@dataclass(frozen=True)
class Policy:
    strategy: str = "classic"
    gene_pool: str = "classic"

    def __post_init__(self):
        if self.strategy not in STRATEGIES or self.gene_pool not in GENE_POOLS:
            raise ValueError("Unknown search strategy or gene pool")

    @classmethod
    def from_state(cls, state: dict) -> "Policy":
        raw = state.get("policy", {})
        if not isinstance(raw, dict) or set(raw) - {"strategy", "gene_pool"}:
            raise ValueError("Invalid search policy")
        return cls(**raw)

    def to_dict(self) -> dict:
        return asdict(self)


def settings(history: list[dict], policy: Policy, size: int) -> dict:
    """Decide exploration before seeing the next population."""
    if policy.strategy == "fresh":
        return {"fresh_slots": size - 1, "mutation_strength": 1, "reason": "fresh challenger control"}
    if policy.strategy != "adaptive" or not history:
        return {"fresh_slots": 1, "mutation_strength": 2, "reason": policy.strategy}
    previous = history[-1]
    captions = {(c["genome"]["setup"], c["genome"]["punchline"]) for c in previous["candidates"]}
    recent = history[-3:]
    stalled = len(recent) == 3 and len({g["champion"] for g in recent}) == 1
    crowded = len(captions) / size < .65
    # Keep the incumbent even at a restart, so it has to earn survival again.
    restart = (len(history) + 1) % 25 == 0
    if restart:
        return {"fresh_slots": size - 1, "mutation_strength": 3, "reason": "periodic diversity reset"}
    if stalled or crowded:
        return {"fresh_slots": min(size - 2, max(2, size // 2)), "mutation_strength": 3,
                "reason": "stagnation or low caption diversity"}
    return {"fresh_slots": 1, "mutation_strength": 2, "reason": "normal exploration"}


def parents_for_policy(previous: dict, rng: Random, policy: Policy) -> list[dict]:
    candidates = {c["id"]: c for c in previous["candidates"]}
    ranked = [candidates[key] for key in previous["ranking"]]
    if policy.strategy != "tournament":
        return ranked[:2]
    # Tournament parents are selected from two random groups by current rank.
    rank = {key: index for index, key in enumerate(previous["ranking"])}
    first = min(rng.sample(ranked, min(3, len(ranked))), key=lambda c: rank[c["id"]])
    rest = [c for c in ranked if c["id"] != first["id"]]
    second = min(rng.sample(rest, min(3, len(rest))), key=lambda c: rank[c["id"]])
    return [first, second]
