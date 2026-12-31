import { useSearchParams } from "react-router-dom";
import { ArrowUpRight, CheckCircle2, Circle } from "lucide-react";
import { useWorkspace } from "../hooks/useWorkspace";
import type { Transaction } from "../models/transaction";
import { inr, dateLabel } from "../utils/finance";
import { RegulatoryCalculator } from "../components/RegulatoryCalculator";
import { Empty } from "../components/UI";
export function Refunds({ open }: { open: (t: Transaction) => void }) {
  const { snapshot, data } = useWorkspace();
  const [params, setParams] = useSearchParams();
  const filter = params.get("status") ?? "all";
  if (!snapshot) return null;
  const active = (status: string) =>
    status === "pending" || status === "processing";
  const late = (r: (typeof snapshot.refunds)[number]) =>
    active(r.status) && r.expected_date < snapshot.dashboard.demo_date;
  const refunds = snapshot.refunds
    .filter((r) =>
      filter === "overdue"
        ? late(r)
        : filter === "pending"
          ? active(r.status)
          : filter === "recovered"
            ? r.status === "completed"
            : filter === "failed"
              ? r.status === "failed"
              : true,
    )
    .sort(
      (a, b) =>
        Number(late(b)) - Number(late(a)) ||
        a.expected_date.localeCompare(b.expected_date),
    );
  return (
    <>
      <div className="page-toolbar">
        <div>
          <p className="muted">
            Track refunds from request to recovery.
          </p>
          <p className="note">
            All dates are synthetic estimates, not regulatory deadlines.
          </p>
        </div>
        <label>
          Show refunds
          <select
            value={filter}
            onChange={(e) =>
              setParams(
                e.target.value === "all" ? {} : { status: e.target.value },
              )
            }
          >
            <option value="all">All refunds</option>
            <option value="overdue">Overdue</option>
            <option value="pending">Pending / processing</option>
            <option value="recovered">Recovered</option>
            <option value="failed">Failed</option>
          </select>
        </label>
      </div>
      <RegulatoryCalculator />
      <div className="refund-list" role="list" aria-label="Refunds">
        {refunds.map((r) => {
          const t = data.find((t) => t.id === r.transaction_id)!;
          return (
            <article
              className={`refund-item ${late(r) ? "urgent" : ""}`}
              key={r.id}
              role="listitem"
            >
              <div className="refund-main">
                <div>
                  <p className="reference">{t.reference}</p>
                  <h2>{t.merchant}</h2>
                </div>
                <span className={`status ${late(r) ? "overdue" : r.status}`}>
                  {late(r) ? "Overdue" : `Refund ${r.status}`}
                </span>
                <p className="amount large">{inr(r.amount_paise)}</p>
              </div>
              <div className="refund-body">
                <dl>
                  <div>
                    <dt>
                      {r.completed_at ? "Recovered on" : "Simulator estimate"}
                    </dt>
                    <dd>{dateLabel(r.completed_at ?? r.expected_date)}</dd>
                  </div>
                  <div>
                    <dt>Payment amount / status</dt>
                    <dd>
                      {inr(t.amountPaise)} / {t.paymentStatus}
                    </dd>
                  </div>
                  <div>
                    <dt>Dispute reference</dt>
                    <dd className="reference">
                      {t.disputeReference ?? "Not opened"}
                    </dd>
                  </div>
                </dl>
                <ol className="steps">
                  {["pending", "processing", "completed"].map((s) => {
                    const done = t.events.some(
                      (e) => e.entity_id === r.id && e.to_status === s,
                    );
                    return (
                      <li key={s} className={done ? "done" : ""}>
                        {done ? <CheckCircle2 /> : <Circle />}
                        <span>{s}</span>
                      </li>
                    );
                  })}
                </ol>
                <button className="text-button" onClick={() => open(t)} aria-label={`View timeline for ${r.reference}`}>
                  View timeline <ArrowUpRight />
                </button>
              </div>
              <p className="reference note">{r.reference}</p>
            </article>
          );
        })}
      </div>
      {!refunds.length && (
        <Empty title="No matching refunds">
          Choose another status to see other simulated refunds.
        </Empty>
      )}
    </>
  );
}
