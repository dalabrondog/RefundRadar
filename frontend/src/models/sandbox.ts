export interface SandboxStatus { enabled: boolean; credentials_configured: boolean; test_mode_only: true; message: string }
export interface SandboxPayment { id: string; amount_paise: number; status: "created" | "authorized" | "captured" | "failed"; refunded_paise: number }
export interface SandboxRefund { id: string; payment_id: string; provider_id: string | null; receipt: string; amount_paise: number; status: "reserved" | "pending" | "processed" | "failed" | "uncertain" }
export interface SandboxOrder {
  id: string; source: "razorpay_sandbox"; test_mode: true; evidence: "razorpay_test_api" | "mocked_test_provider";
  label: string; amount_paise: number; currency: "INR"; receipt: string; provider_order_id: string | null;
  created_at: string; last_synced_at: string | null; sync: "dispatching" | "synchronized" | "uncertain" | "rejected" | "needs_sync"; error: string | null;
  payments: Record<string, SandboxPayment>; refunds: Record<string, SandboxRefund>;
  balances: Record<string, { refunded_paise: number; reserved_paise: number; refundable_paise: number }>;
  events: { id: string; at: string; title: string; origin: string }[]; regulatory_note: string;
}
export interface CheckoutConfig { key_id: string; order_id: string; amount_paise: number; currency: "INR"; test_mode: true; evidence: string }
export interface CheckoutResult { razorpay_order_id: string; razorpay_payment_id: string; razorpay_signature: string }
