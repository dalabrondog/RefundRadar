import { useEffect, useRef, useState, type FormEvent } from "react";
import { api } from "../lib/api";
import { useWorkspace } from "../hooks/useWorkspace";
import type { AssistantAnswer, AssistantRequest, AssistantStatus } from "../models/assistant";
import { RegulatoryResult } from "../components/RegulatoryResult";
import { dateLabel } from "../utils/finance";
const suggestions = ["What happens when a UPI beneficiary is not credited?", "How does a merchant refund differ from a failed payment?", "When can an Ombudsman complaint be considered?", "What if an ATM debits my account but gives no cash?"];

function Draft({ text }: { text: string }) {
  const [draft, setDraft] = useState(text);
  const [notice, setNotice] = useState("");
  return <div className="assistant-draft"><label>Editable complaint draft<textarea value={draft} onChange={e => { setDraft(e.target.value); setNotice(""); }} rows={10} /></label><button type="button" onClick={async () => { try { await navigator.clipboard.writeText(draft); setNotice("Draft copied. Nothing was sent."); } catch { setNotice("Copy unavailable. Select the draft and copy it manually."); } }}>Copy complaint draft</button>{notice && <p role="status">{notice}</p>}</div>;
}

export function Assistant() {
  const { snapshot } = useWorkspace();
  const [status, setStatus] = useState<AssistantStatus>();
  const [statusError, setStatusError] = useState("");
  const [statusAttempt, setStatusAttempt] = useState(0);
  const [question, setQuestion] = useState("");
  const [transaction, setTransaction] = useState("");
  const [kind, setKind] = useState<AssistantRequest["kind"]>("explanation");
  const [consent, setConsent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [last, setLast] = useState<AssistantRequest>();
  const [messages, setMessages] = useState<{ question: string; answer: AssistantAnswer }[]>([]);
  const abort = useRef<AbortController | null>(null);
  const input = useRef<HTMLTextAreaElement>(null);
  useEffect(() => {
    const controller = new AbortController();
    api.get<AssistantStatus>("/assistant/status", controller.signal).then(setStatus).catch(e => { if (!controller.signal.aborted) setStatusError(e instanceof Error ? e.message : "Assistant status unavailable."); });
    return () => controller.abort();
  }, [statusAttempt]);
  useEffect(() => () => abort.current?.abort(), []);
  async function ask(request: AssistantRequest) {
    if (busy) return;
    if (request.question.trim().length < 3) { setError("Enter a payment or refund question."); input.current?.focus(); return; }
    if (request.kind === "complaint" && !request.transaction_id) { setError("Choose a synthetic transaction for the draft."); return; }
    const controller = new AbortController(); abort.current = controller;
    setBusy(true); setError(""); setLast(request); setConsent(false);
    try {
      const answer = await api.assistant<AssistantAnswer>(request, controller.signal);
      setMessages(previous => [...previous.slice(-7), { question: request.question, answer }]);
      setQuestion("");
    } catch (e) { if (!controller.signal.aborted) setError(e instanceof Error ? e.message : "Could not retrieve an answer."); }
    finally { if (!controller.signal.aborted) setBusy(false); }
  }
  function submit(event: FormEvent) { event.preventDefault(); void ask({ question: question.trim(), ...(transaction ? { transaction_id: transaction } : {}), kind, external_consent: consent }); }
  return <div className="assistant-layout">
    <section className="panel assistant-compose" aria-labelledby="assistant-compose-title">
      <h2 id="assistant-compose-title">Ask about payment failures</h2>
      <p>Read reviewed RBI guidance and understand the local rule-engine result. No transaction is changed and no complaint is sent.</p>
      <div className="assistant-status" role="status">{statusError ? <>{statusError} <button type="button" onClick={() => { setStatusError(""); setStatusAttempt(n => n + 1); }}>Check assistant status</button></> : !status ? "Checking local knowledge…" : <>{status.retrieval_ready ? "Local knowledge ready." : "Local knowledge unavailable."} {status.generation_enabled ? `Optional Gemini: ${status.model}.` : "Gemini is off; local retrieval remains available."}</>}</div>
      <form onSubmit={submit}>
        <label>Transaction context<select value={transaction} disabled={busy} onChange={e => setTransaction(e.target.value)}><option value="">General question · current reviewed rules</option>{snapshot?.transactions.map(t => <option key={t.id} value={t.id}>{t.reference} · {t.merchant}</option>)}</select></label>
        <label>Help with<select value={kind} disabled={busy} onChange={e => setKind(e.target.value as AssistantRequest["kind"])}><option value="explanation">Explain rules and assessment</option><option value="complaint">Prepare a complaint draft</option></select></label>
        <label htmlFor="assistant-question">Your question<textarea ref={input} id="assistant-question" value={question} maxLength={1200} rows={4} disabled={busy} onChange={e => setQuestion(e.target.value)} placeholder="Ask about a failed payment, reversal or complaint…" /></label>
        <label className="assistant-consent"><input type="checkbox" checked={consent} disabled={busy || !status?.generation_enabled} onChange={e => setConsent(e.target.checked)} />Use Gemini for this request. Only a public topic and retrieved regulatory passages leave this computer. Typed messages, screenshots, OCR text and transaction details stay local.</label>
        <p className="note">Gemini Free tier content may be used by Google to improve its products. Use synthetic information only. Review the cited conditions; generated wording can be wrong.</p>
        <button className="primary" disabled={busy || !status?.retrieval_ready}>{busy ? "Finding reviewed guidance…" : consent ? "Ask with Gemini" : "Search local guidance"}</button>
      </form>
      <h3>Suggested questions</h3>
      <ul className="assistant-suggestions">{suggestions.map(text => <li key={text}><button type="button" disabled={busy} onClick={() => { setQuestion(text); input.current?.focus(); }}>{text}</button></li>)}</ul>
    </section>
    <section className="panel assistant-conversation" aria-labelledby="assistant-conversation-title" aria-busy={busy}>
      <div className="assistant-conversation-head"><h2 id="assistant-conversation-title">Conversation</h2><button type="button" disabled={busy || !messages.length} onClick={() => { setMessages([]); setError(""); }}>Clear conversation</button></div>
      <p className="note">The last eight exchanges remain in this page’s memory. Reloading or leaving this page clears them.</p>
      {error && <div className="error-box" role="alert"><span>{error}</span>{last && <button type="button" disabled={busy} onClick={() => void ask({ ...last, external_consent: false })}>Retry locally</button>}</div>}
      {!messages.length && !busy && <p>Choose a suggested question or select a transaction to review its assessment.</p>}
      {messages.map(({ question: asked, answer }, i) => <article className="assistant-exchange" key={i}>
        <h3>{asked}</h3>
        <p className="note">{answer.mode === "gemini" ? `Gemini explanation · ${answer.model}` : answer.mode === "local" ? "Local source retrieval" : "Insufficient reviewed evidence"} · applicable date {dateLabel(answer.effective_on)}</p>
        {answer.generation_error && <p className="field-error" role="status">{answer.generation_error}</p>}
        {answer.generated.length ? answer.generated.map((p, n) => <div key={n}><p>{p.text}</p><blockquote>{p.quote}</blockquote><p className="note"><a href={answer.passages.find(source => source.id === p.passage_id)?.url} target="_blank" rel="noreferrer">Citation: {p.passage_id}</a></p></div>) : <p>{answer.answer}</p>}
        {answer.passages.length > 0 && <div className="assistant-sources"><h4>Reviewed source passages</h4><p className="note">Scoped catalog paraphrases. Open the official source for exact wording.</p>{answer.passages.map((p, n) => <details key={p.id} open={n === 0}><summary>{p.title} · {p.section}</summary><p>{p.text}</p><a href={p.url} target="_blank" rel="noreferrer">Official RBI source: {p.reference}</a><p className="note">{p.id} · effective {dateLabel(p.effective_from)}{p.effective_to ? ` to ${dateLabel(p.effective_to)}` : " onward"} · verified {dateLabel(p.verified_on)} · similarity {p.score.toFixed(2)}</p></details>)}</div>}
        {answer.assessment && <details className="assistant-assessment" open><summary>Local deterministic assessment</summary><RegulatoryResult result={answer.assessment} /></details>}
        {answer.complaint_draft && <Draft text={answer.complaint_draft} />}
        <p className="note">{answer.limitations.join(" ")}</p>
        <button type="button" disabled={busy} onClick={() => { setQuestion(asked); setConsent(false); input.current?.focus(); }}>Ask again</button>
      </article>)}
      {busy && <p role="status">Retrieving local passages{last?.external_consent ? " and requesting a grounded Gemini explanation" : ""}…</p>}
    </section>
  </div>;
}
