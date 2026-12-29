<p align="center">
  <img src="assets/mimbo/banner.svg" width="100%" alt="memesis — a robot trying to be funny.">
</p>

<div align="center">

[Run it](#run-it) · [Evolution archive](examples/mimbo/README.md) · [AI judgments](examples/mimbo/review/README.md) · [How it works](docs/MIMBO.md)

</div>

## What if a machine could develop its own taste in memes?

Memesis is an experiment in machine-selected humor. Its subject is **Mimbo**, a tiny ASCII robot that keeps changing its expression, posture and jokes. Each round keeps a winner, introduces mutations and lets the resulting population compete again. No human votes.

The point isn't to certify the funniest meme on Earth. It's to see what survives when the machine chooses for itself.

## A look at the experiment

<img src="assets/mimbo/archive.svg" width="100%" alt="Mimbo at generations 1, 25, 50 and 100 of the local genetic search">

| 100 generations | 701 candidates created | 202 visual phenotypes |
| --- | --- | --- |

The archive is a reproducible genetic search with calculated fitness. The score measures novelty and caption characteristics; it's not a laughter meter. Novelty also gets harder as the archive grows, so the score isn't expected to increase monotonically.

[Full history](examples/mimbo/history.json) · [Evolution gallery](examples/mimbo/README.md) · [Fitness formula](docs/MIMBO.md#real-search-offline) · [Five-seed sweep](examples/sweep/README.md)

## Run it

Python 3.10 or newer. No API key or third-party runtime packages needed for local search.

```sh
git clone https://github.com/qwestive-dev/Memesis.git
cd Memesis

python -m memesis mimbo --generations 20 --state runs/mimbo.json
python -m memesis mimbo-show --state runs/mimbo.json
python -m memesis mimbo-audit --state runs/mimbo.json
```

To export a champion:

```sh
python -m memesis mimbo-render --state runs/mimbo.json --out runs/mimbo.svg
```

To revisit an earlier champion or export its entire timeline:

```sh
python -m memesis mimbo-show --state runs/mimbo.json --generation 1
python -m memesis mimbo-history --state runs/mimbo.json --out runs/champions.csv
```

The CSV includes the winning genome, parents, fitness and scoring backend for each generation.

To inspect the competition rather than only the winner:

```sh
python -m memesis mimbo-population --state runs/mimbo.json --generation 1
python -m memesis mimbo-stats --state runs/mimbo.json
```

The population view includes the ranking, individual captions and judge feedback. The statistics command summarizes the actual checkpoint; it does not generate new ratings.

The state file is a checkpoint. Run the same command again to continue where it left off. A new seed or model belongs in a separate state file.

## How Mimbo evolves

```text
  [___]     1. read the current gene pool
  |o o|     2. score candidates
 /|_=_|\    3. keep the winner
  / \      4. mutate / cross / introduce fresh genes
             5. repeat
```

A genome carries five fields: eyes, mouth, pose, setup and punchline. The character renderer keeps Mimbo recognizable while the search changes its genes. The local path uses a small procedural grammar and a weighted fitness function.

In model mode, the creator proposes genomes and a separate judging prompt sees only shuffled ASCII characters and captions, without their ancestry or previous scores.

```sh
export MEMESIS_MODEL="your-model-name"
export MEMESIS_ENDPOINT="http://localhost:11434/v1/chat/completions"
python -m memesis mimbo --backend model --generations 10 \
  --max-model-calls 20 --state runs/mimbo-model.json
```

The endpoint must support chat completions and return structured JSON. A different judge model or endpoint can be configured separately; see [model configuration](docs/JUDGES.md).

## Does it actually get funnier?

We asked ChatGPT to score a shuffled sample of 16 champions from the local
run, without showing their generations or previous fitness scores.

| Early (gen 1–10) | Late (gen 91–100) |
| ---: | ---: |
| 4.85/10 | 5.90/10 |

The favorite was from generation 91:

> Mimbo booted up on Monday.
>
> It accidentally installed another Monday.

These are direct model judgments, not generated test scores. The sample is small
and subjective; it is not an independent trial or proof of improvement.

[See the comparison and every judgment](examples/mimbo/review/README.md)

## An AI-driven pilot

Four rounds of direct language-model judging were conducted in the development conversation. The same model wrote and assessed the candidates, with no human selection. There were 13 unique candidates and 16 judgments.

> Mimbo finally achieved inner peace.
>
> Your 7-day free trial has ended.

**9.115 / 10** — the recorded weighted judgment for the final pilot champion.

[Read the pilot](examples/mimbo/pilot/README.md) · [Raw assessments](examples/mimbo/pilot/assessments.json)

The pilot is a direct LLM assessment, not an independent blinded trial or a live API execution. Model-mode wiring is implemented and tested, but an external endpoint still needs live validation. The [score provenance notes](docs/SCORES.md) describe the recorded model judgments and calculated fitness.

## Under the hood

| Path | What lives there |
| --- | --- |
| [`memesis/mimbo/`](memesis/mimbo/) | Character genome, genetic search, judge adapter and renderer |
| [`memesis/`](memesis/) | CLI, model transport, checkpoint and original experimental loop |
| [`examples/`](examples/) | Saved results and regeneration commands |
| [`tests/`](tests/) | Unit, integration and archived-run regression tests |
| [`docs/`](docs/) | [Protocol](docs/PROTOCOL.md), [architecture](docs/ARCHITECTURE.md), [limitations](docs/LIMITATIONS.md) |

```sh
python -m unittest discover -s tests -v
python scripts/render_readme_assets.py
```

Questions or new mutation ideas? See [contributing](CONTRIBUTING.md) or [open an issue](https://github.com/qwestive-dev/Memesis/issues/new).

<sub>Memesis is an experimental search algorithm, not a model trained to understand human humor.</sub>
