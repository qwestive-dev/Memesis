# Experiment protocol

**Question:** What happens to model-generated memes under recurrent selection by a model judge?

## Setup

- Initialize a seed, population size, backend and model identifier.
- Start every independent experiment in a fresh state file.
- Run a fixed number of generations. Use identical settings when comparing replicates.
- Do not manually choose winners; the highest weighted score survives.
- Preserve the full candidate population and score vector, not only the best result.

## Generation

The first population consists of seed concepts. Later populations retain the previous champion, introduce mutated descendants, optionally combine two parents, and always introduce a fresh concept. This diversity injection can reduce, but does not eliminate, convergence.

The judge sees a shuffled list of opaque identifiers and meme content, not ancestry or scores. This is partial blinding: a judge using the same model family may still recognize patterns.

## Measurements

Report unique champions, turnover, exact normalized caption diversity, candidate counts, score trajectories and lineage. Scores are internal measures, not empirical human humor preferences.

## Reproducibility

Mimbo’s local genetic search is seeded and deterministic, with calculated text fitness. Live generation is not guaranteed deterministic, even with the same input seeds. Record model name and version externally when the provider exposes it.

Future work: multiple independent judges; frozen held-out evaluator; counterbalanced pairwise comparisons; explicit diversity metrics; human evaluation as a separate validation study only (not part of selection).
