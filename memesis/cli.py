import argparse
import json
from pathlib import Path
import sys
import time

from .audit import audit
from .csv_export import export_csv
from .evolution import evolve
from .graph import export_graph
from .metrics import metrics
from .mimbo.cli import add_commands, handle
from .render import render_svg
from .report import export, lineage, source_label, summary
from .split import configured_backend
from .state import load, match_config, new_state, save
from .sweep import sweep
from .terminal import dashboard

EXPORTERS = {
    "csv": export_csv,
    "graph": export_graph,
    "render": render_svg,
    "export": export,
}


def parser() -> argparse.ArgumentParser:
    cli = argparse.ArgumentParser(
        prog="memesis", description="A robot trying to be funny."
    )
    sub = cli.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="Run the original caption experiment")
    run.add_argument("--backend", choices=("model",), default="model")
    run.add_argument("--state", type=Path, default=Path("runs/model.json"))
    run.add_argument("--seed", type=int, default=42)
    run.add_argument("--population", type=int, default=5)
    run.add_argument("--generations", type=int, default=10)
    run.add_argument("--delay", type=float, default=0)
    run.add_argument("--max-model-calls", type=int, default=20)
    run.add_argument("--quiet", action="store_true", help="Print only final summary")

    batch = sub.add_parser("sweep", help="Run multiple Mimbo heuristic searches")
    batch.add_argument("--seeds", type=int, nargs="+", required=True)
    batch.add_argument("--generations", type=int, default=20)
    batch.add_argument("--population", type=int, default=8)
    batch.add_argument("--out", type=Path, required=True)

    for name in ("status", "lineage", "stats", "audit", "terminal", *EXPORTERS):
        command = sub.add_parser(name)
        command.add_argument("--state", type=Path, required=True)
        if name in EXPORTERS:
            command.add_argument("--out", type=Path, required=True)

    add_commands(sub)
    return cli


def _run(args: argparse.Namespace) -> int:
    if not 1 <= args.generations <= 10000 or not 0 <= args.delay <= 86400:
        raise ValueError("Generation count or delay outside permitted bounds")
    if args.backend == "model" and args.generations * 2 > args.max_model_calls:
        raise ValueError("Requested generations exceed --max-model-calls (two calls per generation)")

    backend = configured_backend()
    expected = new_state(backend.name, backend.model, args.seed, args.population)
    state = load(args.state) if args.state.exists() else expected
    match_config(state, expected)

    print(source_label(state))
    for index in range(args.generations):
        state = evolve(state, backend)
        save(args.state, state)
        last = index + 1 == args.generations
        if not args.quiet or last:
            print(summary(state), flush=True)
        if args.delay and not last:
            time.sleep(args.delay)
    return 0


def _inspect(args: argparse.Namespace) -> int:
    state = load(args.state)
    if state.get("kind") == "mimbo":
        raise ValueError("This is a Mimbo checkpoint; use a mimbo-* command")
    if state.get("backend") != "model":
        raise ValueError("Unsupported older checkpoint; start a new model run")

    if args.command == "status":
        print(summary(state))
    elif args.command == "terminal":
        print(dashboard(state))
    elif args.command == "audit":
        issues = audit(state)
        print("\n".join(issues) if issues else "Audit passed: saved history is internally consistent.")
        return int(bool(issues))
    elif args.command == "stats":
        print(source_label(state))
        print(json.dumps(metrics(state), indent=2))
    elif args.command == "lineage":
        print(lineage(state))
    else:
        if args.state.resolve() == args.out.resolve():
            raise ValueError("Export path must differ from state")
        EXPORTERS[args.command](state, args.out)
        print(f"Exported {args.out}")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        if args.command.startswith("mimbo"):
            return handle(args)
        if args.command == "run":
            return _run(args)
        if args.command == "sweep":
            result = sweep(args.seeds, args.generations, args.population, args.out)
            print(json.dumps(result, indent=2))
            return 0
        return _inspect(args)
    except KeyboardInterrupt:
        print("Stopped; completed generations remain saved.", file=sys.stderr)
        return 130
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"memesis: {exc}", file=sys.stderr)
        return 1
