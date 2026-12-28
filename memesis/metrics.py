"""Derived metrics; never substitute them for human evaluation."""
import re
from collections import Counter

def normalized_caption(value: str) -> str:
    return " ".join(re.findall(r"\w+", value.casefold()))

def diversity(record: dict) -> float:
    memes = record["memes"]
    return len({normalized_caption(m["caption"]) for m in memes}) / len(memes) if memes else 0.0

def metrics(state: dict) -> dict:
    records = state["generations"]
    champions = [g["champion"] for g in records]
    origins = Counter(m["origin"] for g in records for m in g["memes"] if m["generation"] == g["number"])
    return {"generations": len(records), "unique_champions": len(set(champions)),
            "champion_turnovers": sum(a != b for a, b in zip(champions, champions[1:])),
            "created": sum(g["new_candidates"] for g in records),
            "mean_caption_diversity": round(sum(map(diversity, records)) / len(records), 3) if records else 0,
            "origins": dict(origins)}
