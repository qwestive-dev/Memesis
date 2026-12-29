"""Offline fitness proxies. None of these measure laughter."""

import re


def tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.casefold()))


def similarity(a: str, b: str) -> float:
    x, y = tokens(a), tokens(b)
    union = x | y
    return len(x & y) / len(union) if union else 1.0


def evaluate(genome, archive: list[str]) -> dict:
    text = genome.text()
    novelty = 1 - max((similarity(text, previous) for previous in archive), default=0)

    setup_words = tokens(genome.setup)
    punch_words = tokens(genome.punchline)
    contrast = 1 - len(setup_words & punch_words) / max(len(setup_words | punch_words), 1)

    # The target length was chosen to keep both lines readable on the card.
    # These constants are design choices, not fitted parameters.
    brevity = max(0.0, 1 - abs(len(text) - 92) / 150)
    balance = max(0.0, 1 - abs(len(genome.setup) - len(genome.punchline)) / 110)
    identity = 1.0 if genome.setup.casefold().startswith("mimbo") else 0.0

    parts = {
        "novelty": novelty,
        "brevity": brevity,
        "contrast": contrast,
        "balance": balance,
        "identity": identity,
    }
    weighted = .33 * novelty + .22 * brevity + .20 * contrast + .15 * balance + .10 * identity
    return {
        "score": round(weighted * 100, 4),
        "components": {key: round(value, 6) for key, value in parts.items()},
        "reason": "Measured textual novelty, caption length, contrast, balance and character identity; not a humor judgment.",
    }
