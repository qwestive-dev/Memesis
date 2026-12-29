# Search experiments

Three local experiments accompany the original seed-99 Mimbo archive. All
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

## Matched migration study

Does swapping champions actually help? We repeated the expanded adaptive
search with four independent groups of seeds (97, 197, 297, 397). Each group
has two arms: three isolated islands and a three-island ring exchanging
champions after every ten rounds. Both arms have the same population size
(eight), seed assignments, and 60-generation budget. Everything before the
first exchange is identical within each pair.

<img src="../../assets/mimbo/migration-comparison.svg" width="100%" alt="Four seed groups with final average fixed-reference fitness for migrating and isolated populations">

| Group seed | Isolated | Migration | Difference |
|---|---:|---:|---:|
| 97 | 91.41 | 91.09 | -0.31 |
| 197 | 85.82 | 87.38 | +1.57 |
| 297 | 87.96 | 89.71 | +1.75 |
| 397 | 81.78 | 91.55 | +9.77 |

Across 1,440 generations and 10,104 created candidates, there were 60
recorded migration events and 15 migrants that won on arrival. The average
difference in final fixed-reference fitness was +3.19 points; caption
diversity changed by -0.17 distinct captions per island. The final
champions were scored against the same fixed eight-caption reference corpus
as the strategy benchmark. This avoids comparing scores calculated against
different evolving novelty archives directly.

One large gain drives much of the mean. With only four paired groups,
these are descriptive results, not evidence of a general advantage or
better humor. Interacting islands within a ring are not independent
replicates.

[Full paired records and reference corpus](migration.json)

```sh
python -m memesis mimbo-migration-study --seeds 97 197 297 397 --generations 60 --islands 3 --population 8 --interval 10 --out runs/migration-study
```

These commands write full per-run checkpoints locally; only compact summaries
are committed. Use new output directories for different configurations.
Reproduce all published strategy, migration and pairwise summaries with
`python -m scripts.verify_experiments`.

