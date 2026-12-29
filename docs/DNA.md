# Mimbo DNA

The genome is the robot's eyes, mouth, pose, optional persona, setup and
punchline. The DNA layer assigns stable identities to existing records;
it does not change the evolutionary algorithm or its fitness function.

## Two identifiers

- **Genome fingerprint:** SHA-256 of the normalized six-field genome.
  Identical genomes intentionally have the same fingerprint, even across
  islands or independent runs. Any changed gene changes the hash in practice.
- **Birth fingerprint:** SHA-256 of the experiment settings, local candidate
  ID, birth generation, origin, genome fingerprint, ordered parent birth
  fingerprints and optional migration marker. It distinguishes separate
  births with identical genes. Exact reproducible replays intentionally
  have identical birth fingerprints. These are content identifiers, not
  randomly assigned globally unique instance IDs.

The versioned hashing input is a UTF-8 JSON array
`["mimbo-dna-v1", kind, data]` with sorted keys, compact separators, no
ASCII escaping and no non-finite numbers. The genome record includes all
six fields; an absent persona is JSON null. The card's barcode is a visual
representation of the first 128 digest bits, not a standardized scannable
code. Full 256-bit identifiers are preserved in JSON.

The birth fingerprint stays stable when a champion survives additional
rounds. A changed parent fingerprint also changes descendants' birth
fingerprints. Fingerprints describe identity, not humor quality.

## Inspect a birth

```sh
python -m memesis mimbo-multiverse
python -m memesis mimbo-dna --state runs/multiverse/island-0.json \
  --out runs/dna.json --card runs/dna.svg
python -m memesis mimbo-dna --state runs/multiverse/island-0.json --generation 5
python -m memesis mimbo-dna-index --state runs/multiverse/island-0.json --out runs/dna-index.json
```

Use `--candidate mimbo-00001-00` for a specific historical birth.
The index includes every recorded birth once and every champion round
(including repeated champions), so downstream applications can reconstruct
a timeline without regenerating memes.

The profile records the fields changed relative to each parent and
`novel_genes`: fields whose values differ from all recorded local parents.
A fresh candidate has no local parents; its novel-gene list is empty rather
than implying a mutation from a nonexistent ancestor. A migration retains
its source-island, source-generation and source-ID marker; tracing the
donor's local ancestry requires that island's checkpoint. The donor and
migrant have matching genome fingerprints but separate birth fingerprints.

DNA is derived from the checkpoint, not saved into the original state
schema. Audit the original checkpoint first when checking data integrity:
`python -m memesis mimbo-audit --state runs/mimbo.json`.

[Recorded genome cards and identity ledgers](../examples/dna/README.md)
