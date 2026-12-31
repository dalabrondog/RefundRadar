import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ScreenshotUpload } from "./components/ScreenshotUpload";
import { api } from "./lib/api";
import type { OCRResult, OCRField } from "./models/ocr";

const field = (value: string | number | null, state: OCRField["state"] = "present"): OCRField => ({ value, state, confidence: value === null ? null : 90, candidates: value === null ? [] : [value], note: "Verify against the fictional screenshot." });
function draft(): OCRResult {
  return { fields: { amount_paise: field(12550, "low_confidence"), currency: field("INR"), reference: field("FICTION-6001"), merchant: field("Mango Meadow"), method: { ...field(null, "ambiguous"), candidates: ["UPI P2P", "UPI Merchant"] }, date: field("2026-12-18"), time: field(null, "missing"), payment_status: field("failed") }, text: "Controlled synthetic response for interaction tests", mean_confidence: 70, duration_ms: 1200, selected_strategy: "contrast", warnings: [], requires_review: true, persisted: false };
}
beforeEach(() => {
  URL.createObjectURL = vi.fn(() => "blob:ocr-test-preview");
  URL.revokeObjectURL = vi.fn();
});
afterEach(() => { cleanup(); vi.restoreAllMocks(); });

it("accepts a dropped image, announces processing and exposes uncertainty before applying a draft", async () => {
  const user = userEvent.setup();
  let finish!: (value: OCRResult) => void;
  vi.spyOn(api, "upload").mockImplementation(() => new Promise(resolve => { finish = resolve as typeof finish; }));
  const apply = vi.fn();
  const processing = vi.fn();
  render(<ScreenshotUpload apply={apply} disabled={false} processing={processing} />);
  const file = new File(["fictional"], "drop.webp", { type: "image/webp" });
  fireEvent.drop(screen.getByLabelText("Choose screenshot").closest(".ocr-drop")!, { dataTransfer: { files: [file] } });
  expect(screen.getByAltText("Selected payment screenshot for review")).toBeTruthy();
  await user.click(screen.getByRole("button", { name: "Extract details" }));
  expect(screen.getByRole("status").textContent).toContain("Uploading and reading locally");
  expect((screen.getByRole("button", { name: "Reading screenshot…" }) as HTMLButtonElement).disabled).toBe(true);
  expect(apply).not.toHaveBeenCalled();
  const result = draft();
  finish(result);
  await screen.findByRole("heading", { name: "Review extracted details" });
  expect(screen.getByText(/low confidence/)).toBeTruthy();
  expect(screen.getByText(/Candidates: UPI P2P, UPI Merchant/)).toBeTruthy();
  expect(screen.getByText(/missing\./)).toBeTruthy();
  expect(processing).toHaveBeenLastCalledWith(false);
  expect(apply).not.toHaveBeenCalled();
  await user.click(screen.getByRole("button", { name: "Use extracted fields" }));
  expect(apply).toHaveBeenCalledWith(result);
});

it("rejects multiple files and unsupported drops before OCR", () => {
  const upload = vi.spyOn(api, "upload");
  render(<ScreenshotUpload apply={vi.fn()} disabled={false} processing={vi.fn()} />);
  const drop = screen.getByLabelText("Choose screenshot").closest(".ocr-drop")!;
  const image = new File(["fictional"], "one.png", { type: "image/png" });
  fireEvent.drop(drop, { dataTransfer: { files: [image, image] } });
  expect(screen.getByRole("alert").textContent).toContain("one screenshot");
  fireEvent.drop(drop, { dataTransfer: { files: [new File(["text"], "bad.txt", { type: "text/plain" })] } });
  expect(screen.getByRole("alert").textContent).toContain("PNG, JPEG or WebP");
  expect(upload).not.toHaveBeenCalled();
});

it("aborts an outstanding upload and revokes its preview when the dialog closes", async () => {
  const user = userEvent.setup();
  let signal: AbortSignal | undefined;
  vi.spyOn(api, "upload").mockImplementation((_path, _body, suppliedSignal) => { signal = suppliedSignal; return new Promise(() => {}); });
  const view = render(<ScreenshotUpload apply={vi.fn()} disabled={false} processing={vi.fn()} />);
  await user.upload(screen.getByLabelText("Choose screenshot"), new File(["fictional"], "preview.png", { type: "image/png" }));
  await user.click(screen.getByRole("button", { name: "Extract details" }));
  expect(signal?.aborted).toBe(false);
  view.unmount();
  expect(signal?.aborted).toBe(true);
  expect(URL.revokeObjectURL).toHaveBeenCalledWith("blob:ocr-test-preview");
});
