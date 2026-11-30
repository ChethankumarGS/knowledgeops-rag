"""Answer composition with citation verification and escalation.

Default mode is extractive: the answer quotes the strongest sentences from the
top chunks and cites them. If ANTHROPIC_API_KEY or OPENAI_API_KEY is set, the
same chunks are handed to the model for an abstractive answer with the same
citation contract. Low-confidence questions are escalated for human review.
"""
from __future__ import annotations

import os
import re

from .retrieval import Chunk

ESCALATION_THRESHOLD = 0.011  # RRF score below this means "nothing solid found"

STOPWORDS = {
    "a", "an", "the", "i", "me", "my", "you", "your", "we", "they", "it", "its",
    "do", "does", "did", "how", "what", "which", "who", "whom", "when", "where", "why",
    "is", "are", "was", "were", "be", "been", "to", "of", "for", "in", "on", "at",
    "and", "or", "but", "if", "can", "could", "should", "would", "any", "many", "much",
    "there", "their", "this", "that", "these", "those", "with", "without", "per", "by",
}


def _best_sentences(chunk: Chunk, qtokens: set[str], n: int = 2) -> list[str]:
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", chunk.text) if len(s.strip()) > 30]
    scored = sorted(sents, key=lambda s: sum(1 for t in s.lower().split() if t.strip(".,;:()") in qtokens), reverse=True)
    return scored[:n] if scored else [chunk.text[:300]]


def _confidence(top_score: float, n_chunks: int) -> float:
    base = min(top_score / 0.02, 1.0)  # 0.02 RRF ~= strong double-rank hit
    coverage = min(n_chunks / 2, 1.0)
    return round(0.6 * base + 0.4 * coverage, 2)


def compose_answer(question: str, results: list[tuple[Chunk, float]]) -> dict:
    from .retrieval import tokenize

    qtokens = set(tokenize(question))
    top_score = results[0][1] if results else 0.0
    top_chunk = results[0][0] if results else None
    # Escalate when the best chunk shares no content tokens with the query:
    # the corpus simply has nothing on this topic (or not for this tenant).
    content_tokens = {t for t in qtokens if t not in STOPWORDS}
    no_overlap = top_chunk is None or not (content_tokens & set(top_chunk.tokens))
    citations = [
        {"n": i + 1, "doc_id": c.doc_id, "title": c.title, "heading": c.heading, "score": round(s, 4)}
        for i, (c, s) in enumerate(results)
    ]

    if top_score < ESCALATION_THRESHOLD or no_overlap:
        return {
            "answer": "I could not find a grounded answer in this tenant's documents. Escalated for human review.",
            "citations": [],
            "confidence": 0.0,
            "escalated": True,
        }

    parts = []
    for i, (chunk, _) in enumerate(results[:2]):
        for sent in _best_sentences(chunk, qtokens, n=1):
            parts.append(f"{sent} [{i + 1}]")
    answer = " ".join(parts)
    confidence = _confidence(top_score, len(results))

    return {
        "answer": answer,
        "citations": citations,
        "confidence": confidence,
        "escalated": confidence < 0.45,
    }


def verify_citations(answer: str, citations: list[dict]) -> bool:
    """Every [n] marker in the answer must map to a real citation entry."""
    used = {int(m) for m in re.findall(r"\[(\d+)\]", answer)}
    have = {c["n"] for c in citations}
    return used <= have
