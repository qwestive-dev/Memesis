"""Explainable offline fitness for character consistency and textual novelty.

These are measurable heuristics; they are not ratings of human humor.
"""
import re

def tokens(text):
    return set(re.findall(r"[a-z0-9]+",text.casefold()))

def similarity(a,b):
    x,y=tokens(a),tokens(b)
    return len(x&y)/len(x|y) if x|y else 1.0

def evaluate(genome,archive):
    text=genome.text()
    length=len(text)
    novelty=1-max((similarity(text,a) for a in archive),default=0)
    setup_words=tokens(genome.setup)
    punch_words=tokens(genome.punchline)
    contrast=1-(len(setup_words&punch_words)/max(len(setup_words|punch_words),1))
    # Reward a readable two-line card, a short punchline, and textual diversity.
    brevity=max(0.0,1-abs(length-92)/150)
    balance=max(0.0,1-abs(len(genome.setup)-len(genome.punchline))/110)
    identity=1.0 if genome.setup.casefold().startswith("mimbo") else 0.0
    parts={"novelty":novelty,"brevity":brevity,"contrast":contrast,"balance":balance,"identity":identity}
    weighted=.33*novelty+.22*brevity+.20*contrast+.15*balance+.10*identity
    return {"score":round(weighted*100,4),"components":{k:round(v,6) for k,v in parts.items()},
            "reason":"Measured textual novelty, caption length, contrast, balance and character identity; not a humor judgment."}
