"""Optional declarative run configuration; credentials stay in environment."""
import json
from pathlib import Path

DEFAULTS = {"state": "runs/mimbo.json", "backend": "heuristic", "seed": 42,
            "population": 8, "strategy": "classic", "gene_pool": "classic",
            "generations": 20, "max_model_calls": 40, "progress": False,
            "dashboard": False}


def apply_config(args):
    raw = {}
    if args.config is not None:
        raw = json.loads(args.config.read_text(encoding="utf-8"))
        if not isinstance(raw, dict) or not set(raw) <= set(DEFAULTS):
            raise ValueError("Unknown run configuration field; credentials belong in environment")
    for key, default in DEFAULTS.items():
        value = getattr(args, key, None)
        if value is None:
            value = raw.get(key, default)
        if type(value) is not type(default) and not (key == "state" and isinstance(value, Path)):
            raise ValueError(f"Invalid configuration type: {key}")
        setattr(args, key, Path(value) if key == "state" else value)
    if args.backend not in ("heuristic", "model"):
        raise ValueError("Unknown backend")
    return args
