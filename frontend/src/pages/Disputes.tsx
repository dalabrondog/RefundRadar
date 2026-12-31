import { useWorkspace } from "../hooks/useWorkspace";
import type { Transaction } from "../models/transaction";
import { EscalationAssessment } from "../components/EscalationAssessment";
import { Empty } from "../components/UI";
import { inr, dateLabel } from "../utils/finance";
export function Disputes({ open }: { open: (t: Transaction) => void }) {
  const { snapshot, data } = useWorkspace();
  if (!snapshot) return null;
  return (
    <>
      <section className="panel">
        <div className="section-head">
          <div>
            <h2>Dispute case register</h2>
            <p>Local cases only. Nothing is submitted to a bank.</p>
          </div>
        </div>
        {snapshot.disputes.map((d) => {
          const t = data.find((t) => t.id === d.transaction_id)!;
          return (
            <article className="dispute-row" key={d.id}>
              <div>
                <p className="reference muted">{d.reference}</p>
                <h3>{t.merchant}</h3>
                <p className="reference">{t.reference}</p>
                <p>{d.reason}</p>
              </div>
              <div>
                <p className="muted small">Opened</p>
                <p>{dateLabel(d.created_at)}</p>
              </div>
              <span className="status">
                Dispute {d.status.replace("_", " ")}
              </span>
              <strong className="amount">{inr(t.amountPaise)}</strong>
              <button onClick={() => open(t)} aria-label={`Case history for ${d.reference}`}>Case history</button>
            </article>
          );
        })}
        {!snapshot.disputes.length && (
          <Empty title="No disputes">
            Open a simulated dispute from an eligible transaction's details.
          </Empty>
        )}
        <p className="panel-note">
          Create and update simulated disputes in transaction details. Evidence
          uploads remain unavailable. Regulatory timing checks are educational,
          not eligibility decisions.
        </p>
      </section>
      <EscalationAssessment />
    </>
  );
}
