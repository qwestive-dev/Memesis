"""Mimbo command family."""
from pathlib import Path
from ..state import load, save
from ..split import configured_backend
from .engine import new_experiment, next_generation
from .model_backend import MimboModels
from .audit import audit
from .report import report, svg

def add_commands(sub):
    p=sub.add_parser("mimbo",help="Evolve the original Mimbo character")
    p.add_argument("--state",type=Path,default=Path("runs/mimbo.json"))
    p.add_argument("--backend",choices=("heuristic","model"),default="heuristic")
    p.add_argument("--seed",type=int,default=42)
    p.add_argument("--population",type=int,default=8)
    p.add_argument("--generations",type=int,default=20)
    p.add_argument("--max-model-calls",type=int,default=40)
    for cmd in ("mimbo-show","mimbo-audit","mimbo-render"):
        q=sub.add_parser(cmd)
        q.add_argument("--state",type=Path,required=True)
        if cmd=="mimbo-render":
            q.add_argument("--out",type=Path,required=True)

def handle(args):
    if args.command=="mimbo":
        if not 1<=args.generations<=1000:
            raise ValueError("Mimbo generations must be 1–1000")
        if args.backend=="model" and args.generations*2>args.max_model_calls:
            raise ValueError("Model request budget exceeded")
        models=MimboModels(configured_backend()) if args.backend=="model" else None
        expected=new_experiment(args.seed,args.population,args.backend,models.identity if models else None)
        state=load(args.state) if args.state.exists() else expected
        for key in ("kind","seed","population","backend","model"):
            if state.get(key)!=expected[key]:
                raise ValueError(f"State {key} is incompatible")
        for _ in range(args.generations):
            state=next_generation(state,models)
            save(args.state,state)
        print(report(state))
    else:
        state=load(args.state)
        if state.get("kind")!="mimbo":
            raise ValueError("Not a Mimbo experiment state")
        if args.command=="mimbo-show":
            print(report(state))
        elif args.command=="mimbo-audit":
            errors=audit(state)
            print("\n".join(errors) if errors else "Mimbo audit passed.")
            return 1 if errors else 0
        else:
            if args.out.resolve()==args.state.resolve():
                raise ValueError("Export path must differ from checkpoint")
            svg(state,args.out)
            print(f"Exported {args.out}")
    return 0
