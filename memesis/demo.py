"""Offline scripted fixtures. Scores are SYNTHETIC, not AI judgments."""
import hashlib
import random
from .types import Evaluation, WEIGHTS

FIXTURES = [
    ("My browser has 47 tabs. One of them knows why I'm here.", "A detective investigates a wall of browser tabs.", "caption"),
    ("The printer can smell fear.", "An office printer flashes an error only when a deadline approaches.", "single panel"),
    ("I opened the fridge like it had patch notes.", "A fridge with a tiny progress bar and no new food.", "single panel"),
    ("My alarm clock and I are in a long-running cold war.", "A clock wears a tiny diplomatic badge.", "caption"),
    ("The cloud is just someone else's beige rectangle.", "A server rack floating over a suburb like a weather system.", "single panel"),
    ("Nothing says productivity like reorganizing the to-do list.", "A desk covered in color-coded planning for one task.", "caption"),
    ("My sleep schedule is maintained by an unpaid intern.", "A tiny intern panics beside a giant clock.", "single panel"),
    ("I have a backup plan for my backup plan. Neither is a plan.", "Two folders labeled backup, both empty.", "caption"),
    ("The microwave has a better work-life balance than me.", "A microwave dramatically clocks out after 30 seconds.", "single panel"),
    ("I came here to debug one line. I now own a conspiracy board.", "A developer connects red strings between one-line errors.", "single panel"),
    ("My shopping cart is a museum of things I almost bought.", "A museum placard sits next to a shopping basket.", "caption"),
    (" autocorrect has entered its villain era.", "A keyboard wears a suspicious little cape.", "caption"),
    ("The elevator is doing cardio for me.", "An elevator proudly holds a tiny fitness medal.", "single panel"),
    ("I said five minutes. The universe heard a fiscal quarter.", "A calendar flips dramatically as a timer blinks.", "caption"),
    ("The password reset email is on a spiritual journey.", "A tiny envelope wanders through a desert.", "single panel"),
    ("I accidentally made a spreadsheet with lore.", "A spreadsheet has an elaborate family tree of cells.", "caption"),
]
MUTATIONS = [
    ("The sequel: {caption}", "A sequel poster reimagines the scene."),
    ("Corporate wants a quarterly report on this: {caption}", "A tiny corporate boardroom reviews the absurd scene."),
    ("In court, the evidence was simply: {caption}", "An exaggerated courtroom displays the original situation as evidence."),
    ("Nature documentary narrator: {caption}", "An animal documentary crew observes the mundane action."),
]

class DemoBackend:
    name = "demo"
    model = None

    def generate(self, slots: list[dict], seed: int) -> list[dict]:
        rng = random.Random(seed)
        results = []
        for slot in slots:
            parents = slot.get("parents", [])
            if slot["kind"] in ("mutation", "crossover") and parents:
                parent = parents[0]
                pattern, scene = rng.choice(MUTATIONS)
                caption = pattern.format(caption=parent["caption"])[:280]
                premise = scene
                if slot["kind"] == "crossover" and len(parents) > 1:
                    premise += " A second prop references " + parents[1]["premise"][:120]
                results.append({"caption": caption, "premise": premise, "format": "fixture mutation"})
            else:
                caption, premise, form = rng.choice(FIXTURES)
                results.append({"caption": caption.strip(), "premise": premise, "format": form})
        return results

    def judge(self, candidates: list[dict], seed: int) -> dict[str, Evaluation]:
        evaluations = {}
        for candidate in candidates:
            content = repr(sorted(candidate["content"].items()))
            digest = hashlib.sha256(f"{seed}:{content}".encode()).digest()
            scores = {key: round(3 + (digest[i] / 255) * 6, 2) for i, key in enumerate(WEIGHTS)}
            evaluations[candidate["id"]] = Evaluation(scores, "Synthetic fixture score; not an AI evaluation.")
        return evaluations
