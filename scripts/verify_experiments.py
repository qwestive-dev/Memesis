"""Re-run the published policy/island experiments and verify the pairwise ledger."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from random import Random
from itertools import combinations

from memesis.mimbo.benchmark import run_benchmark
from memesis.mimbo.islands import run_islands
from memesis.mimbo.migration_study import compare_migration
from memesis.mimbo.matches import verify_round_robin
from memesis.state import load

ROOT = Path(__file__).resolve().parents[1] / "examples/experiments"


def read(name):
    return json.loads((ROOT / name).read_text())


def verify():
    with TemporaryDirectory() as tmp:
        target = Path(tmp)
        benchmark = run_benchmark([11,22,33],100,8,target/"bench")
        if benchmark != read("policies.json"):
            raise ValueError("Benchmark summary changed")
        islands = run_islands(97,3,100,8,10,target/"islands")
        if islands != read("islands.json"):
            raise ValueError("Island summary changed")
        study = compare_migration([97,197,297,397],3,60,8,10,target/"migration")
        if study != read("migration.json"):
            raise ValueError("Matched migration summary changed")
        rng = Random(909)
        chosen = []
        for i in range(3):
            state = load(target/"islands"/f"island-{i}.json")
            for group in (state["generations"][:20], state["generations"][-20:]):
                g = rng.choice(group)
                c = next(c for c in g["candidates"] if c["id"] == g["champion"])
                chosen.append((i,g["number"],c))
        rng.shuffle(chosen)
        candidates, mapping = {}, {}
        for index,(island,number,c) in enumerate(chosen,1):
            alias = f"M{index}"
            candidates[alias] = {"ascii": c["ascii"], "setup": c["genome"]["setup"],
                                 "punchline": c["genome"]["punchline"]}
            mapping[alias] = {"island":island,"generation":number,"candidate_id":c["id"]}
        pairs = list(combinations(candidates,2))
        rng.shuffle(pairs)
        pairs = [list(reversed(pair)) if rng.random()<.5 else list(pair) for pair in pairs]
        batch = read("pairwise/batch.json")
        if batch != {"seed":909,"candidates":candidates,"pairs":pairs} or mapping != read("pairwise/mapping.json"):
            raise ValueError("Pairwise sample changed")
        result = read("pairwise/judgments.json")
        digest = hashlib.sha256((ROOT/"pairwise/batch.json").read_bytes()).hexdigest()
        if result["provenance"]["batch_sha256"] != digest:
            raise ValueError("Pairwise batch digest mismatch")
        verify_round_robin(batch, result)
    print("Policy summaries, island migrants, matched migration study and pairwise ratings reproduced.")


if __name__ == "__main__":
    verify()
