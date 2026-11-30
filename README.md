# KnowledgeOps RAG — Enterprise Hybrid Retrieval & Eval Engine

A multi-tenant knowledge retrieval and Q&A service over SOPs, contracts, and policy documents, with citation verification and low-confidence human escalation.

**Live demo:** _deployed on Vercel — see the link on the repo's About section_

## What it does

- **Hybrid retrieval.** Dense hashing embeddings plus a from-scratch BM25, fused with reciprocal rank fusion. No external services or API keys needed for the demo.
- **Tenant permission filters.** Filtering happens before ranking, so a query can never see another tenant's chunks.
- **Cited answers.** Answers quote the strongest sentences and cite the source chunks; a verification pass checks every `[n]` marker maps to a real citation.
- **Human escalation.** Low-confidence questions are escalated to a review queue instead of being answered from thin air.
- **Eval harness.** `python -m app.eval` runs a 15-case dataset against the real pipeline and scores citation correctness, tenant isolation, and escalation behaviour. Exits non-zero on failure, so it gates changes in CI.
- **Optional LLM answering.** The extractive composer is the default; the retrieval layer is model-agnostic and hands chunks to Claude/OpenAI when keys are set.

## Tech stack

Python · FastAPI · React (Vite) · Docker · optional OpenAI/Claude APIs

## Run

```bash
pip install -r requirements.txt
uvicorn app.main:app --port 8000          # API
cd web && npm install && npm run dev      # UI on http://localhost:5173
```

Tests and evals:

```bash
python -m pytest        # retrieval, isolation, citation tests
python -m app.eval      # 15-case eval dataset
```

Docker (API + built UI):

```bash
docker build -t knowledgeops . && docker run -p 8000:8000 knowledgeops
```

## API

- `POST /api/query` — `{question, tenant, top_k?}` → answer with citations, confidence, latency; escalates when confidence is low
- `GET /api/escalations` — the human review queue
- `GET /api/health` — tenants and corpus stats

## Layout

- `app/retrieval.py` — chunking, hashing embedder, BM25, RRF fusion, tenant filter
- `app/answer.py` — answer composition, citation verification, escalation
- `app/main.py` — FastAPI service
- `app/eval.py` + `evals/dataset.json` — eval harness
- `web/` — React review/query UI
- `samples/` — the bundled demo corpus (two tenants)
