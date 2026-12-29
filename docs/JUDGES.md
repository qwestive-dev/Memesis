# Independent model judges

By default, Memesis calls one configured model with separate creator and judge prompts. To reduce shared-model preference, configure a second model:

```sh
export MEMESIS_MODEL="creator-model"
export MEMESIS_ENDPOINT="http://localhost:11434/v1/chat/completions"
export MEMESIS_JUDGE_MODEL="judge-model"
# Optional: separate judge endpoint
export MEMESIS_JUDGE_ENDPOINT="https://your-provider.example/v1/chat/completions"
# Optional: independent judge authentication (do not paste secrets into source)
export MEMESIS_JUDGE_API_KEY="YOUR_OWN_KEY"
python -m memesis run --backend model --generations 5 --max-model-calls 10 --state runs/independent.json
```

When the judge and creator endpoints differ, the creator's API key is not forwarded. Model mode has two requests per generation. Non-local endpoints require HTTPS; redirects are rejected. The model identifiers are stored in the checkpoint as creator and judge names.

This arrangement does not guarantee independently calibrated judgment. Score ranges, bias and stochastic behavior can differ among models. Keep seed, population and judging setup fixed during comparisons.

## Multiple model judges

For Mimbo, set `MEMESIS_PANEL_MODELS` to a comma-separated list of additional
model names, served by the primary judge's endpoint. Names must be distinct
and the panel is limited to five judges in total. Each judge sees a different
rotation of the shuffled batch. Each casts one vote for its top numerical
rating; plurality wins, with mean weighted score and candidate ID as
tie-breakers. This is an aggregation rule, not a guarantee of independent
preferences. The individual ballots, votes and mean scores are audited.

```sh
export MEMESIS_PANEL_MODELS="additional-judge-a,additional-judge-b"
python -m memesis mimbo --backend model --generations 5 \
  --max-model-calls 20 --state runs/panel.json
```

A three-judge panel requires four requests per generation (one creator plus
three judges). The budget is checked before any model call. Model names and
provider-reported token counts are recorded for successful completed rounds;
if a provider omits token usage, the response coverage count indicates that
the total is incomplete. Failed attempts cannot be reconstructed from a
successful-generation checkpoint. Cost is not inferred from tokens because
provider pricing varies. A failed round can be retried by resuming at the
last completed checkpoint rather than silently substituting a score.

## Pairwise review

```sh
python -m memesis mimbo-duel --state runs/adaptive.json \
  --count 4 --max-model-calls 6 --out runs/duels.json
```

The configured primary judge compares all six pairs among four archived
champions. Pair order and side are randomized from the recorded seed. Every
decision is saved immediately, with a reason and Elo ratings. A partial
output after an endpoint failure is marked incomplete; choose a new output
path to start a new trial. The source checkpoint is never modified. The
ratings are order-dependent estimates from that judge, not measured human
preferences.

See the [direct pairwise review](../examples/experiments/pairwise/README.md)
for a recorded development-conversation evaluation. It was not executed
through this external endpoint adapter.
