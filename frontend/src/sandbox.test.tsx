import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Sandbox } from "./pages/Sandbox";
import { api } from "./lib/api";
import type { SandboxOrder, SandboxStatus } from "./models/sandbox";
import type { CheckoutOptions } from "./lib/razorpayCheckout";
const keyId = "rzp_test_Dummy00001";
let enabled = true;
let rows: SandboxOrder[];
let options: CheckoutOptions | undefined;
const opened = vi.fn();
function order(): SandboxOrder {
  return { id: "local-order-test", source: "razorpay_sandbox", test_mode: true, evidence: "mocked_test_provider", label: "Fictional test order", amount_paise: 10000, currency: "INR", receipt: "rr_synthetic_test_receipt", provider_order_id: "order_Fake1", created_at: "2026-12-27T10:00:00Z", last_synced_at: "2026-12-27T10:00:00Z", sync: "synchronized", error: null, payments: {}, refunds: {}, balances: {}, events: [], regulatory_note: "Merchant refunds do not automatically qualify for RBI compensation." };
}
function captured(): SandboxOrder {
  const o = order();
  o.payments.pay_Fake1 = { id: "pay_Fake1", amount_paise: 10000, status: "captured", refunded_paise: 0 };
  o.balances.pay_Fake1 = { refunded_paise: 0, reserved_paise: 0, refundable_paise: 10000 };
  return o;
}
beforeEach(() => {
  enabled = true; rows = []; options = undefined; opened.mockClear();
  HTMLDialogElement.prototype.showModal = function () { this.setAttribute("open", ""); };
  HTMLDialogElement.prototype.close = function () { this.removeAttribute("open"); };
  window.Razorpay = class { constructor(value: CheckoutOptions) { options = value; } open() { opened(); } on() {} };
  vi.spyOn(api, "get").mockImplementation(async path => {
    if (path === "/sandbox/status") return { enabled, credentials_configured: enabled, test_mode_only: true, message: enabled ? "TEST MODE only. No real money." : "Not configured. Internal simulation remains available." } as SandboxStatus;
    if (path === "/sandbox/orders") return rows;
    if (path.endsWith("/checkout")) return { key_id: keyId, order_id: "order_Fake1", amount_paise: 10000, currency: "INR", test_mode: true, evidence: "mocked_test_provider" };
    throw new Error("Unexpected controlled-test GET");
  });
  vi.spyOn(api, "sandbox").mockResolvedValue(order());
});
afterEach(() => { cleanup(); vi.restoreAllMocks(); delete window.Razorpay; });
async function start() { const user = userEvent.setup(); render(<Sandbox />); await screen.findByText(enabled ? "TEST MODE only. No real money." : "Not configured. Internal simulation remains available."); return user; }
async function create(user: ReturnType<typeof userEvent.setup>) {
  await user.click(screen.getByRole("button", { name: "Create test order" }));
  await user.type(screen.getByLabelText("Test amount (INR)"), "100");
  await user.click(within(screen.getByRole("dialog")).getByRole("button", { name: "Create test order" }));
  await screen.findByText("Sandbox payment details");
}

it("keeps checkout disabled without credentials and never fabricates a provider order", async () => {
  enabled = false;
  await start();
  expect((screen.getByRole("button", { name: "Create test order" }) as HTMLButtonElement).disabled).toBe(true);
  expect(screen.getByText("No sandbox orders")).toBeTruthy();
  expect(api.sandbox).not.toHaveBeenCalled(); expect(opened).not.toHaveBeenCalled();
});

it("creates a strict-paise test order and unmistakably labels mocked integration evidence", async () => {
  const user = await start(); await create(user);
  expect(api.sandbox).toHaveBeenCalledWith("/orders", expect.objectContaining({ amount_paise: 10000, operation_id: expect.any(String) }));
  expect(screen.getByText("Mocked integration test. This is not a genuine Razorpay API result.")).toBeTruthy();
  expect(within(screen.getByRole("dialog")).getByText("order_Fake1")).toBeTruthy();
  expect(opened).not.toHaveBeenCalled();
});

it("reuses the exact order request after a network failure", async () => {
  vi.mocked(api.sandbox).mockRejectedValueOnce(new Error("Outcome unavailable"));
  const user = await start();
  await user.click(screen.getByRole("button", { name: "Create test order" }));
  await user.type(screen.getByLabelText("Test amount (INR)"), "100");
  await user.click(within(screen.getByRole("dialog")).getByRole("button", { name: "Create test order" }));
  await screen.findByRole("alert");
  expect((screen.getByLabelText("Test amount (INR)") as HTMLInputElement).disabled).toBe(true);
  await user.click(screen.getByRole("button", { name: "Retry same request" }));
  await screen.findByText("Sandbox payment details");
  expect(vi.mocked(api.sandbox).mock.calls[0][1]).toEqual(vi.mocked(api.sandbox).mock.calls[1][1]);
});

it("does not trust a successful checkout callback until server verification succeeds", async () => {
  rows = [order()];
  const user = await start();
  await user.click(screen.getByRole("button", { name: "View sandbox local-order-test" }));
  await user.click(screen.getByRole("button", { name: "Open test checkout" }));
  expect(opened).toHaveBeenCalledOnce(); expect(options?.key).toBe(keyId);
  vi.mocked(api.sandbox).mockRejectedValueOnce(new Error("Checkout signature invalid"));
  options!.handler({ razorpay_order_id: "order_Fake1", razorpay_payment_id: "pay_Fake1", razorpay_signature: "0".repeat(64) });
  await screen.findByRole("alert");
  expect(screen.getByText("No provider payment has been verified.")).toBeTruthy();
  expect(screen.queryByText("Test payment captured and verified by the backend.")).toBeNull();
});

it("hands the native dialog to hosted checkout and restores it on dismissal", async () => {
  rows = [order()];
  const user = await start();
  await user.click(screen.getByRole("button", { name: "View sandbox local-order-test" }));
  await user.click(screen.getByRole("button", { name: "Open test checkout" }));
  expect(screen.queryByRole("dialog")).toBeNull();
  expect(options?.retry?.enabled).toBe(false);
  options!.modal.ondismiss();
  await screen.findByRole("dialog");
  expect(screen.getByText("Test checkout closed. Synchronize to check the provider result before another action.")).toBeTruthy();
  expect(api.sandbox).not.toHaveBeenCalled();
});

it("retains uncertain outcomes and synchronizes using reads before another checkout", async () => {
  rows = [{ ...order(), provider_order_id: null, sync: "uncertain", error: "Outcome uncertain. Synchronize first." }];
  const user = await start();
  await user.click(screen.getByRole("button", { name: "View sandbox local-order-test" }));
  expect((screen.getByRole("button", { name: "Open test checkout" }) as HTMLButtonElement).disabled).toBe(true);
  await user.click(screen.getByRole("button", { name: "Synchronize provider state" }));
  await waitFor(() => expect((screen.getByRole("button", { name: "Open test checkout" }) as HTMLButtonElement).disabled).toBe(false));
  expect(api.sandbox).toHaveBeenCalledWith("/orders/local-order-test/sync");
});

it("submits a partial refund and displays backend-owned remaining balance", async () => {
  rows = [captured()];
  const next = captured();
  next.refunds.refund1 = { id: "refund1", payment_id: "pay_Fake1", provider_id: "rfnd_Fake1", receipt: "rr_refund", amount_paise: 2500, status: "processed" };
  next.balances.pay_Fake1 = { refunded_paise: 2500, reserved_paise: 0, refundable_paise: 7500 };
  vi.mocked(api.sandbox).mockResolvedValue(next);
  const user = await start();
  await user.click(screen.getByRole("button", { name: "View sandbox local-order-test" }));
  await user.type(screen.getByLabelText("Test refund amount (INR)"), "25");
  await user.click(screen.getByRole("button", { name: "Request test refund" }));
  expect(await screen.findByText("rfnd_Fake1")).toBeTruthy();
  expect(screen.getByText(/refundable ₹75.00/)).toBeTruthy();
  expect(api.sandbox).toHaveBeenCalledWith("/orders/local-order-test/refunds", expect.objectContaining({ amount_paise: 2500, payment_id: "pay_Fake1", operation_id: expect.any(String) }));
});
