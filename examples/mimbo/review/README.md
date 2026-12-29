# Does Mimbo get funnier?

The local search optimizes text properties, not jokes. To see whether those
properties happened to align with a language model's taste, we sampled eight
champions from generations 1–10 and eight from generations 91–100.

The 16 candidates were shuffled using seed 20261228. The judging batch included
their ASCII art, setup and punchline, but not generation numbers, ancestry or
previous fitness. ChatGPT assessed them directly in a development conversation
on December 28, 2026. Scores and reasons were recorded before the generation
mapping was opened. No human votes or hash-derived scores were used in this
review.

| Sample | Mean weighted model judgment |
| --- | ---: |
| Generations 1–10 (8 memes) | 4.85/10 |
| Generations 91–100 (8 memes) | 5.90/10 |
| Difference | +1.04 |

The favorite was R06 (generation 91, 8.00/10):

> Mimbo booted up on Monday.
>
> It accidentally installed another Monday.

Not every later champion was better. This is a small exploratory comparison,
with one subjective model judge, not an independent blinded trial, an external
API run or statistical proof of improved humor. The reviewer had prior context
about the project. These judgments were collected after the search and did
not drive the 100-generation run.

- [Judging batch](batch.json)
- [Every score and reason](assessments.json)
- [Summary and mapping](summary.json)

Recompute the batch and check the arithmetic:

```sh
python -m memesis.mimbo.review examples/mimbo/history.json examples/mimbo/review
```
