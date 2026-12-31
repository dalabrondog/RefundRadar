import { useCallback, useEffect, useState, type FormEvent } from "react";
import { api } from "../lib/api";
import { loadCheckout } from "../lib/razorpayCheckout";
import { Dialog } from "../components/UI";
import { inr, parsePaise } from "../utils/finance";
import type { CheckoutConfig, SandboxOrder, SandboxStatus } from "../models/sandbox";

export function Sandbox() {
  const [status, setStatus] = useState<SandboxStatus>();
  const [orders, setOrders] = useState<SandboxOrder[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [creating, setCreating] = useState(false);
  const [selected, setSelected] = useState<SandboxOrder>();
  const reload = useCallback(async () => {
    setLoading(true); setError("");
    try {
      const [nextStatus, nextOrders] = await Promise.all([api.get<SandboxStatus>("/sandbox/status"), api.get<SandboxOrder[]>("/sandbox/orders")]);
      setStatus(nextStatus); setOrders(nextOrders);
    } catch (e) { setError(e instanceof Error ? e.message : "Sandbox status unavailable."); }
    finally { setLoading(false); }
  }, []);
  useEffect(() => { void Promise.resolve().then(reload); }, [reload]);
  function update(order: SandboxOrder) { setOrders(previous => [order, ...previous.filter(o => o.id !== order.id)]); setSelected(order); }
  return <section className="panel sandbox-panel" aria-labelledby="sandbox-title">
    <div className="section-head"><div><h2 id="sandbox-title">Razorpay Sandbox</h2><p>TEST MODE only. No real money. Use official dummy test details in hosted checkout; never enter actual card information.</p></div><button className="primary" disabled={loading || !status?.enabled} onClick={() => setCreating(true)}>Create test order</button></div>
    <div className="sandbox-status" role="status">{loading ? "Checking sandbox…" : status?.message}<p className="note">These provider records are separate from internal simulation totals. Merchant refunds do not automatically qualify for RBI compensation.</p><button type="button" disabled={loading} onClick={() => void reload()}>Refresh sandbox</button></div>
    {error && <p className="field-error sandbox-status" role="alert">{error}</p>}
    {notice && <p role="status" className="inline-notice">{notice}</p>}
    {!loading && !orders.length && !error && <div className="sandbox-status"><h3>No sandbox orders</h3><p>{status?.enabled ? "Create a test order to open Razorpay’s hosted test checkout." : "Configure your own Test Mode credentials first. The internal simulator remains available."}</p></div>}
    {!!orders.length && <div className="table-scroll" role="region" aria-label="Sandbox orders, scroll horizontally on smaller screens" tabIndex={0}><table><thead><tr><th>Order</th><th>Source</th><th className="amount-column">Amount</th><th>Synchronization</th><th>Details</th></tr></thead><tbody>{orders.map(order => <tr key={order.id}><td><strong>{order.label}</strong><span className="payment-caption reference">{order.provider_order_id ?? order.receipt}</span></td><td>Razorpay Sandbox<span className="payment-caption">{order.evidence === "mocked_test_provider" ? "Mocked integration test" : "TEST MODE"}</span></td><td className="amount nowrap">{inr(order.amount_paise)}</td><td>{order.sync.replaceAll("_", " ")}</td><td><button type="button" aria-label={`View sandbox ${order.id}`} onClick={() => setSelected(order)}>View</button></td></tr>)}</tbody></table></div>}
    {creating && <CreateOrder close={() => setCreating(false)} saved={order => { setCreating(false); update(order); }} />}
    {selected && <OrderDetails order={selected} enabled={!!status?.enabled} update={update} close={() => { setSelected(undefined); setNotice("Sandbox records are retained in local storage. No real money moved."); }} />}
  </section>;
}

function CreateOrder({ close, saved }: { close: () => void; saved: (order: SandboxOrder) => void }) {
  const [amount, setAmount] = useState("");
  const [label, setLabel] = useState("Fictional sandbox payment");
  const [pending, setPending] = useState<{ operation_id: string; amount_paise: number; label: string }>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function submit(event: FormEvent) {
    event.preventDefault(); if (busy) return;
    const paise = parsePaise(amount);
    if (!pending && (paise === null || paise > 1000000 || label.trim().length < 2)) { setError("Enter INR 0.01–10,000.00 and a label of 2–80 characters."); return; }
    const request = pending ?? { operation_id: crypto.randomUUID(), amount_paise: paise!, label: label.trim() };
    setPending(request); setBusy(true); setError("");
    try { saved(await api.sandbox<SandboxOrder>("/orders", request)); }
    catch (e) { setError((e instanceof Error ? e.message : "Test order could not be confirmed.") + " Retry the same request; do not create a replacement order yet."); }
    finally { setBusy(false); }
  }
  return <Dialog title="Create a test order" close={close} closeDisabled={busy}><form onSubmit={submit}><p>No real money. Amounts are INR and limited to ₹10,000 for this prototype.</p><label>Fictional payment label<input value={label} maxLength={80} disabled={busy || !!pending} onChange={e => setLabel(e.target.value)} /></label><label>Test amount (INR)<input inputMode="decimal" value={amount} disabled={busy || !!pending} onChange={e => setAmount(e.target.value)} /></label>{error && <p className="field-error" role="alert">{error}</p>}<div className="dialog-actions"><button type="button" disabled={busy} onClick={close}>Cancel</button><button className="primary" disabled={busy}>{busy ? "Creating test order…" : pending ? "Retry same request" : "Create test order"}</button></div></form></Dialog>;
}

function OrderDetails({ order, enabled, update, close }: { order: SandboxOrder; enabled: boolean; update: (order: SandboxOrder) => void; close: () => void }) {
  const [busy, setBusy] = useState(false);
  const [checkoutActive, setCheckoutActive] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [amount, setAmount] = useState("");
  const [paymentId, setPaymentId] = useState(Object.keys(order.payments)[0] ?? "");
  const [pendingRefund, setPendingRefund] = useState<{ operation_id: string; payment_id: string; amount_paise: number }>();
  async function run(action: () => Promise<SandboxOrder>) {
    setBusy(true); setError(""); setMessage("");
    try { update(await action()); }
    catch (e) { setError(e instanceof Error ? e.message : "Provider state could not be confirmed. Synchronize before another action."); }
    finally { setBusy(false); }
  }
  async function checkout() {
    setBusy(true); setError(""); setMessage("");
    try {
      const config = await api.get<CheckoutConfig>(`/sandbox/orders/${order.id}/checkout`);
      if (!config.test_mode || !config.key_id.startsWith("rzp_test_")) throw new Error("Only Razorpay Test Mode is supported.");
      await loadCheckout();
      if (!window.Razorpay) throw new Error("Test checkout unavailable.");
      let completionStarted = false;
      const widget = new window.Razorpay({ key: config.key_id, amount: config.amount_paise, currency: "INR", order_id: config.order_id, name: "RefundRadar Test", description: "Fictional TEST MODE payment. No real money.", theme: { color: "#176B5B" }, retry: { enabled: false },
        handler: result => { completionStarted = true; widget.close?.(); setCheckoutActive(false); void run(async () => { const next = await api.sandbox<SandboxOrder>(`/orders/${order.id}/verify`, { razorpay_order_id: result.razorpay_order_id, razorpay_payment_id: result.razorpay_payment_id, razorpay_signature: result.razorpay_signature }); setMessage(Object.values(next.payments).some(p => p.status === "captured") ? "Test payment captured and verified by the backend." : "Provider state checked. No capture is confirmed yet."); return next; }); },
        modal: { ondismiss: () => { setCheckoutActive(false); if (!completionStarted) { setBusy(false); setMessage("Test checkout closed. Synchronize to check the provider result before another action."); } } },
      });
      widget.on("payment.failed", () => { completionStarted = true; widget.close?.(); setCheckoutActive(false); void run(async () => { const next = await api.sandbox<SandboxOrder>(`/orders/${order.id}/sync`); setMessage("Test payment failed. Provider state was checked; no success is assumed."); return next; }); });
      setCheckoutActive(true);
      widget.open();
    } catch (e) { setCheckoutActive(false); setBusy(false); setError(e instanceof Error ? e.message : "Test checkout unavailable."); }
  }
  async function refund(event: FormEvent) {
    event.preventDefault(); if (busy) return;
    const paise = parsePaise(amount);
    if (!pendingRefund && (!paymentId || paise === null || paise > 1000000)) { setError("Choose a captured payment and a valid INR refund amount."); return; }
    const request = pendingRefund ?? { operation_id: crypto.randomUUID(), payment_id: paymentId, amount_paise: paise! };
    setPendingRefund(request);
    await run(async () => { const next = await api.sandbox<SandboxOrder>(`/orders/${order.id}/refunds`, request); setPendingRefund(undefined); setAmount(""); return next; });
  }
  const payments = Object.values(order.payments);
  return <Dialog title="Sandbox payment details" wide close={close} closeDisabled={busy} suspended={checkoutActive}>
    <p><strong>Razorpay Sandbox · TEST MODE · no real money</strong></p>
    {order.evidence === "mocked_test_provider" && <p className="field-error">Mocked integration test. This is not a genuine Razorpay API result.</p>}
    <dl className="detail-grid"><div><dt>Order label</dt><dd>{order.label}</dd></div><div><dt>Test amount</dt><dd className="amount">{inr(order.amount_paise)}</dd></div><div><dt>Provider order</dt><dd className="reference">{order.provider_order_id ?? "Not confirmed"}</dd></div><div><dt>Operation receipt</dt><dd className="reference">{order.receipt}</dd></div><div><dt>Synchronization</dt><dd>{order.sync}</dd></div><div><dt>Last synchronization</dt><dd>{order.last_synced_at ? new Date(order.last_synced_at).toLocaleString("en-IN") : "Not synchronized"}</dd></div></dl>
    {order.error && <p className="field-error" role="status">{order.error}</p>}{error && <p className="field-error" role="alert">{error}</p>}{message && <p role="status">{message}</p>}
    <div className="sandbox-actions"><button type="button" disabled={busy || !enabled || order.sync !== "synchronized" || !order.provider_order_id || payments.length > 0} onClick={() => void checkout()}>Open test checkout</button><button type="button" disabled={busy || !enabled} onClick={() => void run(() => api.sandbox<SandboxOrder>(`/orders/${order.id}/sync`))}>{busy ? "Checking provider…" : "Synchronize provider state"}</button></div>
    <p className="note">Use official Razorpay dummy test details only. After a failed attempt, create a fresh order. An authorized payment is not a confirmed capture.</p>
    <h3>Payments</h3>{!payments.length && <p>No provider payment has been verified.</p>}
    <ul className="sandbox-history">{payments.map(p => <li key={p.id}><strong className="reference">{p.id}</strong><span>{p.status} · {inr(p.amount_paise)}</span><span>Refunded {inr(order.balances[p.id].refunded_paise)} · reserved {inr(order.balances[p.id].reserved_paise)} · refundable {inr(order.balances[p.id].refundable_paise)}</span></li>)}</ul>
    {payments.some(p => p.status === "captured") && <form onSubmit={refund} className="sandbox-refund"><h3>Normal test refund</h3><p className="note">Enter the remaining refundable amount for a full refund, or a smaller amount for a partial refund. Unknown outcomes keep their reservation.</p><div className="form-grid"><label>Captured payment<select value={paymentId} disabled={busy || !!pendingRefund} onChange={e => setPaymentId(e.target.value)}><option value="">Choose payment</option>{payments.filter(p => p.status === "captured").map(p => <option key={p.id}>{p.id}</option>)}</select></label><label>Test refund amount (INR)<input inputMode="decimal" value={amount} disabled={busy || !!pendingRefund} onChange={e => setAmount(e.target.value)} /></label></div><button className="primary" disabled={busy || !enabled || (order.sync !== "synchronized" && !pendingRefund)}>{pendingRefund ? "Recover same refund request" : "Request test refund"}</button></form>}
    <h3>Refund history</h3>{!Object.keys(order.refunds).length && <p>No test refund requests.</p>}<ul className="sandbox-history">{Object.values(order.refunds).map(r => <li key={r.id}><strong className="reference">{r.provider_id ?? r.receipt}</strong><span>{r.status} · {inr(r.amount_paise)}</span><span className="reference">Payment {r.payment_id}</span></li>)}</ul>
    <p className="note">{order.regulatory_note}</p>
    <h3>Provider and local event history</h3><ol className="sandbox-history">{order.events.map(e => <li key={e.id}><strong>{e.title}</strong><span>{e.origin.replaceAll("_", " ")} · {new Date(e.at).toLocaleString("en-IN")}</span></li>)}</ol>
  </Dialog>;
}
