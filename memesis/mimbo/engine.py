"""Genuine genome evolution and selectable local or model-based evaluation."""
from random import Random
from .genome import DEFAULT, Genome
from .grammar import fresh, mutate
from .fitness import evaluate

def new_experiment(seed=42,population=8,mode="heuristic",model=None):
    if mode not in ("heuristic","model") or not 4<=population<=12:
        raise ValueError("Mimbo population must be 4–12; mode must be heuristic or model")
    return {"kind":"mimbo","schema_version":1,"seed":seed,"population":population,
            "backend":mode,"model":model,"generations":[]}

def record(genome,generation,index,origin,parents=()):
    return {"id":f"mimbo-{generation:05d}-{index:02d}","birth":generation,
            "genome":genome.to_dict(),"ascii":genome.phenotype(),"origin":origin,"parents":list(parents)}

def next_generation(state,models=None):
    if state.get("kind")!="mimbo":
        raise ValueError("Not a Mimbo experiment state")
    if (models is None)!=(state["backend"]=="heuristic"):
        raise ValueError("Backend does not match experiment")
    if models is not None and models.identity!=state["model"]:
        raise ValueError("Model identity changed")
    n=len(state["generations"])+1
    rng=Random(state["seed"]+n*100003)
    size=state["population"]
    previous=state["generations"][-1] if n>1 else None
    population=[]
    slots=[]
    if previous is None:
        population=[record(DEFAULT,n,0,"founder")]
        slots=[{"kind":"fresh","parents":[]} for _ in range(size-1)]
    else:
        lookup={item["id"]:item for item in previous["candidates"]}
        winner=lookup[previous["ranking"][0]]
        second=lookup[previous["ranking"][1]]
        population=[winner]
        for i in range(size-1):
            if i==size-2:
                slots.append({"kind":"fresh","parents":[]})
            elif i==size-3:
                slots.append({"kind":"crossover","parents":[winner,second]})
            else:
                slots.append({"kind":"mutation","parents":[winner]})
    if models:
        request=[{"kind":s["kind"],"parents":[p["genome"] for p in s["parents"]],
                  "feedback":[previous["evaluations"][p["id"]] for p in s["parents"]] if previous else []}
                 for s in slots]
        genomes=models.generate(request)
    else:
        genomes=[]
        for slot in slots:
            parents=[Genome.parse(p["genome"]) for p in slot["parents"]]
            g=(fresh(rng) if not parents else mutate(parents[0],rng) if len(parents)==1
               else parents[0].cross(parents[1],rng))
            genomes.append(g)
    for i,(g,slot) in enumerate(zip(genomes,slots),1):
        population.append(record(g,n,i,slot["kind"],[p["id"] for p in slot["parents"]]))
    if len(population)!=size:
        raise ValueError("Invalid population size")
    archive=[]
    for gen in state["generations"]:
        winner=next(x for x in gen["candidates"] if x["id"]==gen["ranking"][0])
        archive.append(Genome.parse(winner["genome"]).text())
    if models:
        shuffled=list(population)
        rng.shuffle(shuffled)
        lookup={f"c{i+1}":x["id"] for i,x in enumerate(shuffled)}
        blinded=[{"id":f"c{i+1}","ascii":x["ascii"],"setup":x["genome"]["setup"],
                  "punchline":x["genome"]["punchline"]} for i,x in enumerate(shuffled)]
        scored=models.judge(blinded)
        if set(scored)!=set(lookup):
            raise ValueError("Incomplete blind judge batch")
        evaluations={lookup[k]:v for k,v in scored.items()}
    else:
        evaluations={c["id"]:evaluate(Genome.parse(c["genome"]),archive) for c in population}
    ranking=sorted(evaluations,key=lambda k:(-evaluations[k]["score"],k))
    generation={"number":n,"candidates":population,"evaluations":evaluations,"ranking":ranking,
                "champion":ranking[0],"previous":previous["champion"] if previous else None}
    return {**state,"generations":[*state["generations"],generation]}
