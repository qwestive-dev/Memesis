# Mimbo

Mimbo is an original ASCII robot. It tries to understand humor. Its body is recognizable, but its expression, pose, and jokes can evolve.

```text
  [___]
  |o o|
 /|_=_|\
  / \
```

## What actually evolves?

| Gene | Meaning |
|---|---|
| eyes | One of eight ASCII eye expressions |
| mouth | One of seven ASCII mouth expressions |
| pose | One of four postures |
| setup | The situation in the first caption line |
| punchline | The response in the second caption line |

The genotype is structured, validated data. The phenotype (the rendered ASCII character) is deterministically derived from it. It is not randomly chosen after selection.

## Real search, offline

```sh
python -m memesis mimbo --generations 100 --seed 99 --population 8 --state runs/mimbo.json
python -m memesis mimbo-audit --state runs/mimbo.json
python -m memesis mimbo-show --state runs/mimbo.json
python -m memesis mimbo-render --state runs/mimbo.json --out runs/mimbo.svg
```

The local algorithm generates initial candidates from a hand-authored procedural grammar. Each generation preserves the champion, creates mutated descendants, crosses the two best prior candidates, and introduces a fresh candidate. Fitness is actually calculated from measurable textual properties, not a random hash:

- Novelty: 33%, one minus maximum token-set similarity to prior winners.
- Brevity: 22%, proximity to a target card length.
- Contrast: 20%, different token vocabulary across setup and punchline.
- Balance: 15%, similar line lengths.
- Identity: 10%, setup starts with Mimbo.

This is a real genetic search, but the fitness function optimizes textual design proxies. It cannot prove that jokes are improving. It does not directly optimize visual appeal. A judge may reward novelty even if the new joke is weaker.

## Model-backed AI mode

```sh
export MEMESIS_MODEL="your-creator-model"
export MEMESIS_ENDPOINT="http://localhost:11434/v1/chat/completions"
export MEMESIS_JUDGE_MODEL="your-judge-model"
python -m memesis mimbo --backend model --generations 10 --max-model-calls 20 --state runs/mimbo-model.json
```

Model mode instead asks a generator to output genomes and an independent judge to score the actual ASCII phenotype and caption pair. The judge is blinded to ancestry, previous scores, and generation. The implementation has been tested with a test double, not a real external provider. Never disclose API keys in the repository.

## Recorded experiment

[100-generation history](../examples/mimbo/history.json), [winner](../examples/mimbo/champion.svg), [terminal](../examples/mimbo/terminal.txt). The history and SVGs are generated from a real local heuristic run; they are not AI humor ratings. The raw checkpoints can be recreated using the command above; the repository stores a compact champion history instead of every raw population.

## Expanded character vocabulary

The original vocabulary remains the default for archived seeds. For new
experiments use `--gene-pool expanded`: 13 eyes, 10 mouths, eight poses and
five optional inherited personality values. New local births draw uncommon
visual traits less often. The model creator receives the allowed vocabulary,
including personality for expanded genomes. The judge still sees the rendered
character and captions, not hidden persona metadata.

![Character reference](../assets/mimbo/character-sheet.svg)

The `adaptive` strategy increases exploration when captions converge or a
champion persists, and resets all challenger slots every 25 generations.
`tournament` selects parent pairs from randomly drawn competitors by prior
rank. `fresh` is the non-inheriting challenger control that keeps the prior
champion but produces entirely fresh competitors. `classic` preserves the
original search algorithm.

Use [the experimental results](../examples/experiments/README.md) to compare
these policies. None of them retrains the underlying model.

## Genome identity

[DNA fingerprints](DNA.md) identify normalized genomes and their distinct birth
records. The [recorded cards](../examples/dna/README.md) illustrate the actual
champions from the seed-99 archive and the Multiverse.
