export const methods = [
  "UPI P2P",
  "UPI Merchant",
  "Debit card",
  "Credit card",
  "ATM",
  "Card transfer",
] as const;
export const statuses = [
  "Pending",
  "Recovered",
  "Partial",
  "Failed",
  "Completed",
] as const;
export const scenarios = {
  successful_payment: "Successful payment",
  failed_without_debit: "Failed payment without account debit",
  failed_with_debit: "Failed payment with account debit",
  refund_pending: "Refund pending",
  refund_completed: "Refund completed",
  partial_refund: "Partial refund",
} as const;
export type Method = (typeof methods)[number];
export type Status = (typeof statuses)[number];
export type Scenario = keyof typeof scenarios;
export type RefundStatus = "pending" | "processing" | "completed" | "failed";
export type DisputeStatus = "open" | "under_review" | "resolved" | "rejected";
export interface FailureContext {
  failure_scenario:
    | "beneficiary_not_credited"
    | "merchant_confirmation_missing"
    | "cash_not_dispensed"
    | "ordinary_merchant_refund"
    | "unknown";
  domestic: boolean | null;
  customer_fault: boolean | null;
}
export interface Refund {
  id: string;
  reference: string;
  transaction_id: string;
  amount_paise: number;
  status: RefundStatus;
  expected_date: string;
  created_at: string;
  updated_at: string;
  completed_at: string | null;
}
export interface Dispute {
  id: string;
  reference: string;
  transaction_id: string;
  reason: string;
  status: DisputeStatus;
  created_at: string;
  updated_at: string;
}
export interface TransactionEvent {
  id: string;
  transaction_id: string;
  entity_id: string;
  entity_type: "transaction" | "refund" | "dispute";
  timestamp: string;
  title: string;
  description: string;
  from_status: string | null;
  to_status: string;
}
export interface ApiTransaction {
  source?: "internal_simulation";
  reported_time?: string | null;
  failure_context?: FailureContext | null;
  id: string;
  reference: string;
  merchant: string;
  amount_paise: number;
  debited_paise: number;
  method: Method;
  payment_status: "succeeded" | "failed";
  scenario: Scenario;
  date: string;
  created_at: string;
  updated_at: string;
  currency: "INR";
  refunds: Refund[];
  disputes: Dispute[];
  events: TransactionEvent[];
  recovered_paise: number;
  pending_paise: number;
  refundable_paise: number;
  overdue: boolean;
  requires_attention: boolean;
  display_status: Status;
  expected_date: string | null;
}
// UI names only; every amount remains integer paise and every status summary comes from the API.
export interface Transaction {
  source?: "internal_simulation";
  reportedTime?: string | null;
  failureContext?: FailureContext | null;
  id: string;
  reference: string;
  merchant: string;
  amountPaise: number;
  debitedPaise: number;
  method: Method;
  date: string;
  status: Status;
  paymentStatus: "succeeded" | "failed";
  expectedDate?: string;
  recoveredDate?: string;
  disputeReference?: string;
  events: TransactionEvent[];
  refunds: Refund[];
  disputes: Dispute[];
  recoveredPaise: number;
  pendingPaise: number;
  refundablePaise: number;
  overdue: boolean;
  requiresAttention: boolean;
}
export interface NewTransaction {
  reportedTime?: string;
  failureContext?: FailureContext;
  operationId: string;
  reference: string;
  merchant: string;
  amountPaise: number;
  method: Method;
  date: string;
  scenario: Scenario;
}
export interface ApiDashboard {
  demo_date: string;
  demo_timestamp: string;
  pending_paise: number;
  recovered_paise: number;
  pending_count: number;
  open_disputes: number;
  overdue_count: number;
  transaction_count: number;
  upcoming_deadlines: ApiTransaction[];
  overdue_cases: ApiTransaction[];
  attention: ApiTransaction[];
  refund_activity: { label: string; recovered_paise: number }[];
  recent_transactions: ApiTransaction[];
  recent_activity: {
    event: TransactionEvent;
    transaction_id: string;
    merchant: string;
    amount_paise: number;
  }[];
}
export interface ApiWorkspace {
  revision: number;
  transactions: ApiTransaction[];
  refunds: Refund[];
  disputes: Dispute[];
  dashboard: ApiDashboard;
}
export interface Dashboard extends Omit<
  ApiDashboard,
  "upcoming_deadlines" | "overdue_cases" | "attention" | "recent_transactions"
> {
  upcoming_deadlines: Transaction[];
  overdue_cases: Transaction[];
  attention: Transaction[];
  recent_transactions: Transaction[];
}
export interface WorkspaceSnapshot {
  revision: number;
  transactions: Transaction[];
  refunds: Refund[];
  disputes: Dispute[];
  dashboard: Dashboard;
}
export interface TransactionQuery {
  search?: string;
  status?: string;
  method?: string;
  date_from?: string;
  date_to?: string;
  attention?: boolean;
  sort?: string;
  order?: "asc" | "desc";
  page?: number;
  page_size?: number;
}
export interface TransactionPage {
  items: Transaction[];
  total: number;
  page: number;
  page_size: number;
}
