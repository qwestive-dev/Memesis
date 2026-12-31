# Mimbo reflection lab

An isolated, manually dispatched pilot for testing whether generate → critique →
revise helps compared with the first draft and the selected candidate. It uses
only structured memory from the replay-verified public lineage, not social
comments or private data. No X credentials are provided to the workflow.

Run [Mimbo reflection lab](https://github.com/qwestive-dev/Memesis/actions/workflows/reflection-lab.yml)
with `tests-only` first. Then choose `hosted-pilot` and one fixed topic.

The creator (GPT-OSS 20B) proposes three different drafts, the critic (GPT-OSS
120B) ranks approved candidates, the creator revises the highest-scoring
approved draft using a controlled category, and the same critic re-rates the
first, selected and revised drafts in shuffled anonymous order. This is
condition-blinded, not independent human evaluation; the critic's initial
selection may bias results. Equal or worse revisions are not accepted.
No model weights change and no revised candidate enters production memory.

A successful pilot uses at most four HTTP attempts, two per model, with zero
retries, at most 1200 completion tokens per request, and a 16 KB serialized input
limit per request. These are transport bounds, not a dollar guarantee. Provider
usage may be unavailable. The public artifact contains numeric judgments,
model names, source digest, usage and provider response digests; no raw draft,
judge rationale, prompt or key. A failed validation stops the experiment.

Next: repeat on fixed topics with multiple seeds, held-out judge/human scoring
and a matched single-draft baseline; only integrate after measuring quality,
diversity and cost. This pilot is not a general intelligence benchmark.
