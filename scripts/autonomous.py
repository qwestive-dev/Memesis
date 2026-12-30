"""Plan the next bounded batch of a published, verified model lineage."""

import argparse
import json
import re
from pathlib import Path

from scripts.verify_live_trial import verify

ROOT = "52667472897-1"
BATCH = 2
CAP = 100


def plan(directory: Path, root_id: str = ROOT) -> tuple[str, int]:
    if not re.fullmatch(r"[0-9]+-[0-9]+", root_id):
        raise ValueError("Invalid autonomous root run ID")
    root_path = directory / f"run-{root_id}.json"
    root = json.loads(root_path.read_text(encoding="utf-8"))
    count = verify(root)
    if root["execution"] != "external HTTPS endpoint":
        raise ValueError("Autonomous root must be an external model trial")
    best_path, best_count = root_path, count
    for path in sorted(directory.glob("run-*.json")):
        if path == root_path:
            continue
        trial = json.loads(path.read_text(encoding="utf-8"))
        state = trial["checkpoint"]
        if len(state["generations"]) <= best_count or trial["execution"] != root["execution"]:
            continue
        # A matching seed or a higher score alone is not ancestry.
        earlier = {**state, "generations": state["generations"][:count]}
        if earlier != root["checkpoint"] or trial["calls"][:count * 2] != root["calls"]:
            continue
        # Fail closed on a corrupted continuation instead of branching silently.
        best_count = verify(trial)
        best_path = path
    return best_path.stem.removeprefix("run-"), min(BATCH, max(0, CAP - best_count))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=Path("examples/live"))
    parser.add_argument("--root", default=ROOT)
    args = parser.parse_args()
    run, new_rounds = plan(args.directory, args.root)
    print(f"resume_run={run}")
    print(f"generations={new_rounds}")
    print(f"run={'true' if new_rounds else 'false'}")


if __name__ == "__main__":
    main()
