# Semantic memory lab (experimental)

The v2 memory layer stores and recalls structured records. This lab evaluates
meaning-based recall separately, without altering the production publisher,
existing checkpoints, prompts, or evolutionary lineage.

## Reproduce

Open [Mimbo semantic memory lab](https://github.com/qwestive-dev/Memesis/actions/workflows/semantic-memory.yml),
select `Run workflow` on main, choose `semantic` and a demo topic. The job runs
unit tests, loads a pinned pretrained CPU embedding model, benchmarks both
retrievers on the same corpus, replay-verifies the latest descendant of the
configured archive root, and retrieves related candidate births. Download the
`semantic-retrieval-report` artifact for the metrics and archive references.
No X requests or paid LLM API requests are made. Runner usage still applies.

Local baseline (no ML dependencies, from repository root):

```sh
python -m unittest discover -s tests -p test_semantic_memory.py -v
python -m scripts.semantic_memory_lab --mode baseline
```

For the semantic mode, install the exact dependency versions in the workflow
and replace `baseline` with `semantic`. Model weights are downloaded from
Hugging Face at the pinned revision. ONNX CPU inference uses attention-masked
mean pooling, normalized 384-dimensional vectors and cosine ranking. The
weights are checked against SHA-256; no upstream Python code is executed.

- Model: [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2)
- Revision: `fa97f6e7cb1a59073dff9e6b13e2715cf7475ac9`
- ONNX weights SHA-256: `6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452`

## Evaluation

Twelve synthetic documents and twelve paraphrase queries have fixed relevance
labels. Recall@3 measures the fraction of relevant documents in the top three;
MRR@3 measures reciprocal rank of the first relevant result, averaged across
queries. The simple lexical comparator uses Jaccard token overlap; it is not
a competitive BM25 or hybrid baseline. The checked-in baseline receipt
records Recall@3 = 0.1667 and MRR@3 = 0.0833. Real embedding metrics are not
claimed until a semantic workflow has completed. The tiny synthetic dataset
is deliberately paraphrase-oriented; it cannot demonstrate general
intelligence, improved humor, or a production quality advantage.

Archive receipts contain generation numbers, zero-based candidate positions,
judge scores and cosine similarities, not archive caption text or vectors.
Inputs are fixed topic choices and existing replay-verified public archive
records, not user comments or private data. The vectors are computed in RAM
and discarded; this is not yet a persistent vector database. No audience
content or private information is ingested by the lab.

Next: evaluate on a larger blinded archive benchmark and stronger baseline,
then integrate only if validated; keep privacy filtering and live publishing
controls independent. This uses pretrained weights, not newly trained ones.
