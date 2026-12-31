export interface Period { year: number; quarter: number; id: string }
export interface Region { id: string; name: string }
export type Metric = "count" | "value_inr" | "average_inr";
export interface Metrics { count: number | null; value_inr: string | null; average_inr: string | null }
export interface Growth { count_percent: string | null; value_percent: string | null; average_percent: string | null }
export interface Summary { scope: "phonepe_public_aggregates"; period: Period; region: Region; metrics: Metrics; qoq: Growth; yoy: Growth; value_method: string }
export interface Trend extends Metrics { period: Period; available: boolean }
export interface Ranking extends Metrics { id: string; name: string; rank: number; source_path: string }
export interface Category { name: string; count: number | null; value_inr: string | null; share_percent: string | null; source_path: string }
export interface PulseMetadata { scope: "phonepe_public_aggregates"; source_url: string; data_url: string; revision: string; retrieved_at: string; license: string; license_text: string; processed_sha256: string; periods: Period[]; states: Region[]; source_files: number; aggregate_rows: number; category_rows: number; district_reconciliation_differences: number; district_value_differences_over_paise: number; district_value_max_difference_inr: string; missing_periods: string[]; warnings: string[]; methodology: string; units: string }
