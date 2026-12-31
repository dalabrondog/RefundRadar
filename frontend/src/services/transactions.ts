import { api } from "../lib/api";
import type {
  ApiTransaction,
  ApiWorkspace,
  WorkspaceSnapshot,
  Transaction,
  NewTransaction,
  TransactionQuery,
  TransactionPage,
  Refund,
  RefundStatus,
  Dispute,
  DisputeStatus,
} from "../models/transaction";
export function toTransaction(t: ApiTransaction): Transaction {
  return {
    source: t.source ?? "internal_simulation",
    reportedTime: t.reported_time,
    failureContext: t.failure_context ?? null,
    id: t.id,
    reference: t.reference,
    merchant: t.merchant,
    amountPaise: t.amount_paise,
    debitedPaise: t.debited_paise,
    method: t.method,
    date: t.date,
    status: t.display_status,
    paymentStatus: t.payment_status,
    expectedDate: t.expected_date ?? undefined,
    recoveredDate: t.refunds
      .filter((r) => r.completed_at)
      .at(-1)
      ?.completed_at?.slice(0, 10),
    disputeReference: t.disputes.at(-1)?.reference,
    events: t.events,
    refunds: t.refunds,
    disputes: t.disputes,
    recoveredPaise: t.recovered_paise,
    pendingPaise: t.pending_paise,
    refundablePaise: t.refundable_paise,
    overdue: t.overdue,
    requiresAttention: t.requires_attention,
  };
}
function toSnapshot(snapshot: ApiWorkspace): WorkspaceSnapshot {
  return {
    ...snapshot,
    transactions: snapshot.transactions.map(toTransaction),
    dashboard: {
      ...snapshot.dashboard,
      upcoming_deadlines:
        snapshot.dashboard.upcoming_deadlines.map(toTransaction),
      overdue_cases: snapshot.dashboard.overdue_cases.map(toTransaction),
      attention: snapshot.dashboard.attention.map(toTransaction),
      recent_transactions:
        snapshot.dashboard.recent_transactions.map(toTransaction),
    },
  };
}
export function queryString(query: TransactionQuery): string {
  const params = new URLSearchParams();
  Object.entries(query).forEach(([key, value]) => {
    if (value !== undefined && value !== "") params.set(key, String(value));
  });
  return params.toString();
}
export const transactionService = {
  async snapshot(signal?: AbortSignal) {
    return toSnapshot(await api.get<ApiWorkspace>("/workspace", signal));
  },
  async list(
    query: TransactionQuery = {},
    signal?: AbortSignal,
  ): Promise<TransactionPage> {
    const page = await api.get<{
      items: ApiTransaction[];
      total: number;
      page: number;
      page_size: number;
    }>(`/transactions?${queryString(query)}`, signal);
    return { ...page, items: page.items.map(toTransaction) };
  },
  async get(id: string, signal?: AbortSignal) {
    return toTransaction(
      await api.get<ApiTransaction>(`/transactions/${id}`, signal),
    );
  },
  async create(input: NewTransaction) {
    return toTransaction(
      await api.post<ApiTransaction>("/transactions", {
        operation_id: input.operationId,
        reference: input.reference,
        merchant: input.merchant,
        amount_paise: input.amountPaise,
        method: input.method,
        scenario: input.scenario,
        date: input.date,
        ...(input.reportedTime ? { reported_time: input.reportedTime } : {}),
        ...(input.failureContext
          ? { failure_context: input.failureContext }
          : {}),
      }),
    );
  },
  async createRefund(id: string, amountPaise: number, operationId: string) {
    return api.post<Refund>(`/transactions/${id}/refunds`, {
      amount_paise: amountPaise,
      operation_id: operationId,
    });
  },
  async transitionRefund(
    id: string,
    status: RefundStatus,
    operationId: string,
  ) {
    return api.post<Refund>(`/refunds/${id}/transitions`, {
      status,
      operation_id: operationId,
    });
  },
  async createDispute(id: string, reason: string, operationId: string) {
    return api.post<Dispute>(`/transactions/${id}/disputes`, {
      reason,
      operation_id: operationId,
    });
  },
  async transitionDispute(
    id: string,
    status: DisputeStatus,
    operationId: string,
  ) {
    return api.post<Dispute>(`/disputes/${id}/transitions`, {
      status,
      operation_id: operationId,
    });
  },
  async reset(operationId: string) {
    return toSnapshot(
      await api.post<ApiWorkspace>("/demo/reset", {
        operation_id: operationId,
      }),
    );
  },
  async exportCsv(query: TransactionQuery = {}) {
    const contents = await api.text(
      `/transactions/export.csv?${queryString(query)}`,
    );
    const url = URL.createObjectURL(
      new Blob([contents], { type: "text/csv;charset=utf-8" }),
    );
    const link = document.createElement("a");
    link.href = url;
    link.download = "refundradar-demo-transactions.csv";
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  },
};
