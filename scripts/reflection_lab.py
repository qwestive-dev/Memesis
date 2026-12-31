"""Run a bounded reflection lab against a verified public archive."""
import argparse
import json
from pathlib import Path

from memesis.model import ModelBackend
from memesis.mimbo.memory_v2 import TOPIC_NAMES, build, retrieve
from memesis.mimbo.reflection import experiment
from memesis.state import save
from scripts.autonomous import plan, ROOT

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--topic", choices=TOPIC_NAMES, default="computing")
    parser.add_argument("--root", default=ROOT)
    parser.add_argument("--out", type=Path, default=Path("runs/reflection-lab/report.json"))
    args = parser.parse_args()
    try:
        directory = Path("examples/live")
        run, _ = plan(directory, args.root)
        record = json.loads((directory / f"run-{run}.json").read_text())
        context = retrieve(build(record["checkpoint"]["generations"], record["content_sha256"]), args.topic)
        creator = ModelBackend.from_env()
        if not creator.api_key:
            raise ValueError("Missing inference key")
        judge = ModelBackend(creator.endpoint, "openai/gpt-oss-120b", creator.api_key)
        receipt = experiment(creator, judge, context, args.topic)
        save(args.out, receipt)
        print("Reflection experiment complete. Numeric receipt saved. Nothing posted.")
    except (ValueError, RuntimeError, OSError, KeyError, TypeError) as exc:
        parser.exit(1, f"Reflection lab stopped: {type(exc).__name__}\n")

if __name__ == "__main__":
    main()
