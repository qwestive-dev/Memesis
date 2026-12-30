"""Deterministic, bounded retrieval from Mimbo's recorded model judgments."""

from collections import Counter
import unicodedata

VERSION = 1


def punchline_key(candidate):
    text = unicodedata.normalize("NFKC", candidate["genome"]["punchline"]).casefold()
    return " ".join("".join(" " if unicodedata.category(ch).startswith("P") else ch
                            for ch in text).split())


def recall(history):
    """Retrieve examples across the entire lineage, not only the last round.

    Keep one observation per distinct caption for the score extremes. Repeated
    punchlines are counted at birth, so keeping an incumbent is not repetition.
    Everything is derived from the checkpoint; no extra AI call or mutable store.
    """
    births = Counter()
    last = {}
    observations = {}
    for generation in history:
        for c in generation["candidates"]:
            key = punchline_key(c)
            if c["birth"] == generation["number"]:
                births[key] += 1
                last[key] = generation["number"], c["genome"]["punchline"][:100]
            entry = generation["evaluations"][c["id"]]
            caption = (c["genome"]["setup"], c["genome"]["punchline"])
            observations[caption] = {
                "generation": generation["number"], "setup": caption[0][:100],
                "punchline": caption[1][:100], "score": entry["score"],
                "feedback": entry["reason"][:120],
            }
    ordered = sorted(observations.values(), key=lambda row: (-row["score"], -row["generation"],
                                                            row["punchline"], row["setup"]))
    strengths = ordered[:2]
    weaknesses = sorted(ordered[2:], key=lambda row: (row["score"], -row["generation"],
                                                      row["punchline"], row["setup"]))[:2]
    # Prioritize frequently reused punchlines, then the most recent ones.
    avoid = sorted(last, key=lambda key: (-births[key], -last[key][0], key))[:6]
    return {
        "version": VERSION,
        "rounds_observed": len(history),
        "higher_rated_examples": strengths,
        "lower_rated_examples": weaknesses,
        "past_punchlines": [{"text": last[key][1], "births": births[key]} for key in avoid],
    }
