# Live model trials

This directory is reserved for completed external model runs, executed by the
[manual live trial workflow](../../.github/workflows/live-trial.yml).
No run is included until a provider has actually responded and the complete
ledger has passed verification.

Each `run-*.json` contains the model names, GitHub run identifiers, model request
bodies and parsed responses (without authorization headers), hashes of provider response
IDs if supplied, reported token usage, all candidates, scores, lineages and
selection decisions. Failed trials remain partial artifacts, not published results.

Verify an archived ledger locally without another API call:

```sh
python -m scripts.verify_live_trial examples/live/run-RUN_ID-ATTEMPT.json
```

Verification reconstructs the experiment using the saved model responses and
checks the resulting checkpoint. Response ID hashes and raw-response hashes are
recorded metadata, not cryptographic proof of the provider's identity.
A model score is not a measurement of human humor. A seed fixes the selection
and blind-shuffle order, not an external model's sampling.
