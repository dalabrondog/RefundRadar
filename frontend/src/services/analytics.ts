import { api } from "../lib/api";
import type { Category, Metric, Period, PulseMetadata, Ranking, Summary, Trend } from "../models/analytics";
export function query(period: Period, state = "") { const q = new URLSearchParams({ year: String(period.year), quarter: String(period.quarter) }); if (state) q.set("state", state); return q; }
export const analytics = {
  metadata: (signal?: AbortSignal) => api.get<PulseMetadata>("/analytics/metadata", signal),
  async dashboard(period: Period, state: string, metric: Metric, signal?: AbortSignal) {
    const q = query(period, state).toString();
    const [summary, trends, categories, rankings] = await Promise.all([
      api.get<Summary>(`/analytics/summary?${q}`, signal), api.get<Trend[]>(`/analytics/trends?${q}`, signal),
      api.get<Category[]>(`/analytics/categories?${q}`, signal), api.get<Ranking[]>(`/analytics/${state ? "districts" : "states"}?${q}&metric=${metric}`, signal),
    ]);
    return { summary, trends, categories, rankings };
  },
  compare(period: Period, states: string[], metric: Metric, signal?: AbortSignal) { const q = query(period); states.forEach(s => q.append("states", s)); q.set("metric", metric); return api.get<{ period: Period; rows: Ranking[] }>(`/analytics/compare?${q}`, signal); },
};
export const metricLabels: Record<Metric, string> = { count: "Transactions", value_inr: "Transaction value", average_inr: "Average transaction value" };
const integer = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 0 });
export function money(value: string) {
  const [whole, fraction = ""] = value.split(".");
  const cents = BigInt((fraction + "00").slice(0, 2)) + (Number(fraction[2] ?? "0") >= 5 ? 1n : 0n);
  return `\u20b9${integer.format(BigInt(whole) + cents / 100n)}.${String(cents % 100n).padStart(2, "0")}`;
}
export function formatMetric(value: number | string | null, metric: Metric): string { return value === null ? "Not published" : metric === "count" ? integer.format(Number(value)) : money(String(value)); }
export function compact(value: number, metric: Metric) { const prefix = metric === "count" ? "" : "\u20b9"; const rounded = (n: number) => n.toLocaleString("en-IN", { minimumFractionDigits: 1, maximumFractionDigits: 1 }); return value >= 1e12 ? `${prefix}${rounded(value / 1e12)} lakh Cr` : value >= 1e7 ? `${prefix}${rounded(value / 1e7)} Cr` : value >= 1e5 ? `${prefix}${rounded(value / 1e5)} L` : `${prefix}${integer.format(value)}`; }
function csvCell(value: unknown) { let text = String(value ?? ""); if (/^\s*[=+@-]/.test(text) || /^[\t\r\n]/.test(text)) text = "'" + text; return '"' + text.replaceAll('"', '""') + '"'; }
export function csvText(rows: Ranking[], period: Period, state: string, metadata: PulseMetadata) {
  return [["scope", "year", "quarter", "level", "region_id", "region", "transaction_count", "value_INR", "average_INR", "revision", "source_url", "license", "license_url", "license_text_applies_to_all_rows"], ...rows.map((r, index) => [metadata.scope, period.year, period.quarter, state ? "district" : "state", r.id, r.name, r.count, r.value_inr, r.average_inr, metadata.revision, `https://github.com/PhonePe/pulse/blob/${metadata.revision}/${r.source_path}`, metadata.license, `https://github.com/PhonePe/pulse/blob/${metadata.revision}/LICENSE`, index === 0 ? metadata.license_text : ""])].map(row => row.map(csvCell).join(",")).join("\r\n");
}
