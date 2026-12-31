import { useEffect, useState, type FormEvent } from "react";
import { Copy, CheckCircle2, Circle } from "lucide-react";
import type {
  Transaction,
  RefundStatus,
  DisputeStatus,
} from "../models/transaction";
import { useWorkspace } from "../hooks/useWorkspace";
import { useOperationId } from "../hooks/useOperationId";
import { transactionService } from "../services/transactions";
import { dateLabel, inr, parsePaise } from "../utils/finance";
import { Dialog, Status, ErrorBox } from "./UI";
import { RegulatoryAssessment } from "./RegulatoryAssessment";
const refundTargets: Record<RefundStatus, RefundStatus[]> = {
  pending: ["processing", "failed"],
  processing: ["completed", "failed"],
  completed: [],
  failed: [],
};
const disputeTargets: Record<DisputeStatus, DisputeStatus[]> = {
  open: ["under_review", "resolved", "rejected"],
  under_review: ["resolved", "rejected"],
  resolved: [],
  rejected: [],
};
export function TransactionDetails({
  transaction,
  close,
}: {
  transaction: Transaction;
  close: () => void;
}) {
  const {
    revision,
    notice,
    notify,
    error: workspaceError,
    createRefund,
    transitionRefund,
    createDispute,
    transitionDispute,
  } = useWorkspace();
  const operationId = useOperationId();
  const [t, setTransaction] = useState<Transaction | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [failure, setFailure] = useState("");
  const [busy, setBusy] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const [amount, setAmount] = useState("");
  const [reason, setReason] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    Promise.resolve().then(() => {
      if (!controller.signal.aborted) {
        setLoading(true);
        setLoadError("");
      }
    });
    transactionService
      .get(transaction.id, controller.signal)
      .then((next) => {
        if (!controller.signal.aborted) {
          setTransaction(next);
          setLoading(false);
        }
      })
      .catch((error) => {
        if (!controller.signal.aborted) {
          setLoadError(
            error instanceof Error
              ? error.message
              : "Could not load transaction details.",
          );
          setLoading(false);
        }
      });
    return () => controller.abort();
  }, [transaction.id, revision, attempt]);
  async function run(action: () => Promise<void>) {
    setBusy(true);
    setFailure("");
    try {
      await action();
      operationId.complete();
    } catch (error) {
      setFailure(
        error instanceof Error
          ? error.message
          : "Operation failed. Retry the same operation.",
      );
    } finally {
      setBusy(false);
    }
  }
  async function requestRefund(event: FormEvent) {
    event.preventDefault();
    const paise = parsePaise(amount);
    if (paise === null || !t || paise > t.refundablePaise) {
      setFailure(
        "Enter a positive amount no greater than the remaining refundable balance.",
      );
      return;
    }
    await run(() =>
      createRefund(
        t.id,
        paise,
        operationId({ type: "refund", id: t.id, paise }),
      ),
    );
  }
  async function requestDispute(event: FormEvent) {
    event.preventDefault();
    if (!t || reason.trim().length < 5 || reason.trim().length > 500) {
      setFailure("Enter a dispute reason of 5-500 characters.");
      return;
    }
    await run(() =>
      createDispute(
        t.id,
        reason.trim(),
        operationId({ type: "dispute", id: t.id, reason: reason.trim() }),
      ),
    );
  }
  async function copy() {
    try {
      await navigator.clipboard.writeText(transaction.reference);
      notify("Transaction reference copied.");
    } catch {
      notify(
        "Copy unavailable. Select the reference text and copy it manually.",
      );
    }
  }
  const disabled = busy || !!workspaceError;
  return (
    <Dialog
      title="Transaction details"
      closeDisabled={busy}
      close={() => {
        if (!busy) close();
      }}
      wide
    >
      {loading ? (
        <p role="status">Loading transaction details...</p>
      ) : loadError ? (
        <ErrorBox message={loadError} retry={() => setAttempt((n) => n + 1)} />
      ) : (
        t && (
          <>
            <div className="detail-summary">
              <div>
                <p className="muted small">{t.method}</p>
                <h3>{t.merchant}</h3>
                <p className="amount large">{inr(t.amountPaise)}</p>
              </div>
              <Status transaction={t} />
            </div>
            <dl className="detail-grid">
              <div><dt>Payment source</dt><dd>Internal simulation</dd></div>
              <div>
                <dt>Transaction reference</dt>
                <dd className="reference">
                  {t.reference}
                  <button
                    className="icon-button"
                    onClick={() => {
                      void copy();
                    }}
                    aria-label="Copy transaction reference"
                  >
                    <Copy />
                  </button>
                </dd>
              </div>
              <div>
                <dt>Payment status</dt>
                <dd>{t.paymentStatus}</dd>
              </div>
              <div>
                <dt>Transaction date</dt>
                <dd>{dateLabel(t.date)}{t.reportedTime ? ` · ${t.reportedTime} (reported, unverified)` : ""}</dd>
              </div>
              <div>
                <dt>Account debited</dt>
                <dd>{inr(t.debitedPaise)}</dd>
              </div>
              <div>
                <dt>Recovered</dt>
                <dd>{inr(t.recoveredPaise)}</dd>
              </div>
              <div>
                <dt>Remaining refundable balance</dt>
                <dd>{inr(t.refundablePaise)}</dd>
              </div>
              <div>
                <dt>Simulator estimate (not RBI)</dt>
                <dd>
                  {t.expectedDate
                    ? dateLabel(t.expectedDate)
                    : "No active refund"}
                  {t.overdue && <span className="danger-text"> / Overdue</span>}
                </dd>
              </div>
              <div>
                <dt>Dispute reference</dt>
                <dd>{t.disputeReference ?? "No dispute opened"}</dd>
              </div>
            </dl>
            {notice && (
              <p role="status" className="inline-notice">
                {notice}
              </p>
            )}
            {failure && <ErrorBox message={failure} />}
            {workspaceError && (
              <ErrorBox message="The write may have succeeded, but workspace refresh failed. Reconnect and reload before another mutation." />
            )}
            <section className="progress-section">
              <h3>Simulated refunds</h3>
              {!t.refunds.length && (
                <p className="note">No refund has been initiated.</p>
              )}
              {t.refunds.map((refund) => (
                <div className="lifecycle-record" key={refund.id}>
                  <div className="lifecycle-heading">
                    <strong>{inr(refund.amount_paise)}</strong>
                    <span className={`status ${refund.status}`}>
                      Refund {refund.status}
                    </span>
                  </div>
                  <p className="reference">{refund.reference}</p>
                  <p className="note">
                    Expected {dateLabel(refund.expected_date)} / simulated
                    estimate
                  </p>
                  <ol className="steps">
                    {["pending", "processing", "completed"].map((step) => {
                      const done = t.events.some(
                        (e) =>
                          e.entity_id === refund.id && e.to_status === step,
                      );
                      return (
                        <li key={step} className={done ? "done" : ""}>
                          {done ? <CheckCircle2 /> : <Circle />}
                          <span>{step}</span>
                        </li>
                      );
                    })}
                  </ol>
                  <div className="lifecycle-actions">
                    {refundTargets[refund.status].map((target) => (
                      <button
                        key={target}
                        disabled={disabled}
                        onClick={() => {
                          void run(() =>
                            transitionRefund(
                              refund.id,
                              target,
                              operationId({
                                type: "refund-transition",
                                id: refund.id,
                                target,
                              }),
                            ),
                          );
                        }}
                      >
                        {target === "processing"
                          ? "Start processing"
                          : target === "completed"
                            ? "Complete refund"
                            : "Mark refund failed"}
                      </button>
                    ))}
                  </div>
                </div>
              ))}
            </section>
            {t.refundablePaise > 0 && (
              <form
                onSubmit={(e) => {
                  void requestRefund(e);
                }}
                className="lifecycle-form"
              >
                <h3>Initiate simulated refund</h3>
                <p className="note">
                  Active refunds reserve their amount. Failed refunds release
                  the reservation.
                </p>
                <label>
                  Refund amount (INR)
                  <input
                    inputMode="decimal"
                    value={amount}
                    onChange={(e) => setAmount(e.target.value)}
                    placeholder="e.g. 125.50"
                  />
                </label>
                <button className="primary" disabled={disabled}>
                  Initiate simulated refund
                </button>
              </form>
            )}
            <section className="progress-section">
              <h3>Disputes</h3>
              {t.disputes.map((dispute) => (
                <div className="lifecycle-record" key={dispute.id}>
                  <p className="reference">{dispute.reference}</p>
                  <p>{dispute.reason}</p>
                  <span className="status">
                    Dispute {dispute.status.replace("_", " ")}
                  </span>
                  <div className="lifecycle-actions">
                    {disputeTargets[dispute.status].map((target) => (
                      <button
                        key={target}
                        disabled={disabled}
                        onClick={() => {
                          void run(() =>
                            transitionDispute(
                              dispute.id,
                              target,
                              operationId({
                                type: "dispute-transition",
                                id: dispute.id,
                                target,
                              }),
                            ),
                          );
                        }}
                      >
                        {target === "under_review"
                          ? "Start dispute review"
                          : target === "resolved"
                            ? "Resolve dispute"
                            : "Reject dispute"}
                      </button>
                    ))}
                  </div>
                </div>
              ))}
            </section>
            {t.debitedPaise > t.recoveredPaise &&
              !t.disputes.some(
                (d) => d.status === "open" || d.status === "under_review",
              ) && (
                <form
                  onSubmit={(e) => {
                    void requestDispute(e);
                  }}
                  className="lifecycle-form"
                >
                  <h3>Open simulated dispute</h3>
                  <label>
                    Dispute reason
                    <input
                      value={reason}
                      onChange={(e) => setReason(e.target.value)}
                      maxLength={500}
                    />
                  </label>
                  <button disabled={disabled}>Open simulated dispute</button>
                </form>
              )}
            <RegulatoryAssessment transactionId={t.id} />
            <h3>Event history</h3>
            <ol className="timeline">
              {t.events.map((event) => (
                <li key={event.id}>
                  <time dateTime={event.timestamp}>
                    {dateLabel(event.timestamp)}
                  </time>
                  <div>
                    <strong>{event.title}</strong>
                    <p>{event.description}</p>
                    <p>
                      {event.entity_type}:{" "}
                      {event.from_status ? `${event.from_status} to ` : ""}
                      {event.to_status}
                    </p>
                  </div>
                </li>
              ))}
            </ol>
            <p className="note">
              Educational backend simulation. Regulatory estimates are separate
              from principal and do not guarantee compensation. No real payments
              or bank confirmations.
            </p>
          </>
        )
      )}
    </Dialog>
  );
}
