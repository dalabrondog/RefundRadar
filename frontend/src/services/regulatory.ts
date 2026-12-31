import { api } from "../lib/api";
import type {
  EvaluationInput,
  EvaluationResult,
  ComplaintDraft,
  EscalationInput,
  EscalationResult,
  RuleSource,
  RegulatoryRule,
} from "../models/regulatory";
export const regulatoryService = {
  evaluateTransaction: (id: string, asOf: string, signal?: AbortSignal) =>
    api.get<EvaluationResult>(
      `/regulatory/transactions/${id}/evaluation?as_of=${asOf}`,
      signal,
    ),
  calculate: (input: EvaluationInput) =>
    api.post<EvaluationResult>("/regulatory/compensation", input),
  draft: (id: string, asOf: string) =>
    api.post<ComplaintDraft>(`/regulatory/transactions/${id}/complaint-draft`, {
      as_of: asOf,
    }),
  escalation: (input: EscalationInput) =>
    api.post<EscalationResult>("/regulatory/escalation", input),
  sources: (signal?: AbortSignal) =>
    api.get<RuleSource[]>("/regulatory/sources", signal),
  rules: (signal?: AbortSignal) =>
    api.get<RegulatoryRule[]>("/regulatory/rules", signal),
};
