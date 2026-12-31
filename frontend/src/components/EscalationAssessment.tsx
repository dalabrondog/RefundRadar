import { useState, type FormEvent } from "react";
import { useWorkspace } from "../hooks/useWorkspace";
import { regulatoryService } from "../services/regulatory";
import type { EscalationResult } from "../models/regulatory";
import { triState } from "../utils/regulatory";
import { dateLabel } from "../utils/finance";
import { ErrorBox } from "./UI";
export function EscalationAssessment() {
  const { snapshot } = useWorkspace();
  const [values, setValues] = useState({
    asOf: snapshot!.dashboard.demo_date,
    received: "",
    reply: "",
    last: "",
    days: "30",
    proof: "unknown",
    covered: "unknown",
    checked: "unknown",
    dissatisfied: "unknown",
    parallel: "unknown",
    other: "unknown",
  });
  const [result, setResult] = useState<EscalationResult | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function assess(event: FormEvent) {
    event.preventDefault();
    setError("");
    setResult(null);
    const days = Number(values.days);
    if (!Number.isInteger(days) || days < 30 || days > 3650 || !values.asOf) {
      setError(
        "Enter an assessment date and an applicable response period of 30-3650 days. This is a model input, not a determination that 30 days applies.",
      );
      return;
    }
    setBusy(true);
    try {
      setResult(
        await regulatoryService.escalation({
          as_of: values.asOf,
          ...(values.received
            ? { complaint_received_on: values.received }
            : {}),
          ...(values.reply
            ? {
                reply_received_on: values.reply,
                dissatisfied_with_reply: triState(values.dissatisfied),
              }
            : {}),
          ...(values.last ? { last_communication_on: values.last } : {}),
          written_complaint_and_proof: triState(values.proof),
          entity_covered: triState(values.covered),
          response_period_checked: triState(values.checked),
          applicable_response_days: days,
          parallel_adjudication: triState(values.parallel),
          other_maintainability_confirmed: triState(values.other),
        }),
      );
    } catch (error) {
      setError(error instanceof Error ? error.message : "Assessment failed.");
    } finally {
      setBusy(false);
    }
  }
  function input(key: keyof typeof values, label: string, type = "text") {
    return (
      <label>
        {label}
        <input
          type={type}
          value={values[key]}
          onChange={(e) => {
            setValues({ ...values, [key]: e.target.value });
            setResult(null);
          }}
        />
      </label>
    );
  }
  function select(key: keyof typeof values, label: string) {
    return (
      <label>
        {label}
        <select
          value={values[key]}
          onChange={(e) => {
            setValues({ ...values, [key]: e.target.value });
            setResult(null);
          }}
        >
          <option value="unknown">Not confirmed</option>
          <option value="yes">Yes</option>
          <option value="no">No</option>
        </select>
      </label>
    );
  }
  return (
    <details className="panel regulatory-calculator">
      <summary>Grievance escalation timing check</summary>
      <div className="regulatory-content">
        <p className="note">
          RB-IOS 2026 timing assistance only. First complain to the regulated
          entity. Check any longer RBI, NPCI or card-network response period and
          all maintainability requirements. This does not file a complaint or
          decide eligibility.
        </p>
        <form
          onSubmit={(e) => {
            void assess(e);
          }}
          noValidate
        >
          <div className="form-grid">
            {input("asOf", "Escalation assessment date", "date")}
            {input("received", "Entity received complaint on", "date")}
            {input("reply", "Reply received on (optional)", "date")}
            {input("last", "Last communication date (optional)", "date")}
            {input(
              "days",
              "Verified applicable response period (days)",
              "number",
            )}
            {select("checked", "Longer response periods checked?")}
            {select("proof", "Prior written complaint and proof available?")}
            {select("covered", "Entity coverage under Scheme confirmed?")}
            {values.reply &&
              select("dissatisfied", "Dissatisfied with received reply?")}
            {select(
              "parallel",
              "Same grievance in another adjudicatory forum?",
            )}
            {select(
              "other",
              "Other maintainability and limitation conditions checked?",
            )}
          </div>
          <p className="note">
            The parallel-forum question excludes criminal proceedings/police
            investigations alone. The other-conditions check is a declaration,
            not legal validation.
          </p>
          {error && <ErrorBox message={error} focus />}
          <button disabled={busy}>
            {busy ? "Assessing..." : "Assess escalation timing"}
          </button>
        </form>
        {result && (
          <div className="regulatory-result">
            <h3>{result.status.replaceAll("_", " ")}</h3>
            <dl className="detail-grid">
              <div>
                <dt>Modelled response-period end</dt>
                <dd>
                  {result.response_deadline
                    ? dateLabel(result.response_deadline)
                    : "Not determined"}
                </dd>
              </div>
              <div>
                <dt>Modelled filing-window end</dt>
                <dd>
                  {result.filing_deadline
                    ? dateLabel(result.filing_deadline)
                    : "Not determined"}
                </dd>
              </div>
            </dl>
            <ul>
              {result.explanation.map((line) => (
                <li key={line}>{line}</li>
              ))}
            </ul>
            <p>
              <a href={result.source.url} target="_blank" rel="noreferrer">
                Official RBI Scheme guidance
              </a>{" "}
              /{" "}
              <a href={result.guidance_url} target="_blank" rel="noreferrer">
                RBI CMS portal (manual use)
              </a>
            </p>
          </div>
        )}
      </div>
    </details>
  );
}
