# Repeatability: offline replicate sweep

The sample sweep ran 5 seeds × 100 generations (500 generations total). These are actual executions of the offline simulation, not model outputs.

Read [the recorded summary](../examples/sweep/summary.json). Every replicate runs the same mutation and selection code with a different seeded fixture population. The champion fitness values are arbitrary synthetic estimates and should never be used to conclude a meme is better.

```sh
python -m memesis sweep --seeds 11 22 33 44 55 --generations 100 --out runs/sweep100
```

Each output directory contains complete per-seed checkpoints and a summary. Only the summary is committed to keep repository size small. The full raw data can be regenerated offline.

The summary contains mean normalized-caption diversity, standard deviation across seeds, champion turnover, actual created candidate counts and origin categories. This is a systems exercise validating throughput, ancestry and persistence, not an empirical study of humor.
