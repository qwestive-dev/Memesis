"""Content-addressed genomes and birth records, derived from saved experiments."""

import hashlib
import json
from dataclasses import asdict

from .genome import Genome
from .policy import Policy

SCHEME = "mimbo-dna-v1"
GENES = ("eyes", "mouth", "pose", "persona", "setup", "punchline")


def _digest(kind: str, value: object) -> str:
    data = json.dumps([SCHEME, kind, value], ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def genome_fingerprint(genome: Genome) -> str:
    """Identical normalized genes share a fingerprint, regardless of ancestry."""
    return _digest("genome", asdict(genome))


def birth_fingerprint(context: dict, candidate: dict, genome_id: str,
                      parents: list[str]) -> str:
    """A distinct birth can have the same genome as an earlier candidate."""
    return _digest("birth", {
        "experiment": context,
        "id": candidate["id"],
        "birth": candidate["birth"],
        "origin": candidate["origin"],
        "genome_id": genome_id,
        "parents": parents,
        "migration": candidate.get("migration"),
    })


def barcode_bits(genome_id: str) -> str:
    """The first 128 bits of the digest, shown as a non-scannable visual mark."""
    if len(genome_id) != 64 or any(c not in "0123456789abcdef" for c in genome_id):
        raise ValueError("Expected a lowercase SHA-256 digest")
    return "".join(f"{int(c, 16):04b}" for c in genome_id[:32])


def _context(state: dict) -> dict:
    if state.get("kind") != "mimbo":
        raise ValueError("Not a Mimbo experiment")
    return {
        "seed": state["seed"], "population": state["population"],
        "backend": state["backend"], "model": state["model"],
        "policy": Policy.from_state(state).to_dict(),
    }


def dna_index(state: dict) -> dict:
    """Index each birth once, plus the champion identity in every round."""
    context = _context(state)
    records = {}
    champions = []
    for generation in state["generations"]:
        for candidate in generation["candidates"]:
            key = candidate["id"]
            if key in records:
                continue
            genome = Genome.parse(candidate["genome"])
            genome_id = genome_fingerprint(genome)
            parents = [records[parent] for parent in candidate["parents"]]
            genes = asdict(genome)
            comparisons = []
            for parent in parents:
                differing = [gene for gene in GENES if parent["genome"][gene] != genes[gene]]
                comparisons.append({
                    "id": parent["id"],
                    "birth_id": parent["birth_id"],
                    "genome_id": parent["genome_id"],
                    "changed_genes": differing,
                })
            # For crossover, a field is novel only if neither parent has its value.
            novel = [gene for gene in GENES if parents and
                     all(parent["genome"][gene] != genes[gene] for parent in parents)]
            records[key] = {
                "id": key,
                "birth": candidate["birth"],
                "origin": candidate["origin"],
                "birth_id": birth_fingerprint(context, candidate, genome_id,
                                               [p["birth_id"] for p in parents]),
                "genome_id": genome_id,
                "genome": genes,
                "ascii": genome.phenotype(),
                "parents": comparisons,
                "novel_genes": novel,
            }
            if "migration" in candidate:
                records[key]["migration"] = candidate["migration"]
        champion = records[generation["champion"]]
        champions.append({
            "generation": generation["number"],
            "id": champion["id"],
            "birth_id": champion["birth_id"],
            "genome_id": champion["genome_id"],
            "fitness": generation["evaluations"][champion["id"]]["score"],
        })
    return {
        "kind": "mimbo-dna-index",
        "scheme": SCHEME,
        "experiment": context,
        "births": len(records),
        "distinct_genomes": len({r["genome_id"] for r in records.values()}),
        "records": list(records.values()),
        "champions": champions,
    }


def dna_profile(index: dict, candidate_id: str | None = None) -> dict:
    records = {row["id"]: row for row in index["records"]}
    if not index["champions"]:
        raise ValueError("No completed generations")
    key = candidate_id or index["champions"][-1]["id"]
    if key not in records:
        raise ValueError("Candidate is not in the checkpoint")
    candidate = records[key]
    pending = [key]
    visited = set()
    while pending:
        current = pending.pop()
        if current not in visited:
            visited.add(current)
            pending.extend(p["id"] for p in records[current]["parents"])
    ancestors = sorted((records[i] for i in visited if i != key),
                       key=lambda r: (r["birth"], r["id"]))
    return {
        "kind": "mimbo-dna",
        "scheme": SCHEME,
        "experiment": index["experiment"],
        "candidate": candidate,
        "barcode": barcode_bits(candidate["genome_id"]),
        "ancestor_count": len(ancestors),
        "ancestors": [
            {name: row[name] for name in ("id", "birth", "origin", "genome_id", "birth_id", "parents", "migration") if name in row}
            for row in ancestors
        ],
        "champion_rounds": [r["generation"] for r in index["champions"] if r["id"] == key],
    }
