import type { FailureContext } from "./transaction";
export interface RuleSource {
  id: string;
  title: string;
  url: string;
  reference: string;
  published_on: string;
  effective_from: string;
  effective_to: string | null;
  verified_on: string;
  locators: string[];
  notes: string;
}
export interface RegulatoryRule {
  id: string;
  payment_methods: string[];
  failure_scenario: string;
  eligibility_conditions: Record<string, string | boolean>;
  deadline_calendar_days: number;
  compensation_rate_paise_per_day: number;
  effective_from: string;
  effective_to: string | null;
  source_id: string;
  official_source_url: string;
  circular_reference: string;
  locator: string;
  verified_on: string;
}
export interface EvaluationInput {
  payment_method: string;
  payment_status: "succeeded" | "failed" | "unknown";
  amount_paise: number;
  debited_paise: number;
  transaction_date?: string;
  transaction_at?: string;
  facts: FailureContext;
  as_of?: string;
  resolution_status: "unresolved" | "full_reversal" | "partial" | "unknown";
  resolved_at?: string;
}
export interface EvaluationResult {
  eligibility: "supported" | "ineligible" | "unsupported" | "manual_review";
  reason: string;
  rule: RegulatoryRule | null;
  source: RuleSource | null;
  transaction_date: string;
  as_of: string;
  timezone: string;
  reversal_deadline: string | null;
  resolved_date: string | null;
  overdue_calendar_days: number | null;
  estimated_compensation_paise: number | null;
  final_estimated_compensation_paise: number | null;
  principal_paise: number;
  accrual_stopped: boolean;
  explanation: string[];
  caveats: string[];
  catalog_version: string;
}
export interface ComplaintDraft {
  transaction_id: string;
  text: string;
  evaluation: EvaluationResult;
  generated_for_date: string;
  sent: false;
}
export interface EscalationInput {
  as_of?: string;
  complaint_received_on?: string;
  written_complaint_and_proof?: boolean | null;
  entity_covered?: boolean | null;
  response_period_checked?: boolean | null;
  applicable_response_days?: number;
  reply_received_on?: string;
  dissatisfied_with_reply?: boolean | null;
  last_communication_on?: string;
  parallel_adjudication?: boolean | null;
  other_maintainability_confirmed?: boolean | null;
  existing_ombudsman_complaint_on?: string;
}
export interface EscalationResult {
  status: string;
  as_of: string;
  response_deadline: string | null;
  filing_deadline: string | null;
  explanation: string[];
  source: RuleSource;
  guidance_url: string;
  automatic_eligibility_determination: false;
}
