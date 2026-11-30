"""Hybrid retrieval: dense hashing embeddings + BM25, fused with RRF.

No external services required. The dense side uses a deterministic signed
hashing embedder (256 dims); the sparse side is a from-scratch BM25.
Tenant permission filters are applied before ranking, so a query can never
see another tenant's chunks.
"""
from __future__ import annotations

import hashlib
import math
import re
from dataclasses import dataclass, field

DIMS = 256
RRF_K = 60


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def embed(tokens: list[str]) -> list[float]:
    vec = [0.0] * DIMS
    for tok in tokens:
        h = int(hashlib.md5(tok.encode()).hexdigest(), 16)
        vec[h % DIMS] += 1.0 if (h >> 8) & 1 else -1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


@dataclass
class Chunk:
    doc_id: str
    tenant: str
    title: str
    heading: str
    text: str
    tokens: list[str] = field(default_factory=list)
    vec: list[float] = field(default_factory=list)


def chunk_document(doc: dict, max_chars: int = 600) -> list[Chunk]:
    """Split on headings/paragraphs and merge small paragraphs into chunks."""
    chunks: list[Chunk] = []
    heading = doc["title"]
    buf = ""

    def flush() -> None:
        nonlocal buf
        if buf:
            chunks.append(_mk(doc, heading, buf))
            buf = ""

    for block in re.split(r"\n\s*\n", doc["body"]):
        block = block.strip()
        if not block:
            continue
        if block.startswith("#"):
            flush()
            first, _, rest = block.partition("\n")
            heading = first.lstrip("# ").strip()
            block = rest.strip()
            if not block:
                continue
        if len(buf) + len(block) > max_chars and buf:
            flush()
        buf = f"{buf}\n\n{block}" if buf else block
    flush()
    return chunks


def _mk(doc: dict, heading: str, text: str) -> Chunk:
    toks = tokenize(text)
    return Chunk(doc["id"], doc["tenant"], doc["title"], heading, text, toks, embed(toks))


class BM25:
    def __init__(self, chunks: list[Chunk], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.chunks = chunks
        self.avgdl = sum(len(c.tokens) for c in chunks) / max(len(chunks), 1)
        df: dict[str, int] = {}
        for c in chunks:
            for t in set(c.tokens):
                df[t] = df.get(t, 0) + 1
        self.idf = {t: math.log(1 + (len(chunks) - n + 0.5) / (n + 0.5)) for t, n in df.items()}

    def score(self, qtokens: list[str], c: Chunk) -> float:
        tf: dict[str, int] = {}
        for t in c.tokens:
            tf[t] = tf.get(t, 0) + 1
        s = 0.0
        for t in qtokens:
            if t not in self.idf:
                continue
            f = tf.get(t, 0)
            s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * len(c.tokens) / self.avgdl))
        return s


class Retriever:
    def __init__(self, docs: list[dict]):
        self.chunks = [c for d in docs for c in chunk_document(d)]
        self.bm25 = BM25(self.chunks)

    def search(self, query: str, tenant: str, top_k: int = 4) -> list[tuple[Chunk, float]]:
        """Tenant filter first, then RRF fusion of dense and BM25 rankings."""
        visible = [c for c in self.chunks if c.tenant == tenant]
        qtokens = tokenize(query)
        qvec = embed(qtokens)

        dense_rank = sorted(visible, key=lambda c: cosine(qvec, c.vec), reverse=True)
        bm25_rank = sorted(visible, key=lambda c: self.bm25.score(qtokens, c), reverse=True)

        rrf: dict[int, float] = {}
        by_id = {id(c): c for c in visible}
        for rank, c in enumerate(dense_rank):
            rrf[id(c)] = rrf.get(id(c), 0.0) + 1.0 / (RRF_K + rank + 1)
        for rank, c in enumerate(bm25_rank):
            rrf[id(c)] = rrf.get(id(c), 0.0) + 1.0 / (RRF_K + rank + 1)

        fused = sorted(rrf.items(), key=lambda kv: kv[1], reverse=True)
        return [(by_id[i], s) for i, s in fused[:top_k]]
