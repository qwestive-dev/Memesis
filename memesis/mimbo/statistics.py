"""Descriptive statistics from the recorded population, never new ratings."""
from statistics import mean


def summarize(state: dict) -> dict:
    history = state["generations"]
    created = {c["id"]: c for g in history for c in g["candidates"]}
    champions = [g["champion"] for g in history]
    scores = [g["evaluations"][g["champion"]]["score"] for g in history]
    streak = 0
    if champions:
        for champion in reversed(champions):
            if champion != champions[-1]:
                break
            streak += 1
    result = {
        "backend": state["backend"],
        "model": state["model"],
        "generations": len(history),
        "candidates_created": len(created),
        "distinct_phenotypes": len({c["ascii"] for c in created.values()}),
        "distinct_captions": len({(c["genome"]["setup"], c["genome"]["punchline"]) for c in created.values()}),
        "unique_champions": len(set(champions)),
        "champion_changes": sum(a != b for a, b in zip(champions, champions[1:])),
        "current_streak": streak,
        "mean_champion_fitness": round(mean(scores), 4) if scores else None,
        "latest_champion_fitness": scores[-1] if scores else None,
    }
    if state["backend"] == "model":
        keys = ("requests", "responses_with_usage", "prompt_tokens", "completion_tokens")
        ledger = [g["model_usage"] for g in history if "model_usage" in g]
        result["model_usage"] = {
            key: sum(entry.get(key, 0) for entry in ledger) for key in keys
        }
        result["model_usage"]["recorded_generations"] = len(ledger)
    return result
