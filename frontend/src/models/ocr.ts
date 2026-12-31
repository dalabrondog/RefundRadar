export interface OCRField {
  value: string | number | null;
  state: "present" | "missing" | "ambiguous" | "low_confidence";
  confidence: number | null;
  candidates: (string | number)[];
  note: string;
}
export interface OCRResult {
  fields: Record<"amount_paise" | "currency" | "reference" | "method" | "merchant" | "date" | "time" | "payment_status", OCRField>;
  text: string;
  mean_confidence: number;
  duration_ms: number;
  selected_strategy: string;
  warnings: string[];
  requires_review: true;
  persisted: false;
}
