import json
import unittest
from pathlib import Path
from memesis.mimbo.semantic_memory import rank_vectors, lexical_rank, semantic_recall, archive_episodes
from scripts.semantic_memory_lab import evaluate

class SemanticTests(unittest.TestCase):
    def test_cosine_rank_and_tie(self):
        self.assertEqual(rank_vectors([1,0], [[0,2],[3,0],[3,0]], 3), [(1,1.0),(2,1.0),(0,0.0)])
        for q, v in [([0,0], [[1,0]]), ([1,0], [[1,0,2]]), ([float("nan")], [[1]])]:
            with self.assertRaises(ValueError):
                rank_vectors(q,v)

    def test_lexical_and_recall_metrics(self):
        data = {"documents":[{"id":"1","text":"red cat"},{"id":"2","text":"blue dog"}],
                "queries":[{"id":"a","text":"dog","relevant":["2"]}]}
        report = evaluate(data)
        self.assertEqual(report["lexical"]["recall_at_3"], 1)
        self.assertEqual(report["lexical"]["mrr_at_3"], 1)
        self.assertNotIn("semantic", report)

    def test_injected_encoder_and_privacy(self):
        class Fake:
            def encode(self, texts):
                return [[1,0] if t in ("pet", "private@example.org") else [0,1] for t in texts]
        report = semantic_recall(Fake(), ["private@example.org","dog"], [{"generation":1},{"generation":2}], "pet")
        self.assertEqual(report[0]["generation"], 1)
        self.assertNotIn("private@example.org", json.dumps(report))
        data = {"documents":[{"id":"1","text":"dog"},{"id":"2","text":"private@example.org"}],
                "queries":[{"id":"a","text":"pet","relevant":["2"]}]}
        self.assertEqual(evaluate(data, Fake())["semantic"]["mrr_at_3"], 1)

    def test_archive_birth_dedup(self):
        record = json.loads(Path("examples/live/run-52770158106-1.json").read_text())
        docs, refs = archive_episodes(record)
        births = sum(c["birth"] == g["number"] for g in record["checkpoint"]["generations"] for c in g["candidates"])
        self.assertEqual(len(docs), births)
        self.assertEqual(len(refs), births)
        self.assertEqual(set(refs[0]), {"generation","candidate_index","judge_score"})

    def test_benchmark_frozen_and_baseline(self):
        data = json.loads(Path("examples/memory/retrieval-benchmark-v1.json").read_text())
        r = evaluate(data)
        self.assertEqual(len(r["lexical"]["queries"]), 12)
        self.assertTrue(0 <= r["lexical"]["mrr_at_3"] <= 1)

