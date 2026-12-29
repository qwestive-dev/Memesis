"""Rebuild public DNA cards and the champion identity ledger from archived runs."""

import json
from pathlib import Path

from memesis.mimbo.dna import dna_index, dna_profile
from memesis.mimbo.dna_card import dna_svg
from memesis.mimbo.islands import evolve_islands
from scripts.export_archive import replay_archive

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "examples/dna"


def write_json(name, payload):
    TARGET.joinpath(name).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                                     encoding="utf-8")


def export_profile(name, index):
    profile = dna_profile(index)
    write_json(name + ".json", profile)
    dna_svg(profile, TARGET / (name + ".svg"))
    return profile


def main():
    TARGET.mkdir(parents=True, exist_ok=True)
    index = dna_index(replay_archive())
    write_json("archive-champions.json", {k: index[k] for k in (
        "scheme", "experiment", "births", "distinct_genomes", "champions"
    )})
    export_profile("archive-100", index)

    recorded = json.loads((ROOT / "examples/multiverse/champions.json").read_text())
    states = evolve_islands(42, 3, recorded["generations_per_world"], 8, 5)
    worlds = []
    for i, state in enumerate(states):
        world_index = dna_index(state)
        profile = dna_profile(world_index)
        champion = recorded["champions"][i]
        candidate = profile["candidate"]
        if (candidate["id"] != champion["id"] or candidate["ascii"] != champion["ascii"] or
                {k: v for k, v in candidate["genome"].items() if v is not None} != champion["genome"] or
                world_index["champions"][-1]["fitness"] != champion["fitness"]):
            raise RuntimeError("Multiverse archive differs from replay")
        export_profile(f"world-{i+1}", world_index)
        worlds.append({
            "world": i+1, "seed": state["seed"],
            "births": world_index["births"], "distinct_genomes": world_index["distinct_genomes"],
            "id": candidate["id"], "birth_id": candidate["birth_id"],
            "genome_id": candidate["genome_id"],
        })
    write_json("worlds.json", {"scheme": index["scheme"], "worlds": worlds})
    print(f"Indexed {index['births']} archive births and {sum(w['births'] for w in worlds)} Multiverse births.")


if __name__ == "__main__":
    main()
