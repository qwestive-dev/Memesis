"""Command-line interface; no HTTP server or web frontend."""
import argparse
import json
from pathlib import Path
import sys
import time
from .demo import DemoBackend
from .split import configured_backend
from .evolution import evolve
from .state import load, save, new_state, match_config
from .metrics import metrics
from .audit import audit
from .csv_export import export_csv
from .graph import export_graph
from .render import render_svg
from .terminal import dashboard
from .sweep import sweep
from .mimbo.cli import add_commands, handle
from .report import summary, lineage, export, source_label

def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="memesis", description="The hunt for AI to find the perfect meme.")
    sub = p.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="Run autonomous generations")
    run.add_argument("--backend", choices=("demo", "model"), default="demo")
    run.add_argument("--state", type=Path, default=Path("runs/demo.json"))
    run.add_argument("--seed", type=int, default=42)
    run.add_argument("--population", type=int, default=5)
    run.add_argument("--generations", type=int, default=10)
    run.add_argument("--delay", type=float, default=0)
    run.add_argument("--max-model-calls", type=int, default=20, help="Maximum model requests per invocation")
    run.add_argument("--quiet", action="store_true", help="Print only final summary")
    batch = sub.add_parser("sweep", help="Run multiple offline simulation seeds")
    batch.add_argument("--seeds", type=int, nargs="+", required=True)
    batch.add_argument("--generations", type=int, default=20)
    batch.add_argument("--population", type=int, default=5)
    batch.add_argument("--out", type=Path, required=True)
    for name in ("status", "lineage", "export", "stats", "audit", "csv", "graph", "render", "terminal"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--state", type=Path, required=True)
        if name in ("export", "csv", "graph", "render"):
            cmd.add_argument("--out", type=Path, required=True)
    add_commands(sub)
    return p

def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        if args.command.startswith("mimbo"):
            return handle(args)
        if args.command == "sweep":
            print(json.dumps(sweep(args.seeds,args.generations,args.population,args.out),indent=2))
        elif args.command == "run":
            if not 1 <= args.generations <= 10000 or not 0 <= args.delay <= 86400:
                raise ValueError("Generation count or delay outside permitted bounds")
            if args.backend == "model" and args.generations * 2 > args.max_model_calls:
                raise ValueError("Requested generations exceed --max-model-calls (two calls per generation)")
            backend = DemoBackend() if args.backend == "demo" else configured_backend()
            expected = new_state(backend.name, backend.model, args.seed, args.population)
            state = load(args.state) if args.state.exists() else expected
            match_config(state, expected)
            print(source_label(state))
            for i in range(args.generations):
                state = evolve(state, backend)
                save(args.state, state)
                if not args.quiet or i+1 == args.generations:
                    print(summary(state), flush=True)
                if i+1 < args.generations and args.delay:
                    time.sleep(args.delay)
        else:
            state = load(args.state)
            if args.command == "status":
                print(summary(state))
            elif args.command == "terminal":
                print(dashboard(state))
            elif args.command == "audit":
                issues = audit(state)
                print("\n".join(issues) if issues else "Audit passed: saved history is internally consistent.")
                return 1 if issues else 0
            elif args.command == "stats":
                print(source_label(state))
                print(json.dumps(metrics(state), indent=2))
            elif args.command == "lineage":
                print(lineage(state))
            else:
                if args.state.resolve() == args.out.resolve():
                    raise ValueError("Export path must differ from state")
                {"csv": export_csv, "graph": export_graph, "render": render_svg, "export": export}[args.command](state, args.out)
                print(f"Exported {args.out}")
        return 0
    except KeyboardInterrupt:
        print("Stopped; completed generations remain saved.", file=sys.stderr)
        return 130
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"memesis: {exc}", file=sys.stderr)
        return 1
