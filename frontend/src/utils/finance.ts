import type { Transaction } from "../models/transaction";
const integerFormat = new Intl.NumberFormat("en-IN", {
  maximumFractionDigits: 0,
});
// Money stays integer paise. Build decimal display without floating-point arithmetic.
export const inr = (paise: number) => {
  const value = BigInt(paise);
  return `\u20b9${integerFormat.format(value / 100n)}.${String(value % 100n).padStart(2, "0")}`;
};
export function parsePaise(text: string): number | null {
  if (!/^\d+(\.\d{1,2})?$/.test(text)) return null;
  const [whole, fraction = ""] = text.split(".");
  const value = BigInt(whole) * 100n + BigInt(fraction.padEnd(2, "0"));
  return value > 0n && value <= 1000000000n ? Number(value) : null;
}
export const dateLabel = (value: string) =>
  new Intl.DateTimeFormat("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  }).format(new Date(`${value.slice(0, 10)}T12:00:00`));
export const overdue = (t: Transaction) => t.overdue;
export const needsAttention = (t: Transaction) => t.requiresAttention;
