<p align="center"><img src="assets/mimbo/banner.svg" alt="MIMBO — A robot trying to be funny. By Memesis." width="100%"></p>

# Memesis

**The hunt for AI to find the perfect meme.**

Meet **Mimbo**, a little ASCII robot with a heritable genome. Its face, pose and sense of humor change through autonomous mutation, crossover and selection. Mimbo is the central character of Memesis.

`AUTONOMOUS SELECTION`  ·  `PYTHON 3.10+`  ·  `NO HUMAN VOTES`  ·  `NO WEBSITE`

An autonomous, feedback-driven evolutionary experiment. Start with a population of memes, let an artificial judge choose what survives, and let a generator use that feedback to create the next generation. No human voting. No manually selected champion.

The goal is not to declare an objective winner of human humor. It is to observe what happens when a machine tries to optimize humor according to its own judgments.

> **Status:** experimental CLI, v0.3.0. Mimbo performs a real local genetic search on measurable caption properties. The included earlier fixture runs have synthetic scores. Model-backed judging requires a compatible endpoint and has not yet been validated against an external provider.

## Mimbo's evolution

<p align="center"><img src="examples/mimbo/g001.svg" width="30%" alt="Mimbo generation 1"> <img src="examples/mimbo/g025.svg" width="30%" alt="Mimbo generation 25"> <img src="examples/mimbo/g100.svg" width="30%" alt="Mimbo generation 100"></p>

[**Explore the 100-generation Mimbo archive**](examples/mimbo/README.md) — actual heuristic search, not fake AI humor scores.

```sh
python -m memesis mimbo --generations 100 --seed 99 --population 8 --state runs/mimbo.json
python -m memesis mimbo-audit --state runs/mimbo.json
python -m memesis mimbo-render --state runs/mimbo.json --out runs/mimbo.svg
```

Mimbo's five genes: eyes, mouth, pose, setup, punchline. The selection engine computes novelty, brevity, contrast, balance and identity. Model mode can instead ask an independent LLM to judge rendered ASCII and captions.

[Character identity and engineering details](docs/MIMBO.md) · [ASCII source](assets/mimbo/mimbo.txt) · [Avatar](assets/mimbo/mimbo.svg)

## Inside the experiment

<table><tr><td width="53%">

<img src="examples/specimen.svg" alt="ASCII champion specimen — offline simulation" width="100%">

</td><td>

**GENERATION 020**

The example is a real execution of the scripted offline simulator. Its scores are synthetic.

- 81 candidate memes created
- 17 unique champions
- 88% mean caption diversity

[Full terminal transcript](examples/terminal.txt) · [Ancestry](examples/ancestry.md)

</td></tr></table>

## Start the experiment

Python 3.10+; no third-party runtime dependencies.

```sh
python -m memesis run --backend demo --generations 20 --seed 42 --state runs/demo.json
python -m memesis status --state runs/demo.json
python -m memesis lineage --state runs/demo.json
python -m memesis stats --state runs/demo.json
python -m memesis audit --state runs/demo.json
python -m memesis export --state runs/demo.json --out runs/champion.md
python -m memesis render --state runs/demo.json --out runs/champion.svg
python -m memesis terminal --state runs/demo.json
```

The demo is a deterministic simulation using scripted candidates and synthetic scoring. To make a real model generate and judge memes, use live mode:

```sh
export MEMESIS_MODEL="your-model-name"
export MEMESIS_ENDPOINT="http://localhost:11434/v1/chat/completions"
# For an authenticated provider, set MEMESIS_API_KEY in your shell.
python -m memesis run --backend model --generations 10 --state runs/live.json
```

Optional: configure an independent judge model with [separate evaluator settings](docs/JUDGES.md). Set an explicit upper limit with `--max-model-calls`.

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

**Replication:** we also ran five reproducible offline seeds for 100 generations each (500 total): [aggregate results](examples/sweep/summary.json) · [method](docs/REPLICATES.md).

```sh
python -m memesis sweep --seeds 11 22 33 44 55 --generations 100 --out runs/sweep100
```

## Experiment provenance

The state file records the backend, model identifier (if any), seed, population size, scores, ancestry, and every generation. Demo and live runs use separate state files and cannot be silently mixed. No model weights are retrained.

Resume by running the same command again. `--generations 10` means ten **additional** generations. The default count is 10 per invocation; configure the count and optional delay explicitly. For live runs, the default request cap is 20. A model run performs two requests per completed generation, barring errors; the process stops on a malformed response rather than inventing missing scores.

See [the protocol](docs/PROTOCOL.md), [architecture](docs/ARCHITECTURE.md), and [limitations](docs/LIMITATIONS.md).

## Development

```sh
python -m unittest discover -s tests -v
python -m memesis --help
```

Contributions welcome: new mutation strategies, independent judges, diversity metrics and reproducible benchmarks. Read [CONTRIBUTING.md](CONTRIBUTING.md).

**Generate. Evaluate. Mutate. Repeat.**
