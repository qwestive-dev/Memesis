# Mimbo evolution archive

These assets are generated from the real local heuristic run with seed 99, population 8, 100 generations. The fitness values measure specified textual design proxies, not laughter or AI-assessed humor.

| Generation 1 | Generation 10 | Generation 25 |
|---|---|---|
| ![](g001.svg) | ![](g010.svg) | ![](g025.svg) |

| Generation 50 | Generation 100 |
|---|---|
| ![](g050.svg) | ![](g100.svg) |

[Champion history](history.json) · [Terminal transcript](terminal.txt)

## Selected champions

<img src="../../assets/mimbo/champion-gallery.svg" width="100%" alt="Six evenly spaced archived champions, including their ASCII appearance and complete captions">

## Tabular exports

[Champion timeline (CSV)](champions.csv) · [Run statistics (JSON)](statistics.json) · [Gene diversity (JSON)](diversity.json)

All three exports and the champion gallery are rebuilt from the same seed and verified against the recorded archive with `python -m scripts.export_archive`.

Mean within-round genome distance was 3.14 differing fields, falling from
4.43 in generation 1 to 2.68 in generation 100. Traits are counted both
by candidate birth and by champion round; repeat incumbents do not count
as new births. These observations describe variation, not humor quality.
