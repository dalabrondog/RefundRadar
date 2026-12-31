import { Link } from "react-router-dom";
import { useEffect, useState } from "react";
import {
  ArrowUpRight,
  Clock3,
  CircleCheck,
  ShieldAlert,
  TriangleAlert,
} from "lucide-react";
import { useWorkspace } from "../hooks/useWorkspace";
import type { Transaction } from "../models/transaction";
import { dateLabel, inr, overdue } from "../utils/finance";
import { Empty, Status } from "../components/UI";
export function Overview({ open }: { open: (t: Transaction) => void }) {
  const { snapshot } = useWorkspace();
  const [dismissedPeriod, setDismissedPeriod] = useState<string | null>(null);
  useEffect(() => {
    const dismiss = (event: KeyboardEvent) => {
      if (event.key === "Escape") setDismissedPeriod("all");
    };
    window.addEventListener("keydown", dismiss);
    return () => window.removeEventListener("keydown", dismiss);
  }, []);
  if (!snapshot) return null;
  const d = snapshot.dashboard;
  const deadlines = [...d.overdue_cases, ...d.upcoming_deadlines];
  const maximum = Math.max(
    0,
    ...d.refund_activity.map((w) => w.recovered_paise),
  );
  const metrics: [string, string, string, typeof Clock3][] = [
    [
      "Pending refunds",
      inr(d.pending_paise),
      `${d.pending_count} awaiting recovery`,
      Clock3,
    ],
    [
      "Recovered",
      inr(d.recovered_paise),
      "Completed refund amounts",
      CircleCheck,
    ],
    [
      "Open disputes",
      String(d.open_disputes),
      "Open and under review",
      ShieldAlert,
    ],
    [
      "Overdue cases",
      String(d.overdue_count),
      "Simulated dates only",
      TriangleAlert,
    ],
  ];
  return (
    <>
      {d.overdue_count > 0 && (
        <div className="priority-banner">
          <TriangleAlert />
          <div>
            <strong>{d.overdue_count} refund cases need follow-up</strong>
            <p>Expected demo dates have passed. Review these cases first.</p>
          </div>
          <Link to="/refunds?status=overdue">
            Review cases <ArrowUpRight />
          </Link>
        </div>
      )}
      <section className="metrics" aria-label="Workspace summary">
        {metrics.map(([label, value, caption, Icon]) => (
          <article key={label}>
            <div className="metric-label">
              {label}
              <Icon />
            </div>
            <p className="metric-value amount">{value}</p>
            <p className="muted small">{caption}</p>
          </article>
        ))}
      </section>
      <div className="dashboard-grid">
        <section className="panel">
          <div className="section-head">
            <div>
              <h2>Refund activity</h2>
              <p>Recovered amounts / December 2026</p>
            </div>
            <span className="small muted">INR</span>
          </div>
          <div
            className="chart"
            role="group"
            aria-label={`Recovered refunds by period: ${d.refund_activity
              .map((w) => `${w.label}: ${inr(w.recovered_paise)}`)
              .join("; ")}`}
          >
            {d.refund_activity.map((w) => (
              <div
                className="chart-column"
                key={w.label}
                tabIndex={0}
                role="group"
                aria-label={`${w.label}: ${inr(w.recovered_paise)} recovered`}
                data-tooltip-dismissed={dismissedPeriod === "all" || dismissedPeriod === w.label}
                onMouseEnter={() => setDismissedPeriod(null)}
                onFocus={() => setDismissedPeriod(null)}
              >
                <span className="amount">{inr(w.recovered_paise)}</span>
                <div className="bar-track" aria-hidden="true">
                  <div
                    style={{
                      height: `${maximum ? (w.recovered_paise / maximum) * 100 : 0}%`,
                    }}
                  />
                </div>
                <span>{w.label}</span>
                <span className="chart-tooltip" aria-hidden="true">
                  {w.label}: {inr(w.recovered_paise)} recovered
                </span>
              </div>
            ))}
          </div>
          <p className="chart-legend">
            <span aria-hidden="true" /> Recovered refunds by completion date
          </p>
          <p className="note">
            Scale: {inr(0)} to {inr(maximum)}. Hover or focus a period for details.
          </p>
        </section>
        <section className="panel">
          <div className="section-head">
            <div>
              <h2>Refund deadlines</h2>
              <p>Simulated estimates / earliest first</p>
            </div>
            <Link to="/refunds" className="text-button">
              View all
            </Link>
          </div>
          <div className="deadline-list">
            {deadlines.slice(0, 4).map((t) => (
              <button
                key={t.id}
                className="deadline-row"
                onClick={() => open(t)}
              >
                <div>
                  <strong>{t.merchant}</strong>
                  <span className={overdue(t) ? "danger-text" : "muted"}>
                    {overdue(t) ? "Overdue / " : "Expected / "}
                    {dateLabel(t.expectedDate!)}
                  </span>
                </div>
                <span className="amount">{inr(t.pendingPaise)}</span>
                <ArrowUpRight />
              </button>
            ))}
          </div>
          {!deadlines.length && (
            <Empty title="No pending deadlines">
              There are no active simulated refunds.
            </Empty>
          )}
        </section>
      </div>
      <div className="dashboard-grid lower">
        <section className="panel">
          <div className="section-head">
            <div>
              <h2>Requires attention</h2>
              <p>Overdue refunds and unrecovered failed debits</p>
            </div>
            <Link to="/transactions?attention=1" className="text-button">
              View transactions
            </Link>
          </div>
          {d.attention.map((t) => (
            <button
              className="attention-row"
              key={t.id}
              onClick={() => open(t)}
            >
              <div>
                <strong>{t.merchant}</strong>
                <span className="reference">{t.reference}</span>
              </div>
              <Status transaction={t} />
              <span className="amount">{inr(t.amountPaise)}</span>
            </button>
          ))}
          {!d.attention.length && (
            <Empty title="Nothing needs attention">
              No overdue refunds or unrecovered failed debits.
            </Empty>
          )}
        </section>
        <section className="panel">
          <div className="section-head">
            <div>
              <h2>Recent activity</h2>
              <p>Latest backend simulation events</p>
            </div>
          </div>
          <ol className="activity-list">
            {d.recent_activity.map(
              ({ event, transaction_id, merchant, amount_paise }) => (
                <li key={event.id}>
                  <span className="activity-dot" aria-hidden="true" />
                  <div>
                    <button
                      className="text-button"
                      onClick={() => {
                        const t = snapshot.transactions.find(
                          (t) => t.id === transaction_id,
                        );
                        if (t) open(t);
                      }}
                    >
                      {event.title}
                    </button>
                    <p>
                      {merchant} / {inr(amount_paise)}
                    </p>
                  </div>
                  <time dateTime={event.timestamp}>
                    {dateLabel(event.timestamp)}
                  </time>
                </li>
              ),
            )}
          </ol>
        </section>
      </div>
    </>
  );
}
