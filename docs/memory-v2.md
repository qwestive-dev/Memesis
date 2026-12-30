# Mimbo memory v2 — research milestone

Mimbo's prior memory recalls high/low-rated captions and repeated punchlines from the recorded lineage. Version 2 adds an independent, deterministic, persistent structured layer. It does not alter the prior engine or archived replay semantics, and is not yet enabled in production publishing.

## Three layers

- Working memory: the last three champion observations.
- Episodic memory: up to 24 unique candidate births; each stores generation, allowlisted persona/topics, score and selection flag.
- Semantic summary: counts and mean model-judge scores for topics/personas across all candidate births. Older detailed observations are excluded from the capped store but contribute to the consolidated summary.

The topic index uses a fixed vocabulary for computing, animals, food, sleep, work, social and emotion. Retrieval filters by topic/persona and ranks by historical judge score then recency. **This is concept matching, not learned embeddings or vector similarity.** Model ratings are subjective, not measurements of human humor.

The source archive must pass the original replay verifier. The snapshot is rebuilt deterministically, atomically saved and reloaded. It includes the source digest and contains no raw captions, judge explanations, user comments, wallet addresses or credentials. This is data minimization for the new layer, not a claim that existing public archives or model output contain no sensitive text. No audience data is ingested. Archive replay and integrity checks cannot prove the remote provider identity.

## Run the lab

From the repository root:

```sh
python -m scripts.memory_lab --topic computing
python -m unittest discover -s tests -p test_memory_v2.py -v
```

The CLI writes `runs/memory-lab/memory.json` and `recall.json`. The optional `--persona anxious` filter selects a trait instead of, or in addition to, a topic. A fixed example of the snapshot is in [examples/memory/v2-snapshot.json](../examples/memory/v2-snapshot.json), derived from [the nine-generation verified archive](../examples/live/run-52864087685-1.json).

To generate one review-only draft, configure an existing model key locally (never commit it), then run:

```sh
python -m scripts.memory_lab --topic computing --draft
```

The experimental draft path adds structured memory to the usual character and v1 memory context; it uses the existing bounded model adapter (at most two attempts) and stores a local draft with provenance. It is not a publish action and is not a quality benchmark. This experimental draft does not consult the X publishing ledger and must not be published without further review, duplicate and safety checks.

GitHub Actions: **Mimbo memory lab → Run workflow**. Choose `memory-only` (zero API calls) or `model-check` (optional hosted model inference using the existing MEMESIS_API_KEY secret). The latter publishes only a usage/provenance receipt as a workflow artifact, not the generated text. Neither mode posts, replies, uses X credentials, commits files, or changes the running social scheduler.

## What comes next

- Add learned embeddings and measure retrieval relevance against the fixed index.
- Add feedback/reflection experiments comparing memory v1 versus v2 on identical held-out prompts.
- Improve topic coverage and test retention policies before enabling v2 in the live publisher.
- Keep model weight training and audience feedback separate until their datasets and evaluations are ready.
