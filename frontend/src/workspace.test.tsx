import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  cleanup,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { StrictMode } from "react";
import App from "./App";
import { RenderErrorBoundary } from "./components/RenderErrorBoundary";
import { Dialog } from "./components/UI";
import { transactionService } from "./services/transactions";
import { inr, parsePaise } from "./utils/finance";
import { api } from "./lib/api";
import type { ApiWorkspace, ApiTransaction } from "./models/transaction";
import fixture from "./test/fixtures/workspace.json";
import type { OCRResult } from "./models/ocr";
const ocrField = (value: string | number | null, state = "present") => ({ value, state, confidence: 92, candidates: value === null ? [] : [value], note: "Review this reading." });
const ocrFixture = { fields: { amount_paise: ocrField(124550), currency: ocrField("INR"), reference: ocrField("FICTION-UPI-6001"), merchant: ocrField("Mango Meadow Studio"), method: ocrField("UPI P2P"), date: ocrField("2026-12-18"), time: ocrField("14:32:00"), payment_status: ocrField("failed") }, text: "Synthetic OCR test response", mean_confidence: 92, duration_ms: 800, selected_strategy: "original", warnings: [], requires_review: true, persisted: false } as OCRResult;
let workspace: ApiWorkspace;
let failHealth = false;
let failSnapshot = false;
let databaseAvailable = true;
let rejectMutation = false;
const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
const failure = (message: string, status = 409) =>
  json({ error: { code: "simulation_error", message, details: [] } }, status);

it("offers keyboard chart details and dismisses the tooltip with Escape", async () => {
  const user = await start();
  const chart = screen.getByRole("group", { name: /^Recovered refunds by period:/ });
  const period = within(chart).getAllByRole("group")[0];
  period.focus();
  expect(document.activeElement).toBe(period);
  expect(period.getAttribute("aria-label")).toContain("recovered");
  await user.keyboard("{Escape}");
  expect(period.getAttribute("data-tooltip-dismissed")).toBe("true");
  expect(screen.getByText("Recovered refunds by completion date")).toBeTruthy();
});

it("resets route scroll and supports menu Escape with focus restoration", async () => {
  const user = await start();
  await user.click(screen.getByRole("button", { name: "Open navigation" }));
  expect(screen.getByRole("button", { name: "Close navigation" }).getAttribute("aria-expanded")).toBe("true");
  await user.keyboard("{Escape}");
  expect(document.activeElement).toBe(screen.getByRole("button", { name: "Open navigation" }));
  const link = screen.getByRole("link", { name: "Transactions" });
  link.focus();
  await user.keyboard("{Enter}");
  expect(await screen.findByRole("heading", { level: 1, name: "Transactions" })).toBe(document.activeElement);
  expect(window.scrollTo).toHaveBeenCalledWith({ top: 0, left: 0, behavior: "instant" });
});

it("prevents native Escape closing while a dialog operation is busy", () => {
  const close = vi.fn();
  const view = render(<Dialog title="Saving case" close={close} closeDisabled><p>Saving...</p></Dialog>);
  const dialog = screen.getByRole("dialog");
  expect((screen.getByRole("button", { name: "Close dialog" }) as HTMLButtonElement).disabled).toBe(true);
  expect(dialog.dispatchEvent(new Event("cancel", { cancelable: true }))).toBe(false);
  expect(close).not.toHaveBeenCalled();
  view.rerender(<Dialog title="Saving case" close={close}><p>Saved</p></Dialog>);
  dialog.dispatchEvent(new Event("cancel", { cancelable: true }));
  expect(close).toHaveBeenCalledOnce();
});

beforeEach(() => {
  vi.stubGlobal("URL", URL);
  URL.createObjectURL = vi.fn(() => "blob:synthetic-preview");
  URL.revokeObjectURL = vi.fn();
  vi.stubGlobal("scrollTo", vi.fn());
  workspace = structuredClone(fixture) as ApiWorkspace;
  failHealth = false;
  failSnapshot = false;
  databaseAvailable = true;
  rejectMutation = false;
  window.history.replaceState({}, "", "/");
  vi.stubGlobal(
    "fetch",
    vi.fn(async (resource: string, init?: RequestInit) => {
      const url = new URL(resource);
      const path = url.pathname.replace("/api/v1", "");
      const query = url.searchParams;
      const body = init?.body && !(init.body instanceof FormData) ? JSON.parse(String(init.body)) : null;
      if (path === "/ocr/extract") return json(ocrFixture);
      if (path === "/assistant/status") return json({ retrieval_ready: true, generation_enabled: false, key_configured: false, model: "gemini-3.1-flash-lite", embedding_model: "sentence-transformers/all-MiniLM-L6-v2", index_version: "test", message: "Local knowledge ready." });
      if (path === "/storage") return json({ mode: "memory", available: databaseAvailable, project: null, endpoint: null, workspace: null, persistence: "process_memory", message: "Temporary test storage." });
      if (path === "/health") {
        if (failHealth) throw new Error("offline");
        return json({ status: "ok", service: "RefundRadar" });
      }
      if (path === "/workspace") {
        if (failSnapshot) throw new Error("offline");
        return json(workspace);
      }
      if (path === "/transactions/export.csv")
        return new Response("Reference,Amount INR\r\nRR-DEMO-102401,2450.00");
      if (init?.method === "POST" && rejectMutation)
        return failure("The backend rejected this simulation.");
      if (path === "/demo/reset" && init?.method === "POST") {
        vi.stubGlobal("scrollTo", vi.fn());
  workspace = structuredClone(fixture) as ApiWorkspace;
        return json(workspace);
      }
      if (path === "/transactions" && init?.method === "POST") {
        const tx: ApiTransaction = {
          ...structuredClone(workspace.transactions[0]),
          id: "created-id",
          reference: body.reference,
          merchant: body.merchant,
          amount_paise: body.amount_paise,
          debited_paise:
            body.scenario === "failed_without_debit" ? 0 : body.amount_paise,
          method: body.method,
          scenario: body.scenario,
          date: body.date,
          payment_status: body.scenario.startsWith("failed")
            ? "failed"
            : "succeeded",
          display_status: body.scenario.startsWith("failed")
            ? "Failed"
            : "Completed",
          refunds: [],
          disputes: [],
          events: [],
          recovered_paise: 0,
          pending_paise: 0,
          refundable_paise: body.amount_paise,
          overdue: false,
          requires_attention: false,
          expected_date: null,
        };
        workspace.transactions.unshift(tx);
        workspace.dashboard.transaction_count++;
        workspace.revision++;
        return json(tx, 201);
      }
      if (path === "/transactions") {
        let records = workspace.transactions.filter(
          (t) =>
            t.reference
              .toLowerCase()
              .includes((query.get("search") ?? "").toLowerCase()) &&
            (!query.get("status") ||
              t.display_status === query.get("status")) &&
            (!query.get("method") || t.method === query.get("method")) &&
            (!query.get("date_from") || t.date >= query.get("date_from")!) &&
            (!query.get("date_to") || t.date <= query.get("date_to")!) &&
            (query.get("attention") !== "true" || t.requires_attention),
        );
        const key = ({ amount: "amount_paise", status: "display_status" }[
          query.get("sort") ?? ""
        ] ??
          query.get("sort") ??
          "date") as keyof ApiTransaction;
        records = records.sort(
          (a, b) =>
            (typeof a[key] === "number"
              ? Number(a[key]) - Number(b[key])
              : String(a[key]).localeCompare(String(b[key]))) *
            (query.get("order") === "asc" ? 1 : -1),
        );
        const page = Number(query.get("page") || 1),
          size = Number(query.get("page_size") || 8);
        return json({
          items: records.slice((page - 1) * size, page * size),
          total: records.length,
          page,
          page_size: size,
        });
      }
      if (
        /^\/transactions\/[^/]+\/refunds$/.test(path) &&
        init?.method === "POST"
      ) {
        const tx = workspace.transactions.find(
          (t) => t.id === path.split("/")[2],
        )!;
        const refund = {
          id: "created-refund",
          reference: "RF-TEST",
          transaction_id: tx.id,
          amount_paise: body.amount_paise,
          status: "pending" as const,
          expected_date: "2026-12-23",
          created_at: "2026-12-20T12:00:00Z",
          updated_at: "2026-12-20T12:00:00Z",
          completed_at: null,
        };
        tx.refunds.push(refund);
        tx.pending_paise = body.amount_paise;
        tx.refundable_paise -= body.amount_paise;
        tx.display_status = "Pending";
        workspace.refunds.push(refund);
        workspace.revision++;
        return json(refund, 201);
      }
      if (
        /^\/refunds\/[^/]+\/transitions$/.test(path) &&
        init?.method === "POST"
      ) {
        const refund = workspace.refunds.find(
          (r) => r.id === path.split("/")[2],
        )!;
        refund.status = body.status;
        const tx = workspace.transactions.find(
          (t) => t.id === refund.transaction_id,
        )!;
        tx.refunds = tx.refunds.map((r) => (r.id === refund.id ? refund : r));
        workspace.revision++;
        return json(refund);
      }
      if (path.startsWith("/transactions/")) {
        const record = workspace.transactions.find(
          (t) => t.id === path.split("/")[2],
        );
        return record ? json(record) : failure("Not found", 404);
      }
      throw new Error(
        `Unexpected API request: ${init?.method ?? "GET"} ${path}`,
      );
    }),
  );
  HTMLDialogElement.prototype.showModal = function () {
    this.setAttribute("open", "");
  };
  HTMLDialogElement.prototype.close = function () {
    this.removeAttribute("open");
  };
  URL.createObjectURL = vi.fn(() => "blob:demo");
  URL.revokeObjectURL = vi.fn();
});
afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});
async function start(path = "/") {
  window.history.replaceState({}, "", path);
  const user = userEvent.setup();
  render(<App />);
  await screen.findByText(/12 internal transactions/);
  return user;
}
async function tableReady() {
  await screen.findByRole("table");
}

it("mounts the workspace with the entry providers and StrictMode", async () => {
  render(
    <StrictMode>
      <RenderErrorBoundary>
        <App />
      </RenderErrorBoundary>
    </StrictMode>,
  );
  await screen.findByText(/12 internal transactions/);
  expect(await screen.findByText("Backend online")).toBeTruthy();
  expect(screen.getByRole("heading", { name: "Overview" })).toBeTruthy();
});
it("shows an actionable recovery screen if a child fails to render", () => {
  vi.spyOn(console, "error").mockImplementation(() => {});
  function BrokenChild(): never {
    throw new Error("Render regression probe");
  }
  render(
    <RenderErrorBoundary>
      <BrokenChild />
    </RenderErrorBoundary>,
  );
  expect(screen.getByRole("alert").textContent).toContain(
    "RefundRadar could not load",
  );
  expect(screen.getByRole("button", { name: "Reload workspace" })).toBeTruthy();
});
describe("typed API adapter and integer money", () => {
  it("formats paise with Indian grouping and parses decimal strings exactly", () => {
    expect(inr(12345678)).toContain("1,23,456.78");
    expect(parsePaise("0.29")).toBe(29);
    expect(parsePaise("100.01")).toBe(10001);
    for (const invalid of ["0", "-1", "1.001", "NaN", "10000000.01"])
      expect(parsePaise(invalid)).toBeNull();
  });
  it("uses backend state for create and reset rather than frontend memory", async () => {
    const request = {
      operationId: crypto.randomUUID(),
      reference: "NEW-DEMO-123",
      merchant: "API shop",
      amountPaise: 29,
      method: "UPI P2P" as const,
      date: "2026-12-20",
      scenario: "failed_with_debit" as const,
    };
    await transactionService.create(request);
    expect(
      (await transactionService.snapshot()).dashboard.transaction_count,
    ).toBe(13);
    const write = vi
      .mocked(fetch)
      .mock.calls.find(
        ([url, init]) =>
          String(url).endsWith("/transactions") && init?.method === "POST",
      );
    expect(JSON.parse(String(write?.[1]?.body))).toMatchObject({
      operation_id: request.operationId,
      amount_paise: 29,
      scenario: "failed_with_debit",
    });
    expect(
      (await transactionService.reset(crypto.randomUUID())).dashboard
        .transaction_count,
    ).toBe(12);
  });
  it("exports backend CSV and reports structured validation failures", async () => {
    vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
    await transactionService.exportCsv({ status: "Pending" });
    expect(URL.createObjectURL).toHaveBeenCalled();
    expect(
      vi
        .mocked(fetch)
        .mock.calls.some(([url]) =>
          String(url).includes("export.csv?status=Pending"),
        ),
    ).toBe(true);
    vi.mocked(fetch).mockResolvedValueOnce(
      json(
        {
          error: {
            code: "validation_error",
            message: "Request validation failed.",
            details: [
              { loc: ["body", "amount_paise"], message: "must be positive" },
            ],
          },
        },
        422,
      ),
    );
    await expect(api.post("/transactions", {})).rejects.toThrow(
      "amount_paise: must be positive",
    );
  });
});
describe("API-driven application interactions", () => {
  it("loads backend dashboard values without recalculating them locally", async () => {
    workspace.dashboard.pending_paise = 12345;
    await start();
    expect(screen.getByText("\u20b9123.45")).toBeTruthy();
    expect(await screen.findByText("Backend online")).toBeTruthy();
    expect(screen.getByText("2 refund cases need follow-up")).toBeTruthy();
    expect(screen.getByRole("group", { name: /^Recovered refunds by period:/ }).getAttribute("aria-label")).toContain(
      "\u20b96,999.00",
    );
  });
  it("supports search, empty results, clear, status/method/date filters", async () => {
    const user = await start("/transactions");
    await tableReady();
    const search = screen.getByPlaceholderText("Search reference...");
    await user.type(search, "102401");
    await waitFor(() =>
      expect(screen.getAllByRole("button", { name: /^View RR/ })).toHaveLength(
        1,
      ),
    );
    await user.clear(search);
    await user.type(search, "missing");
    expect(await screen.findByText("No transactions found")).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "Clear" }));
    await user.selectOptions(screen.getByLabelText("Status"), "Recovered");
    await waitFor(() =>
      expect(screen.getAllByRole("button", { name: /^View RR/ })).toHaveLength(
        3,
      ),
    );
    await user.selectOptions(
      screen.getByLabelText("Payment method"),
      "Debit card",
    );
    await waitFor(() =>
      expect(screen.getAllByRole("button", { name: /^View RR/ })).toHaveLength(
        1,
      ),
    );
    await user.type(screen.getByLabelText("From date"), "2026-12-10");
    expect(await screen.findByText("No transactions found")).toBeTruthy();
    await user.type(screen.getByLabelText("To date"), "2026-12-01");
    expect(screen.getByRole("alert").textContent).toContain("From date");
  });
  it("requests server-side sorting and pagination", async () => {
    const user = await start("/transactions");
    await tableReady();
    await user.click(screen.getByRole("button", { name: "Amount" }));
    await tableReady();
    await waitFor(() =>
      expect(
        within(screen.getByRole("table")).getAllByRole("row")[1].textContent,
      ).toContain("Uber"),
    );
    await user.click(screen.getByRole("button", { name: "Amount" }));
    await tableReady();
    await waitFor(() =>
      expect(
        within(screen.getByRole("table")).getAllByRole("row")[1].textContent,
      ).toContain("Amazon India"),
    );
    await user.click(screen.getByRole("button", { name: "Next page" }));
    expect(await screen.findByText("Page 2 of 2")).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "Previous page" }));
    expect(await screen.findByText("Page 1 of 2")).toBeTruthy();
    expect(
      vi
        .mocked(fetch)
        .mock.calls.some(([url]) =>
          String(url).includes("sort=amount&order=desc&page=2"),
        ),
    ).toBe(true);
  });
  it("validates creation and submits the selected simulation scenario in paise", async () => {
    const user = await start();
    await user.click(screen.getByRole("button", { name: "New Transaction" }));
    await user.click(
      screen.getByRole("button", { name: "Create demo transaction" }),
    );
    expect(
      screen.getByText("Use 6-40 letters, numbers or hyphens."),
    ).toBeTruthy();
    await user.type(
      screen.getByLabelText("Transaction reference"),
      "TEST-DEMO-123",
    );
    await user.type(screen.getByLabelText("Merchant"), "Test store");
    await user.type(screen.getByLabelText("Amount (INR)"), "1234.50");
    await user.selectOptions(
      screen.getByLabelText("Simulation scenario"),
      "failed_with_debit",
    );
    await user.click(
      screen.getByRole("button", { name: "Create demo transaction" }),
    );
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
    expect(await screen.findByText(/13 internal transactions/)).toBeTruthy();
    expect(workspace.transactions[0]).toMatchObject({
      amount_paise: 123450,
      payment_status: "failed",
      debited_paise: 123450,
    });
  });
  it("opens server-fetched details, copies reference and closes dialog", async () => {
    const user = await start("/transactions");
    await tableReady();
    await user.type(
      screen.getByPlaceholderText("Search reference..."),
      "102401",
    );
    await user.click(
      await screen.findByRole("button", { name: "View RR-DEMO-102401" }),
    );
    expect(await screen.findByText("Event history")).toBeTruthy();
    expect(screen.getByRole("dialog").textContent).toContain("DSP-DEMO-104");
    await user.click(
      screen.getByRole("button", { name: "Copy transaction reference" }),
    );
    expect(
      await within(screen.getByRole("dialog")).findByText(
        "Transaction reference copied.",
      ),
    ).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "Close dialog" }));
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(
      vi
        .mocked(fetch)
        .mock.calls.some(([url]) =>
          String(url).endsWith("/transactions/demo-1"),
        ),
    ).toBe(true);
  });
  it("exports the matching backend query and notifies success", async () => {
    const user = await start("/transactions");
    await tableReady();
    vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
    await user.type(
      screen.getByPlaceholderText("Search reference..."),
      "102401",
    );
    await screen.findByRole("button", { name: "View RR-DEMO-102401" });
    await user.click(screen.getByRole("button", { name: "Export CSV" }));
    expect(
      await screen.findByText("Matching synthetic transactions exported."),
    ).toBeTruthy();
    expect(
      vi
        .mocked(fetch)
        .mock.calls.some(([url]) =>
          String(url).includes("export.csv?search=102401"),
        ),
    ).toBe(true);
  });
  it("filters refunds and opens real dispute history from the snapshot", async () => {
    const user = await start("/refunds?status=overdue");
    expect(
      screen.getAllByRole("button", { name: /^View timeline for / }),
    ).toHaveLength(2);
    await user.selectOptions(
      screen.getByLabelText("Show refunds"),
      "recovered",
    );
    expect(
      screen.getAllByRole("button", { name: /^View timeline for / }),
    ).toHaveLength(3);
    await user.click(screen.getByRole("link", { name: "Disputes" }));
    expect(
      screen.getAllByRole("button", { name: /^Case history for / }),
    ).toHaveLength(3);
    await user.click(
      screen.getAllByRole("button", { name: /^Case history for / })[0],
    );
    expect(await screen.findByText("Event history")).toBeTruthy();
    expect(screen.getByRole("dialog").textContent).toContain("Dispute opened");
  });
  it("opens the local assistant, marks remaining future pages honestly and confirms backend reset", async () => {
    const user = await start();
    await user.click(screen.getByRole("link", { name: /AI Assistant/ }));
    expect(screen.getByRole("heading", { name: "Ask about payment failures" })).toBeTruthy();
    await user.click(screen.getByRole("link", { name: /Payment Analytics/ }));
    expect(
      screen.getByRole("heading", { name: "PhonePe Pulse" }),
    ).toBeTruthy();
    await user.click(screen.getByRole("link", { name: "Settings" }));
    await user.click(screen.getByRole("button", { name: "Reset demo" }));
    await user.click(screen.getByRole("button", { name: "Keep workspace" }));
    expect(screen.queryByRole("dialog")).toBeNull();
    await user.click(screen.getByRole("button", { name: "Reset demo" }));
    await user.click(
      within(screen.getByRole("dialog")).getByRole("button", {
        name: "Reset demo",
      }),
    );
    expect(
      await screen.findByText("Demo workspace reset on the backend."),
    ).toBeTruthy();
  });
  it("does not fall back to fictional data when offline and reconnects", async () => {
    failHealth = true;
    failSnapshot = true;
    const user = userEvent.setup();
    render(<App />);
    expect(await screen.findByText("Backend offline")).toBeTruthy();
    expect(
      screen.queryByRole("heading", { name: "Refund activity" }),
    ).toBeNull();
    expect(
      screen
        .getByRole("button", { name: "New Transaction" })
        .hasAttribute("disabled"),
    ).toBe(true);
    failHealth = false;
    failSnapshot = false;
    await user.click(screen.getByRole("button", { name: "Reconnect backend" }));
    expect(await screen.findByText("Backend online")).toBeTruthy();
    expect(await screen.findByText(/12 internal transactions/)).toBeTruthy();
  });
  it("shows load failure and retries the backend snapshot", async () => {
    failSnapshot = true;
    const user = userEvent.setup();
    render(<App />);
    expect(await screen.findByRole("alert")).toBeTruthy();
    failSnapshot = false;
    await user.click(screen.getByRole("button", { name: "Try again" }));
    expect(await screen.findByText(/12 internal transactions/)).toBeTruthy();
  });
  it("opens mobile navigation and closes it on route selection", async () => {
    const user = await start();
    const toggle = screen.getByRole("button", { name: "Open navigation" });
    await user.click(toggle);
    expect(toggle.getAttribute("aria-expanded")).toBe("true");
    await user.click(screen.getByRole("link", { name: "Transactions" }));
    expect(toggle.getAttribute("aria-expanded")).toBe("false");
  });
  it("keeps a rejected mutation visible and reuses its operation ID on retry", async () => {
    const user = await start();
    await user.click(screen.getByRole("button", { name: "New Transaction" }));
    await user.type(
      screen.getByLabelText("Transaction reference"),
      "RETRY-DEMO-123",
    );
    await user.type(screen.getByLabelText("Merchant"), "Test store");
    await user.type(screen.getByLabelText("Amount (INR)"), "10.01");
    rejectMutation = true;
    await user.click(
      screen.getByRole("button", { name: "Create demo transaction" }),
    );
    expect(await screen.findByRole("alert")).toBeTruthy();
    const first = JSON.parse(
      String(
        vi
          .mocked(fetch)
          .mock.calls.filter(([, init]) => init?.method === "POST")
          .at(-1)?.[1]?.body,
      ),
    );
    rejectMutation = false;
    await user.click(
      screen.getByRole("button", { name: "Create demo transaction" }),
    );
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
    const second = JSON.parse(
      String(
        vi
          .mocked(fetch)
          .mock.calls.filter(([, init]) => init?.method === "POST")
          .at(-1)?.[1]?.body,
      ),
    );
    expect(second.operation_id).toBe(first.operation_id);
  });
  it("initiates a refund and sends lifecycle transitions to the backend", async () => {
    const user = await start("/transactions");
    await tableReady();
    await user.type(
      screen.getByPlaceholderText("Search reference..."),
      "102405",
    );
    await user.click(
      await screen.findByRole("button", { name: "View RR-DEMO-102405" }),
    );
    await screen.findByText("Event history");
    await user.type(screen.getByLabelText("Refund amount (INR)"), "125.50");
    await user.click(
      screen.getByRole("button", { name: "Initiate simulated refund" }),
    );
    await screen.findByRole("button", { name: "Start processing" });
    expect(
      vi
        .mocked(fetch)
        .mock.calls.some(
          ([url, init]) =>
            String(url).endsWith("/transactions/demo-5/refunds") &&
            JSON.parse(String(init?.body)).amount_paise === 12550,
        ),
    ).toBe(true);
    await user.click(screen.getByRole("button", { name: "Start processing" }));
    await screen.findByRole("button", { name: "Complete refund" });
    await user.click(screen.getByRole("button", { name: "Complete refund" }));
    await screen.findByText("Refund completed");
    expect(
      vi
        .mocked(fetch)
        .mock.calls.filter(
          ([url, init]) =>
            String(url).endsWith("/refunds/created-refund/transitions") &&
            init?.method === "POST",
        ),
    ).toHaveLength(2);
  });
  it("keeps writes unsuccessful when FastAPI is unavailable", async () => {
    const user = await start();
    await user.click(screen.getByRole("button", { name: "New Transaction" }));
    await user.type(
      screen.getByLabelText("Transaction reference"),
      "OFFLINE-DEMO",
    );
    await user.type(screen.getByLabelText("Merchant"), "Demo shop");
    await user.type(screen.getByLabelText("Amount (INR)"), "10");
    vi.mocked(fetch).mockRejectedValueOnce(new Error("offline"));
    await user.click(
      screen.getByRole("button", { name: "Create demo transaction" }),
    );
    expect(await screen.findByRole("alert")).toBeTruthy();
    expect(screen.getByRole("dialog")).toBeTruthy();
    expect(workspace.dashboard.transaction_count).toBe(12);
  });
});

it("shows storage status and disables reset while the database is unavailable", async () => {
  databaseAvailable = false;
  const user = await start("/settings");
  expect(await screen.findByText("Unavailable")).toBeTruthy();
  expect((screen.getByRole("button", { name: "Reset demo" }) as HTMLButtonElement).disabled).toBe(true);
  databaseAvailable = true;
  await user.click(screen.getByRole("button", { name: "Check database connection" }));
  await screen.findByText("Connected");
  expect((screen.getByRole("button", { name: "Reset demo" }) as HTMLButtonElement).disabled).toBe(false);
});

it("keeps Settings reachable when workspace data cannot be loaded", async () => {
  failSnapshot = true;
  window.history.replaceState({}, "", "/settings");
  render(<App />);
  expect(await screen.findByRole("heading", { name: "Demo workspace" })).toBeTruthy();
  expect(screen.getByRole("button", { name: "Check database connection" })).toBeTruthy();
});

it("keeps OCR drafts editable, requires explicit outcome and confirmation, then saves integer paise", async () => {
  const user = await start();
  await user.click(screen.getByRole("button", { name: "New Transaction" }));
  await user.upload(screen.getByLabelText("Choose screenshot"), new File(["synthetic"], "demo.png", { type: "image/png" }));
  expect(screen.getByAltText("Selected payment screenshot for review")).toBeTruthy();
  await user.click(screen.getByRole("button", { name: "Extract details" }));
  await user.click(await screen.findByRole("button", { name: "Use extracted fields" }));
  const save = screen.getByRole("button", { name: "Create demo transaction" }) as HTMLButtonElement;
  expect(save.disabled).toBe(true);
  expect((screen.getByLabelText("Simulation scenario") as HTMLSelectElement).value).toBe("");
  expect(workspace.transactions).toHaveLength(12);
  await user.clear(screen.getByLabelText("Amount (INR)"));
  await user.type(screen.getByLabelText("Amount (INR)"), "1250.25");
  await user.selectOptions(screen.getByLabelText("Simulation scenario"), "failed_with_debit");
  const confirm = screen.getByRole("checkbox");
  await user.click(confirm);
  expect(save.disabled).toBe(false);
  await user.type(screen.getByLabelText("Merchant"), " corrected");
  expect((confirm as HTMLInputElement).checked).toBe(false);
  expect(save.disabled).toBe(true);
  await user.click(confirm);
  await user.click(save);
  await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  const call = vi.mocked(fetch).mock.calls.find(([url, init]) => String(url).endsWith("/transactions") && init?.method === "POST")!;
  const body = JSON.parse(String(call[1]?.body));
  expect(body.amount_paise).toBe(125025);
  expect(body.scenario).toBe("failed_with_debit");
  expect(body.reported_time).toBe("14:32:00");
  expect(body.failure_context).toEqual({ failure_scenario: "unknown", domestic: null, customer_fault: null });
});

it("shows OCR engine errors without saving or replacing the manual draft", async () => {
  const user = await start();
  await user.click(screen.getByRole("button", { name: "New Transaction" }));
  await user.type(screen.getByLabelText("Merchant"), "Keep manual merchant");
  await user.upload(screen.getByLabelText("Choose screenshot"), new File(["broken"], "corrupt.png", { type: "image/png" }));
  vi.mocked(fetch).mockResolvedValueOnce(failure("Tesseract is unavailable.", 503));
  await user.click(screen.getByRole("button", { name: "Extract details" }));
  expect(await screen.findByRole("alert")).toBeTruthy();
  expect((screen.getByLabelText("Merchant") as HTMLInputElement).value).toBe("Keep manual merchant");
  expect(screen.queryByRole("button", { name: "Use extracted fields" })).toBeNull();
  expect(workspace.transactions).toHaveLength(12);
});

it("rejects oversized screenshot uploads before contacting OCR", async () => {
  const user = await start();
  await user.click(screen.getByRole("button", { name: "New Transaction" }));
  await user.upload(screen.getByLabelText("Choose screenshot"), new File([new Uint8Array(4 * 1024 * 1024 + 1)], "huge.png", { type: "image/png" }));
  expect(await screen.findByRole("alert")).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Extract details" })).toBeNull();
});
