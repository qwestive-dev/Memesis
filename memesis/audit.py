"""Audit saved experiment structure and lineage without calling a model."""
from .types import Meme, Evaluation
from .selection import rank

def audit(state: dict) -> list[str]:
    issues = []
    known = {}
    previous = None
    for expected, record in enumerate(state["generations"], 1):
        try:
            if record["number"] != expected:
                raise ValueError("non-contiguous generation")
            memes = [Meme.from_dict(m) for m in record["memes"]]
            if len(memes) != state["population"] or len({m.id for m in memes}) != len(memes):
                raise ValueError("invalid population size or duplicate IDs")
            fresh = [m for m in memes if m.generation == expected]
            if len(fresh) != record["new_candidates"]:
                raise ValueError("new-candidate count mismatch")
            if previous and (previous not in {m.id for m in memes} or record["previous_champion"] != previous):
                raise ValueError("previous champion missing")
            for m in memes:
                if m.generation == expected:
                    if m.id in known or any(p not in known for p in m.parents):
                        raise ValueError("invalid parent or reused ID")
                elif known.get(m.id) != m:
                    raise ValueError("changed or unknown inherited meme")
            scores = {k: Evaluation.parse(v) for k, v in record["evaluations"].items()}
            for k, v in scores.items():
                if v.total != record["evaluations"][k]["total"]:
                    raise ValueError("stored score mismatch")
            ranking = [m.id for m in rank(memes, scores)]
            if record["ranking"] != ranking or record["champion"] != ranking[0]:
                raise ValueError("ranking mismatch")
            known.update({m.id: m for m in memes})
            previous = record["champion"]
        except (KeyError, TypeError, ValueError) as exc:
            issues.append(f"generation {expected}: {exc}")
    return issues
