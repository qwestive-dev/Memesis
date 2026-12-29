"""Reconstruct phenotype, parent references, and heuristic fitness."""
from .genome import Genome
from .fitness import evaluate
import math

def audit(state):
    known={}
    archive=[]
    previous=None
    issues=[]
    if state.get("kind")!="mimbo":
        return ["Not a Mimbo experiment"]
    for n,g in enumerate(state["generations"],1):
        try:
            if g["number"]!=n or len(g["candidates"])!=state["population"]:
                raise ValueError("Generation numbering or population mismatch")
            candidates={c["id"]:c for c in g["candidates"]}
            if len(candidates)!=state["population"] or set(candidates)!=set(g["evaluations"]):
                raise ValueError("Candidate/evaluation IDs mismatch")
            if previous and (previous not in candidates or g["previous"]!=previous):
                raise ValueError("Previous champion missing")
            for key,c in candidates.items():
                genome=Genome.parse(c["genome"])
                if genome.phenotype()!=c["ascii"]:
                    raise ValueError("Phenotype does not match genes")
                if c["birth"]==n:
                    if key in known or any(p not in known for p in c["parents"]):
                        raise ValueError("Invalid or reused lineage ID")
                elif known.get(key)!=c:
                    raise ValueError("Inherited candidate changed")
                e=g["evaluations"][key]
                if not isinstance(e["score"],(int,float)) or not math.isfinite(e["score"]) or not 0<=e["score"]<=100:
                    raise ValueError("Invalid fitness score")
                if state["backend"]=="heuristic" and e!=evaluate(genome,archive):
                    raise ValueError("Fitness cannot be reproduced")
            ranking=sorted(candidates,key=lambda k:(-g["evaluations"][k]["score"],k))
            if ranking!=g["ranking"] or ranking[0]!=g["champion"]:
                raise ValueError("Winner or ranking mismatch")
            previous=g["champion"]
            archive.append(Genome.parse(candidates[previous]["genome"]).text())
            known.update(candidates)
        except (ValueError,KeyError,TypeError) as exc:
            issues.append(f"generation {n}: {exc}")
    return issues
