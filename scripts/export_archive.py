"""Rebuild the compact public timeline from the recorded seed."""
import json
from pathlib import Path

from memesis.mimbo.audit import audit
from memesis.mimbo.engine import new_experiment, next_generation
from memesis.mimbo.report import history_csv
from memesis.mimbo.statistics import summarize
from memesis.mimbo.diversity import diversity_profile
from memesis.mimbo.gallery import gallery_svg

ROOT = Path(__file__).resolve().parents[1]


def replay_archive() -> dict:
    target = ROOT / "examples/mimbo"
    archive = json.loads((target / "history.json").read_text())
    state = new_experiment(archive["seed"], archive["population"])
    for saved in archive["history"]:
        state = next_generation(state)
        generation = state["generations"][-1]
        if generation["champion"] != saved["champion"]:
            raise RuntimeError("Champion history has changed")
        if generation["evaluations"][generation["champion"]]["score"] != saved["fitness"]:
            raise RuntimeError("Recorded fitness has changed")
        champion = next(c for c in generation["candidates"] if c["id"] == generation["champion"])
        if (champion["genome"] != saved["genes"] or champion["ascii"] != saved["ascii"] or
                champion["parents"] != saved["parents"]):
            raise RuntimeError("Recorded champion genome or ancestry has changed")
    if audit(state):
        raise RuntimeError("Archive audit failed")
    return state


def main() -> None:
    target = ROOT / "examples/mimbo"
    state = replay_archive()
    history_csv(state, target / "champions.csv")
    (target / "statistics.json").write_text(
        json.dumps(summarize(state), indent=2) + "\n", encoding="utf-8"
    )
    (target / "diversity.json").write_text(
        json.dumps(diversity_profile(state), indent=2) + "\n", encoding="utf-8"
    )
    gallery_svg(state, ROOT / "assets/mimbo/champion-gallery.svg")


if __name__ == "__main__":
    main()
