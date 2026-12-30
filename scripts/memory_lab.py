"""Build, persist and inspect memory v2 from a verified Mimbo lineage."""
import argparse
import json
from pathlib import Path

from memesis.mimbo.memory_v2 import TOPIC_NAMES, build, retrieve
from memesis.mimbo.genome import PERSONAS
from memesis.state import save
from memesis.model import ModelBackend
from scripts.autonomous import plan, ROOT
from scripts.verify_live_trial import verify
from scripts import social_draft


def prepare(record, path, topic=None, persona=None):
    verify(record)
    if record["execution"] != "external HTTPS endpoint":
        raise ValueError("Memory lab requires a verified external trial")
    snapshot = build(record["checkpoint"]["generations"], record["content_sha256"])
    save(path, snapshot)
    loaded = json.loads(path.read_text(encoding="utf-8"))
    if loaded != snapshot:
        raise ValueError("Memory persistence mismatch")
    return retrieve(loaded, topic, persona)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=Path("examples/live"))
    parser.add_argument("--root", default=ROOT)
    parser.add_argument("--topic", choices=TOPIC_NAMES)
    parser.add_argument("--persona", choices=PERSONAS)
    parser.add_argument("--out", type=Path, default=Path("runs/memory-lab"))
    parser.add_argument("--draft", action="store_true", help="Optional model call; never posts to X")
    args = parser.parse_args()
    try:
        run, _ = plan(args.directory, args.root)
        record = json.loads((args.directory / f"run-{run}.json").read_text(encoding="utf-8"))
        context = prepare(record, args.out / "memory.json", args.topic, args.persona)
        save(args.out / "recall.json", context)
        print(f"Memory v2: {context['generations']} verified generations; "
              f"{context['matched_episodes']} matching retained episodes.")
        if args.draft:
            backend = ModelBackend.from_env()
            if not backend.api_key:
                raise ValueError("Configure MEMESIS_API_KEY first")
            # Optional experimental path; live publisher never passes this argument.
            result = social_draft.draft(record, [], backend, "observation", memory_context=context)
            save(args.out / "draft.json", result)
            print("One experimental AI draft generated for human review. Nothing posted.")
    except (ValueError, RuntimeError, KeyError, TypeError, OSError) as exc:
        # Avoid exposing arbitrary raw model errors or private input in workflow logs.
        parser.exit(1, f"Memory lab stopped: {type(exc).__name__}\n")


if __name__ == "__main__":
    main()
