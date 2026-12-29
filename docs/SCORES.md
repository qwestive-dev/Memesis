# Score provenance

Memesis has four distinct evidence types, with different meanings.

| Evidence | Source | What the number means |
|---|---|---|
| Mimbo heuristic experiment | Deterministic genetic search run locally | Calculated novelty, brevity, contrast, balance, identity (0–100) |
| Direct LLM pilot | ChatGPT generated and assessed candidates directly in a development conversation | Subjective language-model judgment on five dimensions (0–10) |
| Direct archive review | ChatGPT assessed 16 shuffled archived champions | Recorded subjective scores, compared across early and late generations |
| Direct pairwise review | ChatGPT compared six island champions in 15 matchups | Recorded choices and order-dependent Elo ratings |

Mimbo's heuristic fitness values are real computed values, not arbitrary or randomly assigned scores. The direct pilot scores are actual model assessments recorded during four rounds of assistant-orchestrated selection. No human voted. The same model wrote and judged the candidates, so the pilot is neither independently blinded nor a verified external API run. It does not establish improved human humor.

The autonomous LLM integration supports independently configured creator and judge endpoints. Its wiring is tested using model test doubles, but an external endpoint still needs a live verification.

Run the local search and recompute its fitness:

```sh
python -m memesis mimbo --generations 100 --seed 99 --population 8 --state runs/mimbo-real.json
python -m memesis mimbo-audit --state runs/mimbo-real.json
```

Inspect [the recorded direct pilot](../examples/mimbo/pilot/README.md) and verify weighted arithmetic and lineage:

```sh
python -m memesis.mimbo.pilot examples/mimbo/pilot/assessments.json
```

Neither model judgment nor proxy fitness should be represented as measured human approval, verified virality or the definitive perfect meme.

The [archive review](../examples/mimbo/review/README.md) records the actual scores and reasons for 16 additional model judgments. The review was performed after the heuristic run, not used as its selection function.

The [strategy and migration experiments](../examples/experiments/README.md) are calculated local searches. The pairwise review is a post-search model assessment; it did not change the island runs.
