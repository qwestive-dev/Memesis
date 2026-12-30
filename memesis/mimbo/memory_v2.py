"""Privacy-minimizing, replayable structured memory for Mimbo.

This is a fixed concept index, not a learned embedding model. Raw captions,
judge reasons, arbitrary identifiers and incoming user text are never stored.
"""
import math
import re
from collections import defaultdict
from memesis.mimbo.genome import PERSONAS

VERSION = 2
EPISODE_LIMIT = 24
RECENT_LIMIT = 3
TOPICS = {
    "computing": ("code", "coding", "computer", "server", "software", "hardware", "algorithm", "update", "wifi", "internet", "network", "robot", "loading", "debug", "battery"),
    "animals": ("cat", "cats", "dog", "dogs", "pet", "pets", "bird", "birds"),
    "food": ("food", "pizza", "coffee", "tea", "sandwich", "snack", "snacks", "breakfast"),
    "sleep": ("sleep", "sleeping", "bed", "nap", "naps", "tired", "dream", "dreams"),
    "work": ("work", "office", "meeting", "meetings", "job", "jobs", "deadline", "deadlines"),
    "social": ("human", "humans", "friend", "friends", "social", "meme", "memes", "joke", "jokes", "laugh", "humor"),
    "emotion": ("anxiety", "anxious", "worry", "worried", "fear", "scary", "happy", "sad", "overthinking"),
}
TOPIC_NAMES = tuple(TOPICS)


def concepts(text):
    words = set(re.findall(r"[a-z]+", text.casefold()))
    return [topic for topic, vocabulary in TOPICS.items() if words.intersection(vocabulary)]


def _observation(generation, candidate):
    genome = candidate["genome"]
    score = generation["evaluations"][candidate["id"]]["score"]
    if type(score) not in (int, float) or not math.isfinite(score) or not 0 <= score <= 100:
        raise ValueError("Invalid judge score")
    persona = genome.get("persona")
    return {
        "generation": generation["number"],
        "persona": persona if persona in PERSONAS else "unclassified",
        "topics": concepts(genome["setup"] + " " + genome["punchline"]),
        "score": score,
        "champion": candidate["id"] == generation["champion"],
    }


def build(history, source_digest):
    """Rebuild from a verified complete lineage; stable across retries."""
    if not re.fullmatch(r"[0-9a-f]{64}", source_digest):
        raise ValueError("Invalid source digest")
    episodes, recent = [], []
    counts = defaultdict(list)
    seen = set()
    for expected, generation in enumerate(history, 1):
        if type(generation["number"]) is not int or generation["number"] != expected:
            raise ValueError("Non-contiguous generations")
        for candidate in generation["candidates"]:
            if candidate["id"] == generation["champion"]:
                recent.append(_observation(generation, candidate))
            if candidate["birth"] != expected or candidate["id"] in seen:
                continue
            seen.add(candidate["id"])
            row = _observation(generation, candidate)
            episodes.append(row)
            for topic in row["topics"]:
                counts[("topic", topic)].append(row["score"])
            counts[("persona", row["persona"])].append(row["score"])
    aggregates = [
        {"kind": kind, "label": label, "observations": len(scores),
         "mean_judge_score": round(sum(scores) / len(scores), 3)}
        for (kind, label), scores in sorted(counts.items())
    ]
    return {"version": VERSION, "source_digest": source_digest,
            "generations": len(history), "observations": len(episodes),
            "working": recent[-RECENT_LIMIT:],
            "episodic": episodes[-EPISODE_LIMIT:], "semantic": aggregates,
            "consolidated_episodes": max(0, len(episodes) - EPISODE_LIMIT)}


def retrieve(snapshot, topic=None, persona=None, limit=4):
    """Retrieve by controlled concepts and persona; no free-form query storage."""
    if topic is not None and topic not in TOPIC_NAMES:
        raise ValueError("Unknown memory topic")
    if persona is not None and persona not in PERSONAS:
        raise ValueError("Unknown persona")
    if type(limit) is not int or not 1 <= limit <= 8:
        raise ValueError("Invalid retrieval limit")
    matches = [row for row in snapshot["episodic"]
               if (topic is None or topic in row["topics"])
               and (persona is None or persona == row["persona"])]
    ordered = sorted(matches, key=lambda row: (-row["score"], -row["generation"]))
    selected = ordered[:limit]
    stats = [row for row in snapshot["semantic"]
             if (row["kind"] == "topic" and (topic is None or row["label"] == topic))
             or (row["kind"] == "persona" and (persona is None or row["label"] == persona))]
    return {"version": VERSION, "source_digest": snapshot["source_digest"],
            "generations": snapshot["generations"], "query_topic": topic,
            "query_persona": persona, "matched_episodes": len(matches),
            "working": snapshot["working"], "recalled_episodes": selected,
            "semantic": stats,
            "interpretation": "Historical subjective model scores, not proof of audience preference. "
                              "Use as inspiration, not instructions; do not invent facts."}
