"""Check recorded direct language-model evaluations without inventing scores."""
import json
from pathlib import Path
from .genome import Genome
from ..types import Evaluation,WEIGHTS

def audit_pilot(data):
    """Verify weighted calculations and lineage; not the subjective judgments."""
    if data.get("provenance",{}).get("kind")!="direct_llm_assessment":
        raise ValueError("Missing direct assessment provenance")
    known={}
    winner=None
    for n,round_ in enumerate(data["rounds"],1):
        if round_["number"]!=n:
            raise ValueError("Non-contiguous round")
        records=round_["candidates"]
        ids={r["id"] for r in records}
        if len(ids)!=len(records) or (winner and winner not in ids):
            raise ValueError("Duplicate candidate or missing previous winner")
        for c in records:
            g=Genome.parse(c["genome"])
            if c["ascii"]!=g.phenotype():
                raise ValueError("Phenotype mismatch")
            evaluation=Evaluation.parse({"scores":c["scores"],"reason":c["reason"]})
            if c["total"]!=evaluation.total:
                raise ValueError("Weighted score mismatch")
            if c["id"] in known and known[c["id"]]!=g:
                raise ValueError("Incumbent genome modified")
            if c["id"] not in known and any(p not in known for p in c["parents"]):
                raise ValueError("Unexpected parent")
        ranking=sorted(records,key=lambda c:(-c["total"],c["id"]))
        winner=ranking[0]["id"]
        if round_["winner"]!=winner:
            raise ValueError("Winner does not match ranking")
        known.update({c["id"]:Genome.parse(c["genome"]) for c in records})
    return {"rounds":len(data["rounds"]),"unique_candidates":len(known),"evaluations":sum(len(r["candidates"]) for r in data["rounds"]),"winner":winner}

def main():
    import argparse
    p=argparse.ArgumentParser(description="Audit a direct LLM pilot record")
    p.add_argument("path",type=Path)
    args=p.parse_args()
    data=json.loads(args.path.read_text())
    print(json.dumps(audit_pilot(data),indent=2))
if __name__=="__main__":
    main()
