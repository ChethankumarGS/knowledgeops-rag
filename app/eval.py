"""Eval harness: runs evals/dataset.json against the real retrieval + answer
pipeline and scores citation correctness and escalation behaviour.

Usage: python -m app.eval
"""
from __future__ import annotations

import json
from pathlib import Path

from .answer import compose_answer, verify_citations
from .retrieval import Retriever
from .sampledata import DOCS


def main() -> int:
    dataset = json.loads((Path(__file__).parent.parent / "evals" / "dataset.json").read_text())
    retriever = Retriever(DOCS)
    passed, failed = 0, []

    for case in dataset:
        results = retriever.search(case["question"], case["tenant"])
        out = compose_answer(case["question"], results)
        cited_ids = {c["doc_id"] for c in out["citations"]}
        ok = verify_citations(out["answer"], out["citations"])

        if case.get("expect_escalate"):
            ok = ok and out["escalated"]
        else:
            ok = ok and not out["escalated"]
            for required in case.get("must_cite", []):
                ok = ok and required in cited_ids

        if ok:
            passed += 1
        else:
            failed.append(case["id"])

    total = len(dataset)
    print(f"KnowledgeOps evals: {passed}/{total} passed ({round(100 * passed / total)}%)")
    for f in failed:
        print(f"FAIL {f}")
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
