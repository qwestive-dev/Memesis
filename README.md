<p align="center"><img src="assets/mimbo/banner.svg" alt="MIMBO — A robot trying to be funny. By Memesis." width="100%"></p>

# Memesis

**The hunt for AI to find the perfect meme.**

Meet **Mimbo**, a little ASCII robot with a heritable genome. Its face, pose and sense of humor change through autonomous mutation, crossover and selection. Mimbo is the central character of Memesis.

`AUTONOMOUS SELECTION`  ·  `PYTHON 3.10+`  ·  `NO HUMAN VOTES`  ·  `NO WEBSITE`

An autonomous, feedback-driven evolutionary experiment. Start with a population of memes, let an artificial judge choose what survives, and let a generator use that feedback to create the next generation. No human voting. No manually selected champion.

The goal is not to declare an objective winner of human humor. It is to observe what happens when a machine tries to optimize humor according to its own judgments.

> **Status:** experimental CLI, v0.3.1. Mimbo runs a real genetic search with computed fitness. The repository also records actual language-model judgments from a four-round direct AI pilot. The autonomous external model endpoint still requires live verification. See [score provenance](docs/SCORES.md).

## Mimbo's evolution

<p align="center"><img src="examples/mimbo/g001.svg" width="30%" alt="Mimbo generation 1"> <img src="examples/mimbo/g025.svg" width="30%" alt="Mimbo generation 25"> <img src="examples/mimbo/g100.svg" width="30%" alt="Mimbo generation 100"></p>

[**Explore the 100-generation Mimbo archive**](examples/mimbo/README.md) — real computed fitness from an audited genetic search.

```sh
python -m memesis mimbo --generations 100 --seed 99 --population 8 --state runs/mimbo.json
python -m memesis mimbo-audit --state runs/mimbo.json
python -m memesis mimbo-render --state runs/mimbo.json --out runs/mimbo.svg
```

Mimbo's five genes: eyes, mouth, pose, setup, punchline. The selection engine computes novelty, brevity, contrast, balance and identity. Model mode can instead ask an independent LLM to judge rendered ASCII and captions.

[Character identity and engineering details](docs/MIMBO.md) · [ASCII source](assets/mimbo/mimbo.txt) · [Avatar](assets/mimbo/mimbo.svg)

## Results — two distinct forms of real evaluation

| Experiment | Results | Score provenance |
|---|---:|---|
| [Local character evolution](examples/mimbo/README.md) | 100 generations, 701 candidates, 202 distinct ASCII phenotypes | Measured algorithmic fitness (0–100) |
| [Direct AI judging pilot](examples/mimbo/pilot/README.md) | 4 rounds, 13 unique candidates, 16 direct evaluations | Actual LLM judgments (0–10) |

### Direct AI pilot champion

```text
  [___]
  |^ ^|
 /|_v_|\
  / \
```

> Mimbo finally achieved inner peace.  
> Your 7-day free trial has ended.

**Weighted model judgment: 9.115/10.** The score is an actual direct language-model assessment, not a hash-generated fixture. The same ChatGPT model created and evaluated the candidates in the development conversation; the pilot was assistant-orchestrated, not independently blinded or an external API execution. The scores do not prove human humor or objective improvement.

[All evaluations and written reasoning](examples/mimbo/pilot/assessments.json) · [Score methodology](docs/SCORES.md)

## Start the experiment

Python 3.10+; no third-party runtime dependencies. To run Mimbo's genuine offline search:

```sh
python -m memesis mimbo --generations 100 --seed 99 --population 8 --state runs/mimbo.json
python -m memesis mimbo-audit --state runs/mimbo.json
python -m memesis mimbo-show --state runs/mimbo.json
python -m memesis mimbo-render --state runs/mimbo.json --out runs/mimbo.svg
```

To configure autonomous LLM generation and evaluation:

```sh
export MEMESIS_MODEL="your-model-name"
export MEMESIS_ENDPOINT="http://localhost:11434/v1/chat/completions"
# For an authenticated provider, set MEMESIS_API_KEY in your shell.
python -m memesis mimbo --backend model --generations 10 --max-model-calls 20 --state runs/mimbo-model.json
```

Optional: configure an independent judge model with [separate evaluator settings](docs/JUDGES.md). Set an explicit upper limit with `--max-model-calls`.

The endpoint must support the chat-completions request/response shape. Local endpoints and HTTPS endpoints are supported. The model must return structured JSON. No external endpoint is called in heuristic or fixture mode. The example localhost endpoint is a configuration example, not a bundled model server. Keep tokens, provider costs and permissions in mind.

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

### Model judgment dimensions

| Dimension | Weight |
|---|---:|
| Humor | 40% |
| Originality | 25% |
| Relatability | 15% |
| Shareability | 15% |
| Clarity | 5% |

Model judgments are subjective estimates. The local Mimbo search instead uses an explicit numerical fitness formula based on measurable properties. Neither represents established human approval, measured virality, or guaranteed improvement. A champion may score lower in a later generation if the judge changes its assessment.

## What's in the repository?

- `memesis/` — evolution engine, model adapter, deterministic demo, CLI and persistence.
- `assets/` — hand-built ASCII logotype and matching vector assets.
- `docs/` — experiment protocol, architecture, limitations and roadmap.
- `examples/` — reproducible offline history and champion export.
- `tests/` — engine, validation, persistence and blind-judging tests.
- `.github/` — CI and contribution templates.

## Legacy fixture and regression experiments

The original scripted simulator is retained as a software-validation fixture. Its synthetic scoring is distinct from Mimbo's computed fitness and direct AI assessments. [Legacy data and reproducibility instructions](examples/README.md) · [Five-seed fixture sweep](docs/REPLICATES.md).

## Experiment provenance

The state file records the backend, model identifier (if any), seed, population size, scores, ancestry, and every generation. Demo and live runs use separate state files and cannot be silently mixed. No model weights are retrained.

Resume by running the same command again. `--generations 10` means ten **additional** generations. The default count is 10 per invocation; configure the count and optional delay explicitly. For live runs, the default request cap is 20. A model-backed run performs two requests per completed generation, barring errors; the process stops on a malformed response rather than inventing missing scores.

See [the protocol](docs/PROTOCOL.md), [architecture](docs/ARCHITECTURE.md), and [limitations](docs/LIMITATIONS.md).

## Development

```sh
python -m unittest discover -s tests -v
python -m memesis --help
```

Contributions welcome: new mutation strategies, independent judges, diversity metrics and reproducible benchmarks. Read [CONTRIBUTING.md](CONTRIBUTING.md).

**Generate. Evaluate. Mutate. Repeat.**
