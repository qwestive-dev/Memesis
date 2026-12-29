# Mimbo DNA

Every archived birth can now be inspected through two identifiers: a
fingerprint of its six genome fields and a lineage-aware birth fingerprint.
Clones share genome fingerprints, while their birth records remain distinct.

## Multiverse / World 1

<img src="world-1.svg" alt="Genome card of Multiverse World 1's recorded champion" width="100%">

## Other recorded worlds

| World | Candidate | Genome card | Record |
|---|---|---|---|
| 2 | mimbo-00020-06 | [SVG](world-2.svg) | [JSON](world-2.json) |
| 3 | mimbo-00020-05 | [SVG](world-3.svg) | [JSON](world-3.json) |

The two candidates in Worlds 1 and 3 have the same local birth identifier,
but their world context and genomes differ, so their birth fingerprints differ.

[All three world fingerprints](worlds.json) · [World 1 JSON](world-1.json)

## Original archive

The original seed-99 run has been indexed too: 701 births over 100 rounds.
[Champion identity ledger](archive-champions.json) · [Generation 100 card](archive-100.svg) · [Generation 100 JSON](archive-100.json)

The profiles and cards are derived from the actual saved archives, not new
judgments or invented genomes. Reproduce them with:

```sh
python -m scripts.export_dna
```

[Fingerprint format and CLI usage](../../docs/DNA.md)
