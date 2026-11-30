from app.answer import compose_answer, verify_citations
from app.retrieval import Retriever, chunk_document, tokenize
from app.sampledata import DOCS

r = Retriever(DOCS)


def test_chunking_preserves_heading_and_tenant():
    chunks = chunk_document(DOCS[0])
    assert len(chunks) >= 3
    assert all(c.tenant == "acme" for c in chunks)
    assert any("Escalated refunds" in c.heading for c in chunks)


def test_tenant_isolation():
    results = r.search("daily meal limit", tenant="acme")
    assert all(c.tenant == "acme" for c, _ in results)
    results = r.search("refund threshold", tenant="globex")
    assert all(c.tenant == "globex" for c, _ in results)


def test_hybrid_finds_right_doc():
    results = r.search("priority 1 response time", tenant="acme")
    assert results[0][0].doc_id == "acme-sla-contract"
    results = r.search("refund auto approval threshold", tenant="acme")
    assert results[0][0].doc_id == "acme-refund-sop"


def test_out_of_scope_escalates():
    out = compose_answer("kubernetes ingress setup", r.search("kubernetes ingress setup", "acme"))
    assert out["escalated"]
    assert out["citations"] == []


def test_citations_verify():
    out = compose_answer("what is the meal limit", r.search("what is the meal limit", "globex"))
    assert verify_citations(out["answer"], out["citations"])
    assert any(c["doc_id"] == "globex-expense-policy" for c in out["citations"])


def test_tokenize():
    assert tokenize("Hello, World! 123") == ["hello", "world", "123"]
