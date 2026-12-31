import type { EvaluationResult } from "../models/regulatory";
import { dateLabel, inr } from "../utils/finance";
export function RegulatoryResult({ result: r }: { result: EvaluationResult }) {
  return (
    <div className="regulatory-result">
      <p>
        <strong>
          Regulatory assessment: {r.eligibility.replace("_", " ")}
        </strong>
      </p>
      <p>{r.reason}</p>
      <dl className="detail-grid">
        <div>
          <dt>Modelled reversal deadline (India)</dt>
          <dd>
            {r.reversal_deadline
              ? dateLabel(r.reversal_deadline)
              : "Not determined"}
          </dd>
        </div>
        <div>
          <dt>Overdue calendar days</dt>
          <dd>
            {r.overdue_calendar_days === null
              ? "Withheld / review required"
              : r.overdue_calendar_days}
          </dd>
        </div>
        <div>
          <dt>
            {r.accrual_stopped
              ? "Final modelled compensation"
              : "Estimated accrued compensation"}
          </dt>
          <dd className="amount">
            {r.estimated_compensation_paise === null
              ? "Not estimated"
              : inr(r.estimated_compensation_paise)}
          </dd>
        </div>
        <div>
          <dt>Principal debit / separate from compensation</dt>
          <dd className="amount">{inr(r.principal_paise)}</dd>
        </div>
      </dl>
      {r.accrual_stopped && (
        <p className="inline-notice">
          Accrual stopped at full reversal on{" "}
          {r.resolved_date && dateLabel(r.resolved_date)}. This is a modelled
          amount, not a confirmed payment.
        </p>
      )}
      {r.explanation.length > 0 && (
        <ol className="calculation-explanation">
          {r.explanation.map((line) => (
            <li key={line}>{line}</li>
          ))}
        </ol>
      )}
      {r.source && (
        <p className="source-line">
          <a href={r.source.url} target="_blank" rel="noreferrer">
            Official RBI source: {r.source.reference}
          </a>
          <span>
            Entry {r.rule?.locator} / verified {dateLabel(r.source.verified_on)}
          </span>
        </p>
      )}
      <p className="note">
        Educational simulation only. Compensation is estimated, separate from
        the refund principal and never guaranteed. Partial reversals and missing
        facts require manual review.
      </p>
      <details className="regulatory-caveats">
        <summary>Assumptions and limitations</summary>
        <ul>
          {r.caveats.map((line) => (
            <li key={line}>{line}</li>
          ))}
        </ul>
        <p>
          Catalog {r.catalog_version}. Current evaluation: {dateLabel(r.as_of)}.
        </p>
      </details>
    </div>
  );
}
