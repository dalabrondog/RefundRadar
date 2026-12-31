import { useState, type FormEvent } from "react";
import {
  methods,
  scenarios,
  type Method,
  type Scenario,
  type FailureContext,
} from "../models/transaction";
import { useWorkspace } from "../hooks/useWorkspace";
import { useOperationId } from "../hooks/useOperationId";
import { parsePaise } from "../utils/finance";
import { failureOptions, triState } from "../utils/regulatory";
import { Dialog, ErrorBox } from "./UI";
import { ScreenshotUpload } from "./ScreenshotUpload";
import type { OCRResult } from "../models/ocr";
export function NewTransaction({ close }: { close: () => void }) {
  const { snapshot, create } = useWorkspace();
  const operationId = useOperationId();
  const demoDate = snapshot!.dashboard.demo_date;
  const [values, setValues] = useState({
    reference: "",
    merchant: "",
    amount: "",
    method: "UPI Merchant" as Method,
    date: demoDate,
    scenario: "successful_payment" as Scenario | "",
    time: "",
    failure: "unknown" as FailureContext["failure_scenario"],
    domestic: "unknown",
    fault: "unknown",
  });
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [failure, setFailure] = useState("");
  const [busy, setBusy] = useState(false);
  const [reading, setReading] = useState(false);
  const [ocrApplied, setOcrApplied] = useState(false);
  const [confirmed, setConfirmed] = useState(false);
  function applyOCR(result: OCRResult) {
    const f = result.fields;
    const value = (key: keyof typeof f) => f[key].value === null ? "" : String(f[key].value);
    const amount = f.amount_paise.value;
    setValues({ reference: value("reference"), merchant: value("merchant"), amount: typeof amount === "number" ? `${Math.floor(amount / 100)}.${String(amount % 100).padStart(2, "0")}` : "", method: (methods.includes(value("method") as Method) ? value("method") : "") as Method, date: value("date"), time: value("time"), scenario: "", failure: "unknown", domestic: "unknown", fault: "unknown" });
    setOcrApplied(true); setConfirmed(false); setErrors({}); setFailure("");
  }
  async function submit(event: FormEvent) {
    event.preventDefault();
    const next: Record<string, string> = {};
    if (reading || busy) return;
    if (!values.scenario) next.scenario = "Choose the payment outcome and account debit explicitly.";
    if (!methods.includes(values.method)) next.method = "Choose the verified payment method.";
    if (ocrApplied && !confirmed) next.confirmation = "Review the fields and confirm before saving.";
    const amountPaise = parsePaise(values.amount);
    if (!/^[a-zA-Z0-9-]{6,40}$/.test(values.reference.trim()))
      next.reference = "Use 6-40 letters, numbers or hyphens.";
    if (values.merchant.trim().length < 2 || values.merchant.trim().length > 80)
      next.merchant = "Enter a merchant name of 2-80 characters.";
    if (amountPaise === null)
      next.amount =
        "Enter INR 0.01 to INR 1,00,00,000 with up to two decimal places.";
    if (values.scenario === "partial_refund" && amountPaise === 1)
      next.amount = "A partial refund scenario requires at least two paise.";
    if (
      !/^\d{4}-\d{2}-\d{2}$/.test(values.date) ||
      !Number.isFinite(Date.parse(values.date)) ||
      new Date(values.date).toISOString().slice(0, 10) !== values.date ||
      values.date > demoDate ||
      values.date < "2020-01-01"
    )
      next.date = "Choose a date from 1 Jan 2020 through the demo date.";
    setErrors(next);
    setFailure("");
    if (Object.keys(next).length) {
      requestAnimationFrame(() =>
        document.getElementById(Object.keys(next)[0])?.focus(),
      );
      return;
    }
    const input = {
      reference: values.reference.trim(),
      merchant: values.merchant.trim(),
      amountPaise: amountPaise!,
      method: values.method,
      date: values.date,
      scenario: values.scenario as Scenario,
      ...(values.time ? { reportedTime: values.time.length === 5 ? `${values.time}:00` : values.time } : {}),
      ...(values.scenario.startsWith("failed")
        ? {
            failureContext: {
              failure_scenario: values.failure,
              domestic: triState(values.domestic),
              customer_fault: triState(values.fault),
            },
          }
        : {}),
    };
    setBusy(true);
    try {
      await create({ ...input, operationId: operationId(input) });
      close();
    } catch (error) {
      setFailure(
        error instanceof Error
          ? error.message
          : "Could not create transaction.",
      );
    } finally {
      setBusy(false);
    }
  }
  const field = (
    key: "reference" | "merchant" | "amount" | "date",
    label: string,
    type = "text",
  ) => (
    <label htmlFor={key}>
      {label}
      <input
        id={key}
        aria-label={label}
        type={type}
        inputMode={key === "amount" ? "decimal" : undefined}
        value={values[key]}
        max={key === "date" ? demoDate : undefined}
        aria-invalid={!!errors[key]}
        aria-describedby={errors[key] ? `${key}-error` : undefined}
        onChange={(e) => setValues({ ...values, [key]: e.target.value })}
      />
      {errors[key] && (
        <span className="field-error" id={`${key}-error`}>
          {errors[key]}
        </span>
      )}
    </label>
  );
  return (
    <Dialog
      title="New demo transaction"
      closeDisabled={busy}
      close={() => {
        if (!busy) close();
      }}
    >
      <form onSubmit={submit} noValidate onChangeCapture={() => setConfirmed(false)}>
        <p className="muted">
          Add a synthetic payment. No money moves. Restore sample data in
          Settings to reset the workspace.
        </p>
        {failure && <ErrorBox message={failure} />}
        <ScreenshotUpload apply={applyOCR} disabled={busy} processing={setReading} />
        <div className="form-grid">
          {field("reference", "Transaction reference")}
          {field("merchant", "Merchant")}
          {field("amount", "Amount (INR)")}
          <label>
            Payment method
            <select
              id="method"
              value={values.method}
              onChange={(e) =>
                setValues({ ...values, method: e.target.value as Method })
              }
            >
              {ocrApplied && <option value="">Choose verified method</option>}
              {methods.map((m) => (
                <option key={m}>{m}</option>
              ))}
            </select>
            {errors.method && <span className="field-error">{errors.method}</span>}
          </label>
          <label className="full-width">
            Simulation scenario
            <select
              id="scenario"
              value={values.scenario}
              onChange={(e) =>
                setValues({ ...values, scenario: e.target.value as Scenario })
              }
            >
              {ocrApplied && <option value="">Choose outcome and account debit</option>}
              {Object.entries(scenarios).map(([key, label]) => (
                <option key={key} value={key}>
                  {label}
                </option>
              ))}
            </select>
            {errors.scenario && <span className="field-error">{errors.scenario}</span>}
          </label>
          {field("date", "Transaction date", "date")}
          {ocrApplied && <label>Reported time (optional)<input type="time" step="1" value={values.time} onChange={e => setValues({ ...values, time: e.target.value })} /><span className="note">Unverified local time. Not used for regulatory deadlines.</span></label>}
          {values.scenario.startsWith("failed") && (
            <fieldset className="full-width failure-facts">
              <legend>Declare synthetic failure facts (optional)</legend>
              <p className="note">
                Unknown facts produce manual review, not assumed compensation.
              </p>
              <div className="form-grid">
                <label>
                  Failure description
                  <select
                    value={values.failure}
                    onChange={(e) =>
                      setValues({
                        ...values,
                        failure: e.target
                          .value as FailureContext["failure_scenario"],
                      })
                    }
                  >
                    {Object.entries(failureOptions).map(([key, label]) => (
                      <option key={key} value={key}>
                        {label}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Domestic payment
                  <select
                    value={values.domestic}
                    onChange={(e) =>
                      setValues({ ...values, domestic: e.target.value })
                    }
                  >
                    <option value="unknown">Not confirmed</option>
                    <option value="yes">Yes</option>
                    <option value="no">No</option>
                  </select>
                </label>
                <label>
                  Customer-caused failure
                  <select
                    value={values.fault}
                    onChange={(e) =>
                      setValues({ ...values, fault: e.target.value })
                    }
                  >
                    <option value="unknown">Not confirmed</option>
                    <option value="yes">Yes</option>
                    <option value="no">No</option>
                  </select>
                </label>
              </div>
            </fieldset>
          )}
        </div>
        {ocrApplied && <label className="ocr-confirm" htmlFor="confirmation"><input id="confirmation" type="checkbox" checked={confirmed} onChange={e => setConfirmed(e.target.checked)} />I reviewed the amount, INR currency, reference, recipient, date, time, payment method and chosen outcome. This is synthetic data.</label>}
        {errors.confirmation && <p role="alert" className="field-error">{errors.confirmation}</p>}
        <div className="dialog-actions">
          <button type="button" onClick={close} disabled={busy}>
            Cancel
          </button>
          <button className="primary" disabled={busy || reading || (ocrApplied && !confirmed)}>
            {busy ? "Simulating..." : "Create demo transaction"}
          </button>
        </div>
      </form>
    </Dialog>
  );
}
