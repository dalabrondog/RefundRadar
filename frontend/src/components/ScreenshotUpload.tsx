import { useEffect, useRef, useState } from "react";
import { api } from "../lib/api";
import type { OCRResult } from "../models/ocr";
import { inr as money } from "../utils/finance";

const labels: Record<keyof OCRResult["fields"], string> = { amount_paise: "Amount", currency: "Currency", reference: "Reference", method: "Payment method", merchant: "Merchant or recipient", date: "Date", time: "Time", payment_status: "Reported status" };

export function ScreenshotUpload({ apply, disabled, processing }: { apply: (result: OCRResult) => void; disabled: boolean; processing: (busy: boolean) => void }) {
  const [file, setFile] = useState<File>();
  const [preview, setPreview] = useState("");
  const [result, setResult] = useState<OCRResult>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const controller = useRef<AbortController | null>(null);
  const previewURL = useRef("");
  useEffect(() => () => { controller.current?.abort(); if (previewURL.current) URL.revokeObjectURL(previewURL.current); }, []);
  function choose(files: FileList | null) {
    if (disabled || busy) return;
    if (previewURL.current) URL.revokeObjectURL(previewURL.current);
    previewURL.current = "";
    setResult(undefined); setError(""); setFile(undefined); setPreview("");
    if (!files?.length) return;
    if (files.length !== 1) { setError("Choose one screenshot at a time."); return; }
    const selected = files[0];
    if (!["image/png", "image/jpeg", "image/webp"].includes(selected.type)) { setError("Use a PNG, JPEG or WebP screenshot."); return; }
    if (!selected.size || selected.size > 4 * 1024 * 1024) { setError("Choose an image up to 4 MiB."); return; }
    setFile(selected);
    previewURL.current = URL.createObjectURL(selected);
    setPreview(previewURL.current);
  }
  async function extract() {
    if (!file) return;
    const abort = new AbortController(); controller.current = abort;
    setBusy(true); processing(true); setError(""); setResult(undefined);
    const body = new FormData(); body.append("file", file); body.append("strategy", "auto");
    try { setResult(await api.upload<OCRResult>("/ocr/extract", body, abort.signal)); }
    catch (e) { if (!abort.signal.aborted) setError(e instanceof Error ? e.message : "Extraction failed. Try a clearer screenshot."); }
    finally { if (!abort.signal.aborted) { setBusy(false); processing(false); } }
  }
  return <section className="ocr-section" aria-labelledby="ocr-title">
    <h3 id="ocr-title">Upload screenshot</h3>
    <p className="note">Use fictional payment images. Processing stays on this computer; screenshots are not retained. Extraction does not save a transaction.</p>
    <div className="ocr-drop" onDragOver={e => e.preventDefault()} onDrop={e => { e.preventDefault(); choose(e.dataTransfer.files); }}>
      <label>Choose screenshot <input type="file" accept="image/png,image/jpeg,image/webp" disabled={disabled || busy} onChange={e => { choose(e.target.files); e.target.value = ""; }} /></label>
      <span className="note">Or drop one image here · PNG, JPEG, WebP · up to 4 MiB</span>
    </div>
    {file && <div className="ocr-preview">{preview && <img src={preview} alt="Selected payment screenshot for review" onError={() => { setPreview(""); setError("This image cannot be previewed. Choose a valid screenshot."); }} />}<span className="note">{file.name}</span><button type="button" disabled={disabled || busy} onClick={extract}>{busy ? "Reading screenshot…" : "Extract details"}</button></div>}
    {busy && <p role="status">Uploading and reading locally. This can take up to 20 seconds.</p>}
    {error && <p className="field-error" role="alert">{error}</p>}
    {result && <div className="ocr-result">
      <h3>Review extracted details</h3>
      <p className="note">{(result.duration_ms / 1000).toFixed(1)}s · Recognition score {result.mean_confidence.toFixed(0)}/100. A high score does not verify a payment.</p>
      <dl>{Object.entries(result.fields).map(([key, field]) => <div key={key}><dt>{labels[key as keyof typeof labels]}</dt><dd>{field.value === null ? "Not confirmed" : key === "amount_paise" ? money(Number(field.value)) : String(field.value)}<small>{field.state.replaceAll("_", " ")}{field.confidence !== null ? ` · ${field.confidence.toFixed(0)}/100` : ""}. {field.note}{field.candidates.length > 1 ? ` Candidates: ${field.candidates.join(", ")}.` : ""}</small></dd></div>)}</dl>
      <details><summary>Recognized text</summary><pre>{result.text}</pre></details>
      <p className="note">Payment outcome, account debit and regulatory facts must be chosen independently below.</p>
      <button type="button" disabled={disabled || busy} onClick={() => apply(result)}>Use extracted fields</button>
    </div>}
  </section>;
}
