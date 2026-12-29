"""Small vocabulary for the offline search. The LLM path does not use it."""
import random
from .genome import Genome, EYES, MOUTHS, POSES

SETUPS = (
    "Mimbo opened one browser tab.",
    "Mimbo received a calendar invite.",
    "Mimbo tried to understand sleep.",
    "Mimbo asked the printer for help.",
    "Mimbo learned about weekends.",
    "Mimbo downloaded a productivity app.",
    "Mimbo booted up on Monday.",
    "Mimbo attempted small talk.",
    "Mimbo joined a group chat.",
    "Mimbo checked the fridge again.",
    "Mimbo optimized for happiness.",
    "Mimbo updated its firmware.",
    "Mimbo read a privacy policy.",
    "Mimbo attempted a five-minute task.",
    "Mimbo opened the settings menu.",
    "Mimbo discovered office culture.",
    "Mimbo tried digital minimalism.",
    "Mimbo received a software license.",
    "Mimbo sent a friendly email.",
    "Mimbo asked humans what fun means.",
)
PUNCHLINES = (
    "It scheduled an emergency meeting with the cursor.",
    "There are now 47 tabs and one existential crisis.",
    "The estimated time remaining is tomorrow.",
    "It became a full-time unpaid notification.",
    "The error message asked for emotional support.",
    "Task complete. Meaning of life still pending.",
    "It accidentally installed another Monday.",
    "The meeting could have been a toaster.",
    "Its calendar has entered witness protection.",
    "The update fixed everything except the problem.",
    "It put its disappointment in a shared folder.",
    "The keyboard has been promoted to manager.",
    "It spent four hours saving five minutes.",
    "The reply was just a polite loading bar.",
    "It has no idea, but the progress bar looks confident.",
    "It added relaxation to its list of urgent tasks.",
    "The printer printed a resignation letter.",
    "The algorithm recommends going outside (unavailable).",
    "It backed up its backup plan. Still no plan.",
    "Humor.exe has encountered a human.",
)
def fresh(rng: random.Random) -> Genome:
    return Genome(
        rng.choice(EYES),
        rng.choice(MOUTHS),
        rng.choice(POSES),
        rng.choice(SETUPS),
        rng.choice(PUNCHLINES),
    )


def mutate(parent: Genome, rng: random.Random) -> Genome:
    setup = rng.choice([text for text in SETUPS if text != parent.setup])
    punchline = rng.choice([text for text in PUNCHLINES if text != parent.punchline])
    return parent.mutate(rng, setup, punchline)


def expanded_fresh(rng: random.Random) -> Genome:
    from .genome import TRAITS, PERSONAS

    # Most births retain the familiar silhouette; unusual traits stay uncommon.
    values = {}
    for name, classic in (("eyes", EYES), ("mouth", MOUTHS), ("pose", POSES)):
        values[name] = rng.choice(TRAITS[name] if rng.random() < .22 else classic)
    return Genome(**values, setup=rng.choice(SETUPS), punchline=rng.choice(PUNCHLINES),
                  persona=rng.choice(PERSONAS))


def expanded_mutate(parent: Genome, rng: random.Random, strength: int) -> Genome:
    from .genome import TRAITS, PERSONAS

    data = parent.to_dict()
    data.setdefault("persona", rng.choice(PERSONAS))
    vocabulary = {**TRAITS, "setup": SETUPS, "punchline": PUNCHLINES, "persona": PERSONAS}
    for gene in rng.sample(list(vocabulary), min(strength, len(vocabulary))):
        data[gene] = rng.choice([value for value in vocabulary[gene] if value != data[gene]])
    return Genome.parse(data)


def controlled_mutate(parent: Genome, rng: random.Random, strength: int) -> Genome:
    data = parent.to_dict()
    vocabulary = {"eyes": EYES, "mouth": MOUTHS, "pose": POSES,
                  "setup": SETUPS, "punchline": PUNCHLINES}
    for gene in rng.sample(list(vocabulary), min(strength, len(vocabulary))):
        data[gene] = rng.choice([value for value in vocabulary[gene] if value != data[gene]])
    return Genome.parse(data)
