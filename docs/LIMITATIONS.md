# Limitations and research integrity

- **The perfect meme is an aspiration.** An AI score cannot establish objectively perfect humor.
- **No model retraining.** The evolution happens over discrete meme artifacts and feedback prompts.
- **Reward hacking.** A generator may optimize stylistic quirks of the judge instead of improving comedy.
- **Judge bias.** Generator and judge may use the same model. Blinding prevents explicit generation/score leakage but cannot eliminate shared preferences.
- **Drift.** A previous champion is rescored every round; scores from different batches are not interchangeable.
- **Visual scope.** Mimbo renders a fixed-width ASCII phenotype with a two-line joke. Elaborate image generation is outside the current experiment.
- **Proxy fitness.** Local search measures text characteristics rather than humor. The model judgments are subjective and post-search review is not a live provider trial.
- **Live reliability.** Compatible endpoints vary in their structured JSON adherence, costs and behavior. The current implementation stops on invalid output.
- **Security.** Model outputs are untrusted text. The engine does not run generated code. Prompt injection and inappropriate content are still possible.
- **Comparison limits.** Proxy fitness changes with its novelty archive; use the fixed-reference benchmark for controlled comparisons. The fresh-challenger control can outperform genetic inheritance. Multi-model panels can share biases, and Elo depends on match order.
- **Concurrency.** A single writer must own a checkpoint.
