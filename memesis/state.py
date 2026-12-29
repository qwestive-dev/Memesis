"""Read and write experiment checkpoints."""
import json
import os
from pathlib import Path
import tempfile

SCHEMA_VERSION = 1

def new_state(backend: str, model: str | None, seed: int, population: int) -> dict:
    if not 3 <= population <= 12:
        raise ValueError("Population must be between 3 and 12")
    return {"schema_version": SCHEMA_VERSION, "backend": backend, "model": model,
            "seed": seed, "population": population, "generations": []}

def load(path: Path) -> dict:
    with path.open(encoding="utf-8") as stream:
        state = json.load(stream)
    if not isinstance(state, dict) or state.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("Unsupported experiment format")
    if not isinstance(state.get("generations"), list):
        raise ValueError("Invalid experiment history")
    return state

def save(path: Path, state: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # Write beside the destination so os.replace stays on the same filesystem.
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(state, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)

def match_config(state: dict, expected: dict) -> None:
    if state.get("kind") == "mimbo":
        raise ValueError("This is a Mimbo checkpoint; use the mimbo command")
    for key in ("backend", "model", "seed", "population"):
        if state.get(key) != expected.get(key):
            raise ValueError(f"State {key} differs; use matching flags or a new state file")
