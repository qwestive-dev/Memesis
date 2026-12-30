# Live model trials

This directory holds complete external model ledgers and explicitly labeled partial projections, executed by the
[manual live trial workflow](../../.github/workflows/live-trial.yml).
Complete ledgers are included only after replay verification. [Model trial diagnostics](diagnostics.md) compares the actual responses for repetition, inheritance, score changes, and reported token usage. The historical
`partial-52637686405.json` is a separately labeled public projection from the
first external run artifact: its checkpoint and digest were checked, but
the run stopped in generation two before full replay verification. It includes
only the public results rather than request bodies or provider metadata.
The later [partial run 52644629411](partial-52644629411.json) recorded three
completed rounds (59.5, 62 and 68) before the provider returned HTTP 429.
Its checkpoint and digest were checked; it is not a completed or replay-verified trial.

The first complete archived run, [52644148009](run-52644148009-1.json),
contains two generations and four recorded model responses.

Each `run-*.json` contains the model names, GitHub run identifiers, model request
bodies and parsed responses (without authorization headers), hashes of provider response
IDs if supplied, reported token usage, all candidates, scores, lineages and
selection decisions. Failed trials are not published as completed ledgers.

Verify an archived ledger locally without another API call:

```sh
python -m scripts.verify_live_trial examples/live/run-RUN_ID-ATTEMPT.json
```

Generate the diagnostics report (no model calls):

```sh
python -m scripts.trial_report --out examples/live/diagnostics.md
python -m scripts.trial_report --format json
```

Verification reconstructs the experiment using the saved model responses and
checks the resulting checkpoint. Response ID hashes and raw-response hashes are
recorded metadata, not cryptographic proof of the provider's identity.
A model score is not a measurement of human humor. A seed fixes the selection
and blind-shuffle order, not an external model's sampling.
