import type { EvaluationResult } from "./regulatory";
export interface Passage {
  id: string; text: string; title: string; url: string; reference: string;
  section: string; effective_from: string; effective_to: string | null;
  verified_on: string; score: number;
}
export interface AssistantStatus {
  retrieval_ready: boolean; generation_enabled: boolean; key_configured: boolean;
  model: string; embedding_model: string; index_version: string | null; message: string;
}
export interface AssistantRequest {
  question: string; transaction_id?: string; kind: "explanation" | "complaint"; external_consent: boolean;
}
export interface AssistantAnswer {
  mode: "local" | "gemini" | "insufficient_evidence"; answer: string; passages: Passage[];
  generated: { text: string; passage_id: string; quote: string }[];
  assessment: EvaluationResult | null; complaint_draft: string | null;
  generation_error: string | null; external_used: boolean; model: string | null;
  elapsed_ms: number; effective_on: string; limitations: string[];
}
