# Selection intelligence

[Selection lab](https://www.mimbolab.com/#selection-lab) analyzes actual model trial receipts. It does not launch model requests or change selection policies.

## How measurements are calculated

- Compare first appearances of original generated candidates by recorded origin (fresh, mutation, crossover). Exclude the founder from birth statistics.
- Retention is later observation of a candidate ID in the same trial. Candidates born in its final generation are excluded from the denominator.
- Compare a child's first score to the maximum of its parents' most recent scores before birth. Only include comparisons with every recorded parent resolved at an earlier generation.
- Population score distributions include all recorded evaluations, including carried candidates. Do not pool resumed trials, which share ancestry.

## Example from the latest completed trial

[Trial 52917246007](https://github.com/qwestive-dev/Memesis/actions/runs/52917246007), [original ledger](../examples/live/run-52917246007-1.json). Across 11 generations: 55 generated candidates (plus the founder), 66 evaluations.

| Strategy | Births | Median initial score | Observed again / eligible | Beat all parent ratings |
| --- | ---: | ---: | ---: | ---: |
| Fresh | 21 | 53.5 | 5/18 | Not applicable |
| Mutation | 24 | 50.5 | 1/23 | 2/24 |
| Crossover | 10 | 52.75 | 1/9 | 1/10 |

These are descriptive measurements, not independent replicates or a causal ranking. Candidates and parents can have ratings from different generations; the critic and creative protocol may vary between trials. Observed score differences do not prove improvements in human humor. The next research question is whether a controlled, blinded evaluation favors one strategy.

[Implementation](../site/selection-analytics.js) · [Tests](../tests/selection_analytics.test.cjs)

```sh
node --test tests/selection_analytics.test.cjs
```
