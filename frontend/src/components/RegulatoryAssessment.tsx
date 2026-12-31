import { useEffect, useState } from "react";
import { useWorkspace } from "../hooks/useWorkspace";
import { regulatoryService } from "../services/regulatory";
import type { EvaluationResult } from "../models/regulatory";
import { RegulatoryResult } from "./RegulatoryResult";
import { ErrorBox } from "./UI";
export function RegulatoryAssessment({
  transactionId,
}: {
  transactionId: string;
}) {
  const { snapshot, revision } = useWorkspace();
  const [asOf, setAsOf] = useState(snapshot!.dashboard.demo_date);
  const [result, setResult] = useState<EvaluationResult | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [attempt, setAttempt] = useState(0);
  const [draft, setDraft] = useState("");
  const [hasDraft, setHasDraft] = useState(false);
  const [draftError, setDraftError] = useState("");
  const [generating, setGenerating] = useState(false);
  const [message, setMessage] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    Promise.resolve().then(() => {
      if (!controller.signal.aborted) {
        setLoading(true);
        setError("");
        setDraft("");
        setHasDraft(false);
        setMessage("");
      }
    });
    regulatoryService
      .evaluateTransaction(transactionId, asOf, controller.signal)
      .then((next) => {
        if (!controller.signal.aborted) {
          setResult(next);
          setLoading(false);
        }
      })
      .catch((error) => {
        if (!controller.signal.aborted) {
          setError(
            error instanceof Error ? error.message : "Assessment failed.",
          );
          setLoading(false);
        }
      });
    return () => controller.abort();
  }, [transactionId, revision, asOf, attempt]);
  async function generate() {
    setGenerating(true);
    setDraftError("");
    try {
      const next = await regulatoryService.draft(transactionId, asOf);
      setDraft(next.text);
      setHasDraft(true);
      setMessage(
        "Draft generated locally from synthetic records. Nothing was sent.",
      );
    } catch (error) {
      setDraftError(
        error instanceof Error ? error.message : "Draft generation failed.",
      );
    } finally {
      setGenerating(false);
    }
  }
  async function copy() {
    try {
      await navigator.clipboard.writeText(draft);
      setMessage("Complaint draft copied.");
    } catch {
      setDraftError("Copy unavailable. Select and copy the draft manually.");
    }
  }
  function download() {
    const url = URL.createObjectURL(
      new Blob([draft], { type: "text/plain;charset=utf-8" }),
    );
    const link = document.createElement("a");
    link.href = url;
    link.download = "refundradar-synthetic-complaint.txt";
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    setMessage("Complaint draft downloaded. Nothing was sent.");
  }
  return (
    <section className="regulatory-section">
      <h3>RBI failed-payment assessment</h3>
      <p className="note">
        Educational estimate based on declared synthetic facts. The ordinary
        refund estimate above is separate.
      </p>
      <label>
        Regulatory assessment date
        <input
          type="date"
          value={asOf}
          onChange={(e) => setAsOf(e.target.value)}
          required
        />
      </label>
      {loading ? (
        <p role="status">Evaluating regulatory facts...</p>
      ) : error ? (
        <ErrorBox message={error} retry={() => setAttempt((n) => n + 1)} />
      ) : (
        result && <RegulatoryResult result={result} />
      )}
      <button
        disabled={loading || !!error || generating}
        onClick={() => {
          void generate();
        }}
      >
        {generating ? "Generating draft..." : "Generate complaint draft"}
      </button>
      {draftError && <ErrorBox message={draftError} />}
      {message && (
        <p role="status" className="inline-notice">
          {message}
        </p>
      )}
      {hasDraft && (
        <div className="complaint-editor">
          <label>
            Editable synthetic complaint draft
            <textarea
              rows={12}
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
            />
          </label>
          <div className="lifecycle-actions">
            <button
              disabled={!draft.trim()}
              onClick={() => {
                void copy();
              }}
            >
              Copy draft
            </button>
            <button onClick={download} disabled={!draft.trim()}>Download draft</button>
          </div>
          <p className="note">
            Edits remain in this dialog only. Review facts and eligibility
            before using any text; no automatic sending or bank contact.
          </p>
        </div>
      )}
    </section>
  );
}
