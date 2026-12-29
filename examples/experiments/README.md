# Search experiments

Two new local experiments accompany the original seed-99 Mimbo archive. All
runs completed, and each checkpoint was audited. These results measure the
implemented fitness function and population dynamics, not how funny people
find the memes.

## Matched strategy comparison

Four strategies, three paired seeds, 100 generations, eight candidates per
population: 1,200 generations and 8,412 newly created candidates.

| Strategy | Mean final fixed-reference fitness | Mean distinct captions |
|---|---:|---:|
| Classic | 85.70 | 272.67 |
| Adaptive | 84.27 | 284.33 |
| Tournament | 88.52 | 276.33 |
| Fresh challengers | 90.17 | 334.00 |

The fresh-challenger control performed best on this particular proxy and
also had the broadest caption coverage. This is a useful negative result:
inheritance did not beat the simpler challenger strategy on this benchmark.
It does not establish that any strategy improves humor. Three paired seeds
are insufficient for a confident general conclusion. Reference fitness is
computed against a common eight-caption corpus from a different seed.

[Full recorded summary](policies.json)

```sh
python -m memesis mimbo-benchmark --seeds 11 22 33 --generations 100 --population 8 --out runs/policy-benchmark
```

## Island migration

Three expanded adaptive populations evolved for 100 generations with
migration every ten rounds. A donor champion was copied into a fresh slot
on its neighboring island, unless doing so duplicated an existing genome.
The recipient still had to compete against its own incumbent.

27 migration events were recorded; five migrants won their receiving batch
at birth. The experiment checks every migrant against the donor's actual
prior-generation genome. No claim is made that migration improves humor
or fitness relative to a non-migrating control.

[Full recorded summary](islands.json)

```sh
python -m memesis mimbo-islands --seed 97 --islands 3 --generations 100 --population 8 --interval 10 --out runs/island-experiment
```

Both commands write full per-run checkpoints locally; only compact summaries
are committed. Use new output directories for different configurations.
