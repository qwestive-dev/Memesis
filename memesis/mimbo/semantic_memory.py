"""Experimental semantic retrieval: local MiniLM embeddings, no text export."""
from __future__ import annotations

import hashlib
import math
import re
from pathlib import Path

MODEL = "sentence-transformers/all-MiniLM-L6-v2"
REVISION = "fa97f6e7cb1a59073dff9e6b13e2715cf7475ac9"
MODEL_SHA256 = "6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452"
DIMENSIONS = 384
MAX_EPISODES = 800


def normalized(vector):
    result = tuple(float(v) for v in vector)
    if not result or not all(math.isfinite(v) for v in result):
        raise ValueError("Invalid embedding")
    norm = math.sqrt(sum(v * v for v in result))
    if not norm or not math.isfinite(norm):
        raise ValueError("Invalid embedding norm")
    return tuple(v / norm for v in result)


def rank_vectors(query, vectors, top_k=3):
    """Return (row index, cosine similarity), with stable tie ordering."""
    q = normalized(query)
    if type(top_k) is not int or not 1 <= top_k <= 20:
        raise ValueError("Invalid retrieval limit")
    ranked = []
    for i, v in enumerate(vectors):
        v = normalized(v)
        if len(v) != len(q):
            raise ValueError("Embedding dimensions differ")
        score = max(-1.0, min(1.0, sum(a * b for a, b in zip(q, v))))
        ranked.append((i, score))
    return sorted(ranked, key=lambda row: (-row[1], row[0]))[:top_k]


def lexical_rank(query, documents, top_k=3):
    """Jaccard token overlap baseline, on the exact same corpus."""
    tokens = lambda text: set(re.findall(r"[a-z0-9]+", text.casefold()))
    q = tokens(query)
    ranked = []
    for i, doc in enumerate(documents):
        words = tokens(doc)
        ranked.append((i, len(q & words) / max(1, len(q | words))))
    return sorted(ranked, key=lambda row: (-row[1], row[0]))[:top_k]


class MiniLM:
    """ONNX CPU inference using pinned upstream weights and no remote code."""
    model = MODEL
    revision = REVISION
    dimensions = DIMENSIONS

    def __init__(self):
        import onnxruntime as ort
        from huggingface_hub import hf_hub_download
        from tokenizers import Tokenizer

        model_path = hf_hub_download(MODEL, "onnx/model.onnx", revision=REVISION)
        if hashlib.sha256(Path(model_path).read_bytes()).hexdigest() != MODEL_SHA256:
            raise ValueError("Embedding model checksum mismatch")
        tokenizer_path = hf_hub_download(MODEL, "tokenizer.json", revision=REVISION)
        self.tokenizer = Tokenizer.from_file(tokenizer_path)
        self.tokenizer.enable_truncation(max_length=256)
        self.tokenizer.enable_padding()
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        self.session = ort.InferenceSession(model_path, sess_options=options, providers=["CPUExecutionProvider"])

    def encode(self, texts):
        import numpy as np
        if not 1 <= len(texts) <= MAX_EPISODES or any(not isinstance(t, str) or not t.strip() for t in texts):
            raise ValueError("Invalid embedding batch")
        output = []
        for start in range(0, len(texts), 32):
            batch = self.tokenizer.encode_batch(texts[start:start + 32])
            mask = np.asarray([e.attention_mask for e in batch], dtype=np.int64)
            feed = {
                "input_ids": np.asarray([e.ids for e in batch], dtype=np.int64),
                "attention_mask": mask,
                "token_type_ids": np.asarray([e.type_ids for e in batch], dtype=np.int64),
            }
            needed = {i.name for i in self.session.get_inputs()}
            if not needed <= set(feed):
                raise ValueError("Unexpected embedding model inputs")
            hidden = self.session.run(None, {k: v for k, v in feed.items() if k in needed})[0]
            if hidden.shape != (*mask.shape, DIMENSIONS):
                raise ValueError("Unexpected embedding output shape")
            pooled = (hidden * mask[:, :, None]).sum(axis=1) / np.maximum(mask.sum(axis=1)[:, None], 1)
            output.extend(normalized(row) for row in pooled)
        return output


def archive_episodes(record):
    """Only unique candidate births in a previously replay-verified archive.
    Caption text remains in process memory; public receipts contain only references.
    """
    docs, refs, seen = [], [], set()
    for g in record["checkpoint"]["generations"]:
        for i, c in enumerate(g["candidates"]):
            if c["birth"] != g["number"] or c["id"] in seen:
                continue
            seen.add(c["id"])
            docs.append(c["genome"]["setup"] + " " + c["genome"]["punchline"])
            refs.append({"generation": g["number"], "candidate_index": i,
                         "judge_score": g["evaluations"][c["id"]]["score"]})
    if not 1 <= len(docs) <= MAX_EPISODES:
        raise ValueError("Unsupported archive size")
    return docs, refs


def semantic_recall(encoder, docs, refs, query, top_k=3):
    if len(docs) != len(refs):
        raise ValueError("Document-reference mismatch")
    vectors = encoder.encode(docs)
    if len(vectors) != len(docs):
        raise ValueError("Encoder returned unexpected rows")
    query_vectors = encoder.encode([query])
    if len(query_vectors) != 1:
        raise ValueError("Encoder returned unexpected query")
    matches = rank_vectors(query_vectors[0], vectors, top_k)
    return [{**refs[i], "cosine_similarity": round(score, 6)} for i, score in matches]
