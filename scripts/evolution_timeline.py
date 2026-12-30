"""Build a read-only timeline from verified model-backed Mimbo records."""

import argparse
import json
from pathlib import Path

from scripts.autonomous import ROOT, plan
from scripts.verify_live_trial import verify


def timeline(record: dict) -> dict:
    """Record observed changes, without inventing causes or new model scores."""
    verify(record)
    if record["execution"] != "external HTTPS endpoint":
        raise ValueError("Timeline requires a verified external model trial")
    rows = []
    previous = None
    for generation in record["checkpoint"]["generations"]:
        champion = next(c for c in generation["candidates"] if c["id"] == generation["champion"])
        persona = champion["genome"].get("persona")
        rating = generation["evaluations"][champion["id"]]["score"]
        events = []
        if previous is None:
            events.append("first champion")
        elif champion["id"] != previous["champion"]:
            events.append("new champion")
        else:
            events.append("champion retained")
        if previous and persona != previous["persona"]:
            events.append("persona changed")
        if generation.get("memory_version") and not (
                previous and previous["memory_enabled"]):
            events.append("memory activated")
        if "personality" in generation and not (
                previous and previous["personality_enabled"]):
            events.append("personality feedback activated")
        row = {
            "generation": generation["number"],
            "champion": champion["id"],
            "persona": persona,
            "model_rating": rating,
            "rating_change": round(rating - previous["model_rating"], 4) if previous else None,
            "events": events,
            "memory_enabled": "memory_version" in generation,
            "personality_enabled": "personality" in generation,
        }
        rows.append(row)
        previous = row
    return {"source_digest": record["content_sha256"], "generations": rows}


def markdown(data: dict) -> str:
    rows = data["generations"]
    lines = [
        "# Mimbo evolution timeline",
        "",
        "Recorded external model judgments; scores are subjective estimates, not human humor measurements.",
        "Changes are descriptive, not evidence that a particular feature caused improvement.",
        "",
        "| Generation | Champion | Persona | Model rating / 100 | Change | Event |",
        "| --- | --- | --- | ---: | ---: | --- |",
    ]
    for row in rows:
        change = row["rating_change"]
        delta = "—" if change is None else f"{change:+.2f}"
        persona = row["persona"] or "unassigned"
        events = "; ".join(row["events"])
        lines.append(f"| {row['generation']} | {row['champion']} | {persona} | "
                     f"{row['model_rating']:.2f} | {delta} | {events} |")
    lines.extend(["", "Source ledger SHA-256: `" + data["source_digest"] + "`", ""])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trial", type=Path, help="Specific verified completed trial")
    parser.add_argument("--directory", type=Path, default=Path("examples/live"))
    parser.add_argument("--root", default=ROOT)
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    args = parser.parse_args()
    try:
        path = args.trial
        if path is None:
            run, _ = plan(args.directory, args.root)
            path = args.directory / f"run-{run}.json"
        data = timeline(json.loads(path.read_text(encoding="utf-8")))
        print(json.dumps(data, indent=2) if args.format == "json" else markdown(data), end="\n" if args.format == "json" else "")
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.exit(1, f"Timeline unavailable: {exc}\n")


if __name__ == "__main__":
    main()
