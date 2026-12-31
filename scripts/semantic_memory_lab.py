"""Evaluate a pretrained semantic retriever and demonstrate archive recall."""
import argparse
import hashlib
import json
from pathlib import Path

from memesis.mimbo.semantic_memory import MiniLM, archive_episodes, lexical_rank, rank_vectors, semantic_recall, MODEL, REVISION, DIMENSIONS, MODEL_SHA256
from memesis.state import save
from scripts.autonomous import plan, ROOT
from scripts.verify_live_trial import verify

BENCHMARK = Path("examples/memory/retrieval-benchmark-v1.json")
DEMO_QUERIES = {
    "computing": "technology problems, software and computers",
    "animals": "pets and animal behavior",
    "sleep": "being tired and trying to rest",
    "emotion": "overthinking ordinary situations",
    "social": "human social habits and humor",
}


def evaluate(benchmark, encoder=None):
    docs = benchmark["documents"]
    queries = benchmark["queries"]
    texts = [d["text"] for d in docs]
    ids = [d["id"] for d in docs]
    if len(set(ids)) != len(ids) or not docs or not queries:
        raise ValueError("Invalid benchmark")
    vectors = encoder.encode(texts) if encoder else None
    qvectors = encoder.encode([q["text"] for q in queries]) if encoder else None
    if encoder and (len(vectors) != len(docs) or len(qvectors) != len(queries)):
        raise ValueError("Unexpected embedding row count")
    modes = ["lexical", "semantic"] if encoder else ["lexical"]
    output = {}
    for mode in modes:
        rows = []
        for j, q in enumerate(queries):
            relevant = set(q["relevant"])
            if not relevant or not relevant <= set(ids):
                raise ValueError("Invalid relevance labels")
            ranked = lexical_rank(q["text"], texts, 3) if mode == "lexical" else rank_vectors(qvectors[j], vectors, 3)
            returned = [ids[i] for i, _ in ranked]
            rank = next((i + 1 for i, key in enumerate(returned) if key in relevant), None)
            rows.append({"query_id": q["id"], "retrieved": returned, "first_relevant_rank": rank,
                         "recall_at_3": len(relevant.intersection(returned)) / len(relevant)})
        output[mode] = {"recall_at_3": round(sum(r["recall_at_3"] for r in rows) / len(rows), 4),
                        "mrr_at_3": round(sum(1 / r["first_relevant_rank"] if r["first_relevant_rank"] else 0 for r in rows) / len(rows), 4),
                        "queries": rows}
    return output


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mode", choices=["baseline", "semantic"], default="baseline")
    p.add_argument("--topic", choices=DEMO_QUERIES, default="computing")
    p.add_argument("--out", type=Path, default=Path("runs/semantic-memory"))
    p.add_argument("--directory", type=Path, default=Path("examples/live"))
    p.add_argument("--root", default=ROOT)
    a = p.parse_args()
    raw = BENCHMARK.read_bytes()
    dataset = json.loads(raw)
    encoder = MiniLM() if a.mode == "semantic" else None
    result = {"format":"memesis-retrieval-benchmark-v1",
              "dataset_sha256":hashlib.sha256(raw).hexdigest(),
              "query_count":len(dataset["queries"]), "document_count":len(dataset["documents"]),
              "status":"model evaluated" if encoder else "lexical baseline only",
              "metrics":evaluate(dataset, encoder)}
    if encoder:
        run, _ = plan(a.directory, a.root)
        record = json.loads((a.directory / f"run-{run}.json").read_text())
        count = verify(record)
        docs, refs = archive_episodes(record)
        result["encoder"] = {"model": MODEL, "revision": REVISION,
                             "dimensions": DIMENSIONS, "weights_sha256": MODEL_SHA256}
        result["archive_demo"] = {"source_run":run, "source_digest":record["content_sha256"],
                                  "generations":count, "candidate_births":len(docs),
                                  "topic":a.topic, "results":semantic_recall(encoder, docs, refs, DEMO_QUERIES[a.topic])}
    save(a.out / "retrieval-report.json", result)
    for name, metrics in result["metrics"].items():
        print(f"{name}: Recall@3={metrics['recall_at_3']}, MRR@3={metrics['mrr_at_3']}")
    print("No raw archive captions, embedding vectors, API keys or X actions exported.")


if __name__ == "__main__":
    main()
