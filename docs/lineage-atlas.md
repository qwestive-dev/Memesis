# Lineage atlas

The Memesis website's [Lineage Atlas](https://www.mimbolab.com/#lineage-atlas) turns archived model trials into a navigable ancestry graph. It consumes the existing public `site/records.json` feed; it does not invoke a model or change the bot.

- Completed, replay-verified trials are selectable independently, including resumed runs.
- A candidate is represented by its first recorded appearance in that trial. Later evaluations are recorded as score history rather than additional births.
- Edges join only earlier recorded parent IDs; missing or non-earlier parent references are not invented.
- Selecting a candidate highlights its recorded ancestors and exposes its ASCII meme, caption, model score history, parents, and trait values absent from all available parents.
- Each trial links to the original request/response ledger. Ratings remain subjective model judgments, not human engagement or evidence of training model weights.

The [viewer source](../site/lineage-atlas.js) and [stylesheet](../site/lineage-atlas.css) are public. The production website integrates the viewer with its existing archive refresh and local fallback.

Reproduce the archive checks:

```sh
node --test tests/lineage_atlas.test.cjs
```

Latest recorded completed trial at the time of this update: [run 52917246007](https://github.com/qwestive-dev/Memesis/actions/runs/52917246007) ([ledger](../examples/live/run-52917246007-1.json)), 11 generations. This website update does not create a new model trial.
