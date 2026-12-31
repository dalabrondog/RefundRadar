import type { CheckoutResult } from "../models/sandbox";
export interface CheckoutOptions {
  key: string; amount: number; currency: string; order_id: string; name: string; description: string;
  handler: (result: CheckoutResult) => void; modal: { ondismiss: () => void }; theme: { color: string };
  retry?: { enabled: boolean };
}
export interface CheckoutInstance { open(): void; close?(): void; on(event: "payment.failed", callback: () => void): void }
declare global { interface Window { Razorpay?: new (options: CheckoutOptions) => CheckoutInstance } }
let pending: Promise<void> | undefined;
export function loadCheckout(): Promise<void> {
  if (window.Razorpay) return Promise.resolve();
  if (pending) return pending;
  pending = new Promise<void>((resolve, reject) => {
    const script = document.createElement("script");
    script.src = "https://checkout.razorpay.com/v1/checkout.js";
    script.async = true;
    const timeout = window.setTimeout(() => { script.remove(); pending = undefined; reject(new Error("Test checkout could not load. Check the network and retry.")); }, 10000);
    script.onload = () => { clearTimeout(timeout); if (window.Razorpay) resolve(); else { pending = undefined; reject(new Error("Test checkout is unavailable.")); } };
    script.onerror = () => { clearTimeout(timeout); script.remove(); pending = undefined; reject(new Error("Test checkout could not load. Check the network and retry.")); };
    document.head.appendChild(script);
  });
  return pending;
}
