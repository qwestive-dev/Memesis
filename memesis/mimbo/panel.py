"""Aggregate distinct model ballots without converting them into human ratings."""
from statistics import mean

from ..types import Evaluation, WEIGHTS


def aggregate(ballots: list[dict]) -> dict:
    if not ballots:
        raise ValueError("Missing judge ballots")
    scores = {key: round(mean(b["scores"][key] for b in ballots), 4) for key in WEIGHTS}
    reason = " | ".join(f"{b['model']}: {b['reason']}" for b in ballots)[:1000]
    result = Evaluation.parse({"scores": scores, "reason": reason})
    return {"score": round(result.total * 10, 4), "components": scores,
            "reason": reason, "votes": sum(b["voted"] for b in ballots), "ballots": ballots}


def rank_evaluations(evaluations: dict) -> list[str]:
    return sorted(evaluations, key=lambda key: (
        -evaluations[key].get("votes", 0), -evaluations[key]["score"], key
    ))


def audit_panel(evaluations: dict) -> None:
    if not any("ballots" in item for item in evaluations.values()):
        if any("votes" in item for item in evaluations.values()):
            raise ValueError("Votes require recorded ballots")
        return
    tables = list(evaluations.values())
    models = [b["model"] for b in tables[0]["ballots"]]
    if not 2 <= len(models) <= 5 or len(set(models)) != len(models):
        raise ValueError("Invalid panel membership")
    for entry in tables:
        if [b["model"] for b in entry["ballots"]] != models:
            raise ValueError("Panel membership changed within batch")
        for ballot in entry["ballots"]:
            Evaluation.parse(ballot)
            if type(ballot["voted"]) is not bool:
                raise ValueError("Invalid panel vote")
        if entry != aggregate(entry["ballots"]):
            raise ValueError("Panel aggregate mismatch")
    for index in range(len(models)):
        column = [entry["ballots"][index] for entry in tables]
        voted = [b for b in column if b["voted"]]
        if len(voted) != 1 or Evaluation.parse(voted[0]).total != max(Evaluation.parse(b).total for b in column):
            raise ValueError("Panel vote is inconsistent with scores")
