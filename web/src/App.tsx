import { useState } from "react";

interface Citation {
  n: number;
  doc_id: string;
  title: string;
  heading: string;
  score: number;
}

interface Answer {
  ok: boolean;
  answer?: string;
  citations?: Citation[];
  confidence?: number;
  escalated?: boolean;
  citations_verified?: boolean;
  latency_ms?: number;
  error?: string;
}

const TRY: { tenant: string; q: string }[] = [
  { tenant: "acme", q: "When is a refund auto-approved?" },
  { tenant: "acme", q: "What is the first response time for Priority 1 incidents?" },
  { tenant: "globex", q: "What is the daily meal limit while travelling?" },
  { tenant: "acme", q: "How do I configure a Kubernetes ingress?" },
];

export default function App() {
  const [tenant, setTenant] = useState("acme");
  const [question, setQuestion] = useState("");
  const [busy, setBusy] = useState(false);
  const [res, setRes] = useState<Answer | null>(null);

  async function ask(q?: string, t?: string) {
    const question_ = (q ?? question).trim();
    if (!question_) return;
    setBusy(true);
    setRes(null);
    try {
      const r = await fetch("/api/query", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ question: question_, tenant: t ?? tenant }),
      });
      setRes(await r.json());
    } catch {
      setRes({ ok: false, error: "Request failed. Is the API running?" });
    } finally {
      setBusy(false);
    }
  }

  return (
    <main>
      <h1>KnowledgeOps RAG</h1>
      <p className="sub">
        Multi-tenant knowledge retrieval with citation verification and human escalation.
        Tenants only ever see their own documents.
      </p>

      <div className="card">
        <div className="try">
          {TRY.map((t) => (
            <button key={t.q} onClick={() => { setTenant(t.tenant); setQuestion(t.q); ask(t.q, t.tenant); }}>
              [{t.tenant}] {t.q}
            </button>
          ))}
        </div>
        <div className="row">
          <select value={tenant} onChange={(e) => setTenant(e.target.value)} aria-label="Tenant">
            <option value="acme">acme</option>
            <option value="globex">globex</option>
          </select>
          <input
            type="text"
            aria-label="Question"
            placeholder="Ask about SOPs, contracts, policies..."
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && ask()}
          />
          <button onClick={() => ask()} disabled={busy || question.trim().length < 3}>
            {busy ? "Searching..." : "Ask"}
          </button>
        </div>
      </div>

      {res && (
        <div className="card">
          {res.error && <p className="answer">{res.error}</p>}
          {res.answer && (
            <>
              <p className="answer">
                {res.answer}
                {res.escalated ? (
                  <span className="badge esc">escalated for review</span>
                ) : (
                  <span className="badge ok">confidence {Math.round((res.confidence ?? 0) * 100)}%</span>
                )}
              </p>
              {(res.citations ?? []).map((c) => (
                <div className="cite" key={c.n}>
                  <b>[{c.n}]</b> {c.title} — {c.heading} <span className="meta">({c.doc_id})</span>
                </div>
              ))}
              <p className="meta">
                {res.latency_ms} ms · citations verified: {String(res.citations_verified)} · tenant: {tenant}
              </p>
            </>
          )}
        </div>
      )}
    </main>
  );
}
