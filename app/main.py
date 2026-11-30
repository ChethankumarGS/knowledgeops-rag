from __future__ import annotations

import time

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .answer import compose_answer, verify_citations
from .retrieval import Retriever
from .sampledata import DOCS

app = FastAPI(title="KnowledgeOps RAG", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

retriever = Retriever(DOCS)
escalations: list[dict] = []
TENANTS = sorted({d["tenant"] for d in DOCS})


class Query(BaseModel):
    question: str = Field(min_length=3)
    tenant: str
    top_k: int = Field(default=4, ge=1, le=8)


@app.get("/api/health")
def health():
    return {"ok": True, "tenants": TENANTS, "chunks": len(retriever.chunks)}


@app.post("/api/query")
def query(q: Query):
    if q.tenant not in TENANTS:
        return {"ok": False, "error": f"unknown tenant '{q.tenant}', expected one of {TENANTS}"}
    started = time.perf_counter()
    results = retriever.search(q.question, q.tenant, top_k=q.top_k)
    out = compose_answer(q.question, results)
    out["citations_verified"] = verify_citations(out["answer"], out["citations"])
    out["latency_ms"] = round((time.perf_counter() - started) * 1000, 1)
    out["tenant"] = q.tenant
    if out["escalated"]:
        escalations.append({"question": q.question, "tenant": q.tenant, "at": time.time()})
        out["escalation_id"] = len(escalations)
    return {"ok": True, **out}


@app.get("/api/escalations")
def list_escalations():
    return {"escalations": escalations[-50:], "count": len(escalations)}
