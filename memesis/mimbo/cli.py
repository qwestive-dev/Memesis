from argparse import Namespace
import json
import os
import sys
from pathlib import Path

from ..split import configured_backend, SplitBackend
from ..model import ModelBackend
from ..state import load, save
from .audit import audit
from .replay import verify_replay
from .engine import new_experiment, next_generation
from .model_backend import MimboModels
from .matches import sample_champions, run_matches
from .islands import run_islands
from .migration_study import compare_migration
from .multiverse import multiverse
from .benchmark import run_benchmark
from .lineage import mermaid, mutation_statistics
from .config import apply_config
from .policy import Policy, STRATEGIES, GENE_POOLS
from .report import compact_dashboard, history_csv, population_report, report, svg
from .statistics import summarize
from .diversity import diversity_profile
from .gallery import gallery_svg
from .dna import dna_index, dna_profile
from .dna_card import dna_svg


def add_commands(sub) -> None:
    run = sub.add_parser("mimbo", help="Evolve Mimbo")
    run.add_argument("--config", type=Path, help="JSON run settings; CLI flags override the file")
    run.add_argument("--state", type=Path)
    run.add_argument("--backend", choices=("heuristic", "model"))
    run.add_argument("--seed", type=int)
    run.add_argument("--population", type=int)
    run.add_argument("--strategy", choices=STRATEGIES)
    run.add_argument("--gene-pool", choices=GENE_POOLS)
    run.add_argument("--progress", action="store_true", default=None, help="Print a checkpoint line per generation")
    run.add_argument("--generations", type=int)
    run.add_argument("--max-model-calls", type=int)
    run.add_argument("--dashboard", action="store_true", default=None, help="Print a compact population each round")

    bench = sub.add_parser("mimbo-benchmark", help="Compare search strategies against a common reference")
    bench.add_argument("--seeds", type=int, nargs="+", default=[11, 22, 33])
    bench.add_argument("--generations", type=int, default=100)
    bench.add_argument("--population", type=int, default=8)
    bench.add_argument("--out", type=Path, required=True)

    islands = sub.add_parser("mimbo-islands", help="Run multiple evolving populations with migration")
    islands.add_argument("--seed", type=int, default=42)
    islands.add_argument("--islands", type=int, default=3)
    islands.add_argument("--population", type=int, default=8)
    islands.add_argument("--generations", type=int, default=30)
    islands.add_argument("--interval", type=int, default=10)
    islands.add_argument("--out", type=Path, required=True)

    worlds = sub.add_parser("mimbo-multiverse", help="Evolve three worlds and reveal their champions")
    worlds.add_argument("--out", type=Path, default=Path("runs/multiverse"))
    worlds.add_argument("--seed", type=int, default=42)
    worlds.add_argument("--generations", type=int, default=20)

    migration = sub.add_parser("mimbo-migration-study", help="Compare migrating and isolated populations")
    migration.add_argument("--seeds", type=int, nargs="+", default=[97, 197, 297, 397])
    migration.add_argument("--islands", type=int, default=3)
    migration.add_argument("--population", type=int, default=8)
    migration.add_argument("--generations", type=int, default=60)
    migration.add_argument("--interval", type=int, default=10)
    migration.add_argument("--out", type=Path, required=True)

    dna = sub.add_parser("mimbo-dna", help="Inspect a candidate genome and birth fingerprint")
    dna.add_argument("--state", type=Path, required=True)
    pick = dna.add_mutually_exclusive_group()
    pick.add_argument("--candidate", help="Candidate ID (default: latest champion)")
    pick.add_argument("--generation", type=int, help="Champion at this generation")
    dna.add_argument("--out", type=Path, help="Export the full profile as JSON")
    dna.add_argument("--card", type=Path, help="Export a genome card as SVG")

    registry = sub.add_parser("mimbo-dna-index", help="Export every recorded birth and champion fingerprint")
    registry.add_argument("--state", type=Path, required=True)
    registry.add_argument("--out", type=Path, required=True)

    for name, help_text in (
        ("mimbo-show", "Inspect a generation’s champion"),
        ("mimbo-audit", "Check the family tree and stored scores"),
        ("mimbo-replay", "Reproduce a local checkpoint from its seed"),
        ("mimbo-render", "Export a champion as SVG"),
        ("mimbo-gallery", "Export a chronological champion contact sheet"),
        ("mimbo-history", "Export the champion timeline as CSV"),
        ("mimbo-stats", "Summarize the recorded experiment"),
        ("mimbo-diversity", "Measure gene diversity and trait frequencies"),
        ("mimbo-population", "Inspect every competitor in a generation"),
        ("mimbo-duel", "Run model-judged round robin and Elo ratings"),
        ("mimbo-lineage", "Export an individual family tree"),
        ("mimbo-mutations", "Summarize inherited mutations and wins at birth"),
        ("mimbo-dashboard", "Show a compact two-column population view"),
    ):
        command = sub.add_parser(name, help=help_text)
        command.add_argument("--state", type=Path, required=True)
        if name in ("mimbo-show", "mimbo-render", "mimbo-population", "mimbo-dashboard"):
            command.add_argument("--generation", type=int, help="Generation number (default: latest)")
        if name in ("mimbo-render", "mimbo-history", "mimbo-duel", "mimbo-lineage", "mimbo-gallery"):
            command.add_argument("--out", type=Path, required=True)
        if name == "mimbo-gallery":
            command.add_argument("--count", type=int, default=6)
        if name == "mimbo-lineage":
            command.add_argument("--candidate", help="Candidate ID (default: latest champion)")
        if name == "mimbo-duel":
            command.add_argument("--count", type=int, default=4)
            command.add_argument("--seed", type=int, default=42)
            command.add_argument("--max-model-calls", type=int, default=6)


def _run(args: Namespace) -> int:
    args = apply_config(args)
    if not 1 <= args.generations <= 1000:
        raise ValueError("Mimbo generations must be 1–1000")
    models = None
    if args.backend == "model":
        extra_names = [name.strip() for name in os.getenv("MEMESIS_PANEL_MODELS", "").split(",") if name.strip()]
        if args.generations * (2 + len(extra_names)) > args.max_model_calls:
            raise ValueError("Model request budget exceeded")
        backend = configured_backend()
        primary = backend.evaluator if isinstance(backend, SplitBackend) else backend
        extras = [ModelBackend(primary.endpoint, name, primary.api_key, primary.timeout) for name in extra_names]
        models = MimboModels(backend, extras, args.gene_pool)
    expected = new_experiment(
        args.seed, args.population, args.backend, models.identity if models else None,
        Policy(args.strategy, args.gene_pool)
    )
    state = load(args.state) if args.state.exists() else expected
    for key in ("kind", "seed", "population", "backend", "model", "policy"):
        if state.get(key) != expected.get(key):
            raise ValueError(f"State {key} is incompatible")

    # Checkpoint after every successful round. A failed model call should not
    # prevent a later run from picking up at the last complete generation.
    for _ in range(args.generations):
        state = next_generation(state, models)
        save(args.state, state)
        if args.dashboard:
            print(compact_dashboard(state, color=sys.stdout.isatty()), flush=True)
        elif args.progress:
            generation = state["generations"][-1]
            score = generation["evaluations"][generation["champion"]]["score"]
            print(f"GEN {generation['number']:05d} | {generation['champion']} | {score:.2f}/100", flush=True)
    print(report(state))
    return 0


def handle(args: Namespace) -> int:
    if args.command == "mimbo":
        return _run(args)
    if args.command == "mimbo-benchmark":
        print(json.dumps(run_benchmark(args.seeds, args.generations, args.population, args.out), indent=2))
        return 0
    if args.command == "mimbo-islands":
        print(json.dumps(run_islands(args.seed, args.islands, args.generations,
                                     args.population, args.interval, args.out), indent=2))
        return 0
    if args.command == "mimbo-multiverse":
        result = multiverse(args.out, args.seed, args.generations)
        for champion in result["champions"]:
            print(f"WORLD {champion['world']} / {champion['fitness']:.2f} local fitness")
            print(champion["ascii"], champion["genome"]["setup"], champion["genome"]["punchline"], sep="\n")
        return 0
    if args.command == "mimbo-migration-study":
        result = compare_migration(args.seeds, args.islands, args.generations,
                                   args.population, args.interval, args.out)
        print(json.dumps(result["summary"], indent=2))
        return 0
    state = load(args.state)
    if state.get("kind") != "mimbo":
        raise ValueError("Not a Mimbo experiment state")

    if args.command == "mimbo-dna-index":
        if args.out.resolve() == args.state.resolve():
            raise ValueError("Export path must differ from checkpoint")
        index = dna_index(state)
        save(args.out, index)
        print(f"{index['births']} births / {index['distinct_genomes']} distinct genomes")
    elif args.command == "mimbo-dna":
        paths = [p.resolve() for p in (args.state, args.out, args.card) if p is not None]
        if len(paths) != len(set(paths)):
            raise ValueError("Choose distinct checkpoint and export paths")
        index = dna_index(state)
        key = args.candidate
        if args.generation is not None:
            if not 1 <= args.generation <= len(index["champions"]):
                raise ValueError("Generation is not in the checkpoint")
            key = index["champions"][args.generation - 1]["id"]
        profile = dna_profile(index, key)
        if args.out:
            save(args.out, profile)
        if args.card:
            dna_svg(profile, args.card)
        print(json.dumps(profile, indent=2, ensure_ascii=False))
    elif args.command == "mimbo-show":
        print(report(state, args.generation))
    elif args.command == "mimbo-dashboard":
        print(compact_dashboard(state, args.generation, color=sys.stdout.isatty()))
    elif args.command == "mimbo-population":
        print(population_report(state, args.generation))
    elif args.command == "mimbo-duel":
        sample_champions(state, args.count)
        if args.count * (args.count - 1) // 2 > args.max_model_calls:
            raise ValueError("Model request budget exceeded")
        if args.out.resolve() == args.state.resolve() or args.out.exists():
            raise ValueError("Choose a new output file")
        backend = configured_backend()
        judge = backend.evaluator if isinstance(backend, SplitBackend) else backend
        result = run_matches(state, args.count, judge, args.seed, args.max_model_calls, args.out)
        print(json.dumps(result["ratings"], indent=2))
    elif args.command == "mimbo-mutations":
        print(json.dumps(mutation_statistics(state), indent=2))
    elif args.command == "mimbo-lineage":
        if args.out.resolve() == args.state.resolve():
            raise ValueError("Export path must differ from checkpoint")
        mermaid(state, args.out, args.candidate)
        print(f"Exported {args.out}")
    elif args.command == "mimbo-diversity":
        print(json.dumps(diversity_profile(state), indent=2))
    elif args.command == "mimbo-stats":
        print(json.dumps(summarize(state), indent=2))
    elif args.command == "mimbo-replay":
        count = verify_replay(state)
        print(f"Replay verified: {count} generations match exactly.")
    elif args.command == "mimbo-audit":
        errors = audit(state)
        print("\n".join(errors) if errors else "Mimbo audit passed.")
        return 1 if errors else 0
    elif args.command in ("mimbo-render", "mimbo-history", "mimbo-gallery"):
        if args.out.resolve() == args.state.resolve():
            raise ValueError("Export path must differ from checkpoint")
        if args.command == "mimbo-render":
            svg(state, args.out, args.generation)
        elif args.command == "mimbo-gallery":
            gallery_svg(state, args.out, args.count)
        else:
            history_csv(state, args.out)
        print(f"Exported {args.out}")
    else:
        raise ValueError(f"Unknown Mimbo command: {args.command}")
    return 0
