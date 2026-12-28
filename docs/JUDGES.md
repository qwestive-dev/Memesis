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
