import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Assistant } from "./pages/Assistant";
import { api } from "./lib/api";
import type { AssistantAnswer, AssistantStatus } from "./models/assistant";
import fixture from "./test/fixtures/workspace.json";
vi.mock("./hooks/useWorkspace", () => ({ useWorkspace: () => ({ snapshot: fixture }) }));
const status: AssistantStatus = { retrieval_ready: true, generation_enabled: false, key_configured: false, model: "gemini-3.1-flash-lite", embedding_model: "sentence-transformers/all-MiniLM-L6-v2", index_version: "controlled-test-index", message: "Ready" };
function answer(): AssistantAnswer {
  return { mode: "local", answer: "Review these scoped source passages. No external request was made.", passages: [{ id: "upi-p2p-2026-0", text: "A conditional educational reversal framework, not guaranteed compensation.", title: "Reviewed source", url: "https://rbi.org.in/scripts/NotificationUser.aspx?Id=13807&Mode=0", reference: "Controlled test citation", section: "4(a)", effective_from: "2026-12-24", effective_to: null, verified_on: "2026-12-26", score: 0.8 }], generated: [], assessment: null, complaint_draft: null, generation_error: null, external_used: false, model: null, elapsed_ms: 100, effective_on: "2026-12-27", limitations: ["Educational only. Nothing is sent."] };
}
beforeEach(() => { vi.spyOn(api, "get").mockResolvedValue(status); vi.spyOn(api, "assistant").mockResolvedValue(answer()); });
afterEach(() => { cleanup(); vi.restoreAllMocks(); });
async function start() { const user = userEvent.setup(); render(<Assistant />); await screen.findByText(/Local knowledge ready/); return user; }

it("defaults to local retrieval, works with suggested questions and exposes reviewed citations", async () => {
  const user = await start();
  expect((screen.getByRole("checkbox") as HTMLInputElement).disabled).toBe(true);
  await user.click(screen.getByRole("button", { name: "What happens when a UPI beneficiary is not credited?" }));
  await user.click(screen.getByRole("button", { name: "Search local guidance" }));
  await screen.findByText("Local source retrieval", { exact: false });
  expect(api.assistant).toHaveBeenCalledWith(expect.objectContaining({ external_consent: false }), expect.any(AbortSignal));
  expect(screen.getByRole("link", { name: /Official RBI source/ }).getAttribute("href")).toContain("rbi.org.in");
  await user.click(screen.getByRole("button", { name: "Clear conversation" }));
  expect(screen.queryByText(/Review these scoped/)).toBeNull();
});

it("requires explicit per-request Gemini consent and clears it after submission", async () => {
  vi.mocked(api.get).mockResolvedValue({ ...status, generation_enabled: true, key_configured: true });
  const user = await start();
  const consent = screen.getByRole("checkbox") as HTMLInputElement;
  expect(consent.checked).toBe(false);
  await user.type(screen.getByLabelText("Your question"), "Explain UPI reversal conditions");
  await user.click(consent);
  await user.click(screen.getByRole("button", { name: "Ask with Gemini" }));
  await screen.findByText(/Review these scoped/);
  expect(api.assistant).toHaveBeenCalledWith(expect.objectContaining({ external_consent: true }), expect.any(AbortSignal));
  expect(consent.checked).toBe(false);
});

it("keeps retrieved sources visible when Gemini quota fails", async () => {
  vi.mocked(api.assistant).mockResolvedValue({ ...answer(), generation_error: "Gemini free quota unavailable. Local sources remain available.", external_used: true });
  const user = await start();
  await user.type(screen.getByLabelText("Your question"), "Explain RBI UPI conditions");
  await user.click(screen.getByRole("button", { name: "Search local guidance" }));
  expect(await screen.findByText(/Gemini free quota unavailable/)).toBeTruthy();
  expect(screen.getByText("Reviewed source passages")).toBeTruthy();
  expect(screen.queryByText(/Gemini explanation/)).toBeNull();
});

it("retries a failed network request locally and announces pending work", async () => {
  vi.mocked(api.assistant).mockRejectedValueOnce(new Error("Local backend unavailable"));
  const user = await start();
  await user.type(screen.getByLabelText("Your question"), "UPI reversal conditions");
  await user.click(screen.getByRole("button", { name: "Search local guidance" }));
  await screen.findByRole("alert");
  await user.click(screen.getByRole("button", { name: "Retry locally" }));
  await screen.findByText(/Review these scoped/);
  expect(vi.mocked(api.assistant).mock.calls.at(-1)?.[0]).toMatchObject({ external_consent: false });
});

it("requires transaction context for complaint drafts and permits editing/copying locally", async () => {
  vi.mocked(api.assistant).mockResolvedValue({ ...answer(), complaint_draft: "SYNTHETIC DRAFT. Nothing sent." });
  const user = await start();
  const copy = vi.fn().mockResolvedValue(undefined);
  Object.defineProperty(navigator, "clipboard", { configurable: true, value: { writeText: copy } });
  await user.selectOptions(screen.getByRole("combobox", { name: /Help with/ }), "complaint");
  await user.type(screen.getByLabelText("Your question"), "Prepare a payment complaint");
  await user.click(screen.getByRole("button", { name: "Search local guidance" }));
  expect(await screen.findByRole("alert")).toBeTruthy();
  expect(api.assistant).not.toHaveBeenCalled();
  await user.selectOptions(screen.getByRole("combobox", { name: /Transaction context/ }), "demo-1");
  await user.click(screen.getByRole("button", { name: "Search local guidance" }));
  const draft = await screen.findByLabelText("Editable complaint draft");
  await user.type(draft, " Reviewed locally.");
  await user.click(screen.getByRole("button", { name: "Copy complaint draft" }));
  await waitFor(() => expect(copy).toHaveBeenCalledWith("SYNTHETIC DRAFT. Nothing sent. Reviewed locally."));
  expect(screen.getByText("Draft copied. Nothing was sent.")).toBeTruthy();
});
