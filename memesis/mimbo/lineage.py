"""Trace an individual's actual ancestry and calculate mutation outcomes."""
from collections import Counter
from .genome import Genome

def ancestry(state: dict, candidate_id: str | None = None) -> list[dict]:
    if not state["generations"]:
        raise ValueError("No completed generations")
    candidates = {c["id"]: c for g in state["generations"] for c in g["candidates"]}
    root = candidate_id or state["generations"][-1]["champion"]
    if root not in candidates:
        raise ValueError("Candidate is not in the checkpoint")
    pending, visited = [root], set()
    while pending:
        key = pending.pop()
        if key in visited:
            continue
        visited.add(key)
        pending.extend(candidates[key]["parents"])
    return sorted((candidates[key] for key in visited), key=lambda c: (c["birth"], c["id"]))


def mutation_statistics(state: dict) -> dict:
    known = {}
    births, wins, changes = Counter(), Counter(), Counter()
    for generation in state["generations"]:
        for candidate in generation["candidates"]:
            if candidate["id"] in known:
                continue
            origin = "migration" if "migration" in candidate else candidate["origin"]
            births[origin] += 1
            if generation["champion"] == candidate["id"]:
                wins[origin] += 1
            if origin == "mutation":
                parent = known[candidate["parents"][0]]
                before, after = Genome.parse(parent["genome"]), Genome.parse(candidate["genome"])
                for gene in set(before.to_dict()) | set(after.to_dict()):
                    if getattr(before, gene) != getattr(after, gene):
                        changes[gene] += 1
            known[candidate["id"]] = candidate
    return {"births_by_origin": dict(sorted(births.items())),
            "birth_wins_by_origin": dict(sorted(wins.items())),
            "mutated_genes": dict(sorted(changes.items()))}


def mermaid(state: dict, path, candidate_id: str | None = None) -> None:
    rows = ancestry(state, candidate_id)
    root = candidate_id or state["generations"][-1]["champion"]
    lines = [f"# Mimbo ancestry: {root}", "", "```mermaid", "graph TD"]
    for c in rows:
        key = c["id"].replace("-", "_")
        lines.append(f'  {key}["{c["id"]} / {c["origin"]}"]')
        for parent in c["parents"]:
            lines.append(f'  {parent.replace("-", "_")} --> {key}')
    lines.extend(["```", "", "External island migrations are tracked in the source checkpoint.", ""])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
