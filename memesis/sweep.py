"""Repeat the offline experiment with independent seeds."""
import json
from pathlib import Path
from statistics import mean, pstdev
from .demo import DemoBackend
from .state import new_state, save
from .evolution import evolve
from .metrics import metrics

def sweep(seeds: list[int], generations: int, population: int, out: Path) -> dict:
    if not seeds or len(seeds)>50 or len(set(seeds)) != len(seeds):
        raise ValueError("Supply 1–50 distinct seeds")
    if not 1<=generations<=500:
        raise ValueError("Sweep requires 1–500 generations")
    out.mkdir(parents=True,exist_ok=True)
    rows=[]
    for seed in seeds:
        state=new_state("demo",None,seed,population)
        for _ in range(generations):
            state=evolve(state,DemoBackend())
        save(out/f"seed-{seed}.json",state)
        rows.append({"seed":seed,**metrics(state)})
    result={"backend":"demo","provenance":"Offline scripted fixtures and synthetic judgments. Not AI results.",
            "generations_per_seed":generations,"population":population,"runs":rows,
            "mean_caption_diversity":round(mean(x["mean_caption_diversity"] for x in rows),3),
            "caption_diversity_stddev":round(pstdev(x["mean_caption_diversity"] for x in rows),3)}
    (out/"summary.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    return result
