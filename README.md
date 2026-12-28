<p align="center"><img src="assets/memesis.svg" alt="MEMESIS — The hunt for AI to find the perfect meme." width="100%"></p>

# Memesis

**The hunt for AI to find the perfect meme.**

An autonomous, feedback-driven evolutionary experiment. Start with a population of memes, let an artificial judge choose what survives, and let a generator use that feedback to create the next generation. No human voting. No manually selected champion.

The goal is not to declare an objective winner of human humor. It is to observe what happens when a machine tries to optimize humor according to its own judgments.

> **Status:** experimental CLI, v0.1.0. The included offline fixture run demonstrates the pipeline, not genuine model evaluations. Live mode requires a compatible model endpoint.

## Start the experiment

Python 3.10+; no third-party runtime dependencies.

```sh
python -m memesis run --backend demo --generations 20 --seed 42 --state runs/demo.json
python -m memesis status --state runs/demo.json
python -m memesis lineage --state runs/demo.json
python -m memesis stats --state runs/demo.json
python -m memesis audit --state runs/demo.json
python -m memesis export --state runs/demo.json --out runs/champion.md
```

The demo is a deterministic simulation using scripted candidates and synthetic scoring. To make a real model generate and judge memes, use live mode:

```sh
export MEMESIS_MODEL="your-model-name"
export MEMESIS_ENDPOINT="http://localhost:11434/v1/chat/completions"
# For an authenticated provider, set MEMESIS_API_KEY in your shell.
python -m memesis run --backend model --generations 10 --state runs/live.json
```

The endpoint must support the chat-completions request/response shape. Local endpoints and HTTPS endpoints are supported. The model must return structured JSON. No external endpoint is called in demo mode. The example localhost endpoint is a configuration example, not a bundled model server. Keep tokens, provider costs and permissions in mind.

## The loop

```text
                 +-------------------------+
                 |  INITIAL POPULATION     |
                 +------------+------------+
                              |
                              v
       +--------->  BLIND AI EVALUATION
       |                      |
       |                      v
       |               SELECT CHAMPION
       |                      |
       |                      v
       |             MUTATE / CROSSOVER
       |                      |
       |               FRESH IMMIGRANT
       |                      |
       +----------------------+
```

A population includes the previous champion, mutated or crossover descendants, and at least one fresh meme. The judge receives randomized candidate IDs and only their content, not their ancestry or prior scores. The best-scoring candidate survives. Its lineage and all candidate evaluations are saved as the experiment runs.

### What gets measured?

| Dimension | Weight |
|---|---:|
| Humor | 40% |
| Originality | 25% |
| Relatability | 15% |
| Shareability | 15% |
| Clarity | 5% |

Scores are subjective model estimates in live mode and synthetic fixture values in demo mode. They do not represent human approval, measured virality or confirmed improvement. A champion may score lower in a later generation if the judge changes its assessment.

## What's in the repository?

- `memesis/` — evolution engine, model adapter, deterministic demo, CLI and persistence.
- `assets/` — hand-built ASCII logotype and matching vector assets.
- `docs/` — experiment protocol, architecture, limitations and roadmap.
- `examples/` — reproducible offline history and champion export.
- `tests/` — engine, validation, persistence and blind-judging tests.
- `.github/` — CI and contribution templates.

## Explore the demo

[Champion](examples/champion.md) · [Lineage](examples/lineage.txt) · [Ancestry graph](examples/ancestry.md) · [Metrics](examples/stats.txt) · [CSV](examples/evaluations.csv) · [Raw checkpoint](examples/demo-20.json)

The sample files are reproducible offline fixtures, not model results.

## Experiment provenance

The state file records the backend, model identifier (if any), seed, population size, scores, ancestry, and every generation. Demo and live runs use separate state files and cannot be silently mixed. No model weights are retrained.

Resume by running the same command again. `--generations 10` means ten **additional** generations. The default count is 10 per invocation; configure the count and the optional delay explicitly. A model run performs two requests per completed generation, barring errors; the process stops on a malformed response rather than inventing missing scores.

See [the protocol](docs/PROTOCOL.md), [architecture](docs/ARCHITECTURE.md), and [limitations](docs/LIMITATIONS.md).

## Development

```sh
python -m unittest discover -s tests -v
python -m memesis --help
```

Contributions welcome: new mutation strategies, independent judges, diversity metrics and reproducible benchmarks. Read [CONTRIBUTING.md](CONTRIBUTING.md).

**Generate. Evaluate. Mutate. Repeat.**
