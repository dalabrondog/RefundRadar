import { useEffect, useState, type FormEvent } from "react";
import { methods, type FailureContext } from "../models/transaction";
import type {
  EvaluationResult,
  RuleSource,
  RegulatoryRule,
} from "../models/regulatory";
import { useWorkspace } from "../hooks/useWorkspace";
import { parsePaise, dateLabel } from "../utils/finance";
import { regulatoryService } from "../services/regulatory";
import { RegulatoryResult } from "./RegulatoryResult";
import { ErrorBox } from "./UI";
import { failureOptions, triState } from "../utils/regulatory";
export function RegulatoryCalculator() {
  const { snapshot } = useWorkspace();
  const demoDate = snapshot!.dashboard.demo_date;
  const [values, setValues] = useState({
    method: "UPI P2P",
    status: "failed",
    amount: "1000.00",
    debit: "1000.00",
    date: demoDate,
    asOf: demoDate,
    failure: "unknown",
    domestic: "unknown",
    fault: "unknown",
    resolution: "unresolved",
    resolvedAt: "",
  });
  const [result, setResult] = useState<EvaluationResult | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [sources, setSources] = useState<RuleSource[]>([]);
  const [rules, setRules] = useState<RegulatoryRule[]>([]);
  const [sourceError, setSourceError] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    Promise.all([
      regulatoryService.sources(controller.signal),
      regulatoryService.rules(controller.signal),
    ])
      .then(([sources, rules]) => {
        if (!controller.signal.aborted) {
          setSources(sources);
          setRules(rules);
        }
      })
      .catch(() => {
        if (!controller.signal.aborted)
          setSourceError("Could not load verified source metadata.");
      });
    return () => controller.abort();
  }, []);
  async function calculate(event: FormEvent) {
    event.preventDefault();
    setError("");
    setResult(null);
    const amount = parsePaise(values.amount);
    const debit =
      values.debit === "0" || values.debit === "0.00"
        ? 0
        : parsePaise(values.debit);
    if (amount === null || debit === null || debit > amount) {
      setError("Enter valid INR amounts; the debit cannot exceed the payment.");
      return;
    }
    if (
      !values.date ||
      !values.asOf ||
      (values.resolution === "full_reversal" && !values.resolvedAt)
    ) {
      setError(
        "Provide the transaction date, assessment date and full-reversal time if applicable.",
      );
      return;
    }
    setBusy(true);
    try {
      setResult(
        await regulatoryService.calculate({
          payment_method: values.method,
          payment_status: values.status as "failed" | "succeeded" | "unknown",
          amount_paise: amount,
          debited_paise: debit,
          transaction_date: values.date,
          as_of: values.asOf,
          facts: {
            failure_scenario:
              values.failure as FailureContext["failure_scenario"],
            domestic: triState(values.domestic),
            customer_fault: triState(values.fault),
          },
          resolution_status: values.resolution as
            "unresolved" | "full_reversal" | "partial" | "unknown",
          ...(values.resolution === "full_reversal"
            ? { resolved_at: `${values.resolvedAt}${values.resolvedAt.length === 16 ? ":00" : ""}+05:30` }
            : {}),
        }),
      );
    } catch (error) {
      setError(error instanceof Error ? error.message : "Calculation failed.");
    } finally {
      setBusy(false);
    }
  }
  function select(
    key: keyof typeof values,
    label: string,
    options: Record<string, string>,
  ) {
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
          {Object.entries(options).map(([key, label]) => (
            <option value={key} key={key}>
              {label}
            </option>
          ))}
        </select>
      </label>
    );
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
  const choices = { unknown: "Not confirmed", yes: "Yes", no: "No" };
  return (
    <details className="panel regulatory-calculator">
      <summary>Regulatory calculator and verified sources</summary>
      <div className="regulatory-content">
        <p className="note">
          Standalone educational scenario. This does not change any transaction
          or refund. All facts are declarations for a synthetic example.
        </p>
        <form
          onSubmit={(e) => {
            void calculate(e);
          }}
          noValidate
        >
          <div className="form-grid">
            {select(
              "method",
              "Calculator payment method",
              Object.fromEntries(
                [...methods, "Other / unsupported"].map((m) => [m, m]),
              ),
            )}
            {select("status", "Calculator payment outcome", {
              failed: "Failed",
              succeeded: "Succeeded",
              unknown: "Not established",
            })}
            {input("amount", "Calculator payment amount (INR)")}
            {input("debit", "Account debit amount (INR)")}
            {input("date", "Calculator transaction date (India)", "date")}
            {input("asOf", "Calculate as of (India)", "date")}
            {select("failure", "Precise failure", failureOptions)}
            {select("domestic", "Domestic transaction?", choices)}
            {select("fault", "Failure attributable to customer?", choices)}
            {select("resolution", "Resolution evidence", {
              unresolved: "Unresolved",
              full_reversal: "Full reversal confirmed",
              partial: "Partial reversal / refund",
              unknown: "Not established",
            })}
            {values.resolution === "full_reversal" &&
              input(
                "resolvedAt",
                "Full reversal received at (India)",
                "datetime-local",
              )}
          </div>
          {error && <ErrorBox message={error} focus />}
          <button className="primary" disabled={busy}>
            {busy ? "Calculating..." : "Calculate regulatory estimate"}
          </button>
        </form>
        {result && <RegulatoryResult result={result} />}
        <details className="source-register">
          <summary>Verified rule and source register</summary>
          {sourceError && <ErrorBox message={sourceError} />}
          {sources.map((source) => (
            <article key={source.id}>
              <a href={source.url} target="_blank" rel="noreferrer">
                {source.title}
              </a>
              <p className="note">
                {source.reference} / effective{" "}
                {dateLabel(source.effective_from)}
                {source.effective_to
                  ? ` to ${dateLabel(source.effective_to)}`
                  : ""}{" "}
                / verified {dateLabel(source.verified_on)}
              </p>
              <p className="note">{source.notes}</p>
              <ul>
                {rules
                  .filter((r) => r.source_id === source.id)
                  .map((r) => (
                    <li key={r.id}>
                      {r.id}: {r.payment_methods.join(", ")} /{" "}
                      {r.failure_scenario.replaceAll("_", " ")} / T +{" "}
                      {r.deadline_calendar_days} calendar days
                    </li>
                  ))}
              </ul>
            </article>
          ))}
        </details>
      </div>
    </details>
  );
}
