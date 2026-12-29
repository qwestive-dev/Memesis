# Repeatability: offline replicate sweep

Five independent Mimbo searches ran for 100 generations each, using different
seeds and the same population size and fitness function. The recorded
[summary](../examples/sweep/summary.json) represents actual executions of the
genetic search, with all checkpoints audited before aggregation.

```sh
python -m memesis sweep --seeds 11 22 33 44 55 --generations 100 --population 8 --out runs/mimbo-sweep
```

Each output directory contains complete per-seed checkpoints and a summary.
Only the summary is committed; the full data can be regenerated locally.

The summary reports candidate counts, visual diversity, champion turnover and
final fitness (mean and standard deviation across seeds). Fitness is
calculated from text novelty, brevity, contrast, balance and identity. These
are reproducibility measurements, not evidence about human humor.
