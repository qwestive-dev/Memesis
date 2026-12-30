"""Build the dependency-free website from the repository's recorded data."""

import argparse
import json
import shutil
from pathlib import Path

from memesis.mimbo.genome import TRAITS, PERSONAS
from memesis.mimbo.grammar import SETUPS, PUNCHLINES
from scripts.model_archive import load_trials

ROOT = Path(__file__).resolve().parents[1]


def read(relative):
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def build(out: Path) -> dict:
    archive = read("examples/mimbo/history.json")
    ledger = read("examples/dna/archive-champions.json")
    multiverse = read("examples/multiverse/champions.json")
    worlds = read("examples/dna/worlds.json")["worlds"]
    if len(archive["history"]) != len(ledger["champions"]):
        raise ValueError("Archive and DNA ledger lengths differ")
    history = []
    for row, dna in zip(archive["history"], ledger["champions"]):
        if (row["generation"], row["champion"], row["fitness"]) != (
            dna["generation"], dna["id"], dna["fitness"]
        ):
            raise ValueError("Archive and DNA ledger differ")
        history.append({**row, "genome_id": dna["genome_id"], "birth_id": dna["birth_id"]})
    if len(worlds) != len(multiverse["champions"]):
        raise ValueError("Multiverse and DNA world counts differ")
    world_rows = []
    for world, dna in zip(multiverse["champions"], worlds):
        if (world["world"], world["seed"], world["id"]) != (dna["world"], dna["seed"], dna["id"]):
            raise ValueError("Multiverse and DNA world records differ")
        profile = read(f"examples/dna/world-{world['world']}.json")["candidate"]
        if profile["birth_id"] != dna["birth_id"]:
            raise ValueError("Multiverse genome profile differs from identity ledger")
        world_rows.append({**world, "genome_id": dna["genome_id"], "birth_id": dna["birth_id"],
                           "parents": [parent["id"] for parent in profile["parents"]]})
    data = {
        "statistics": {
            "generations": archive["generations"],
            "candidates": archive["candidates_created"],
            "phenotypes": archive["distinct_phenotypes"],
            "genomes": ledger["distinct_genomes"],
        },
        "history": history,
        "worlds": world_rows,
        "score_source": archive["fitness_explanation"],
        "model_trials": load_trials(ROOT),
        "browser_genes": {key: list(values) for key, values in
                          {**TRAITS, "setup": SETUPS, "punchline": PUNCHLINES, "persona": PERSONAS}.items()},
    }
    out.mkdir(parents=True, exist_ok=True)
    for filename in ("index.html", "lab.css", "evolution.js", "live.js", "model-trials.js", "habitat.js", "habitat.css", "mimbo-mark.svg", "archive-sync.js", "lab.js", "mission.css", "mission.js", "publications.json"):
        source, destination = ROOT / "site" / filename, out / filename
        if source.resolve() != destination.resolve():
            shutil.copyfile(source, destination)
    (out / "records.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    (out / ".nojekyll").touch()
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=ROOT / "runs/site")
    args = parser.parse_args()
    build(args.out)
    print(f"Built {args.out}")
