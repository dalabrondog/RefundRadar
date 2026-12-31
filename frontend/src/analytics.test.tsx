import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { BrowserRouter } from "react-router-dom";
import { Analytics } from "./pages/Analytics";
import { analytics, csvText, money } from "./services/analytics";
import type { Period, PulseMetadata, Ranking } from "./models/analytics";
const periods = [{ year: 2025, quarter: 4, id: "2025-Q4" }, ...[1, 2, 3].map(quarter => ({ year: 2026, quarter, id: `2026-Q${quarter}` }))];
const metadata: PulseMetadata = { scope: "phonepe_public_aggregates", source_url: "https://github.com/PhonePe/pulse", data_url: "https://www.phonepe.com/pulse/data/", revision: "a".repeat(40), retrieved_at: "2026-12-27T00:00:00Z", license: "CDLA-Permissive-2.0", license_text: "Synthetic unit-test license fixture", processed_sha256: "b".repeat(64), periods, states: [{ id: "karnataka", name: "Karnataka" }, { id: "maharashtra", name: "Maharashtra" }], source_files: 1, aggregate_rows: 4, category_rows: 2, district_reconciliation_differences: 0, district_value_differences_over_paise: 0, district_value_max_difference_inr: "0", missing_periods: [], warnings: ["Synthetic interaction fixture, never production fallback"], methodology: "Unit-test fixture", units: "INR" };
function row(id: string, count: number): Ranking { return { id, name: id === "karnataka" ? "Karnataka" : "Maharashtra", rank: 1, count, value_inr: String(count * 10), average_inr: "10.00", source_path: "synthetic-fixture.json" }; }
function dashboard(p: Period, state: string) {
  const count = state ? 60 : p.quarter * 100;
  return { summary: { scope: "phonepe_public_aggregates" as const, period: p, region: { id: state || "india", name: state ? "Karnataka" : "India" }, metrics: { count, value_inr: String(count * 10), average_inr: "10.00" }, qoq: { count_percent: "5.00", value_percent: "2.00", average_percent: "-1.00" }, yoy: { count_percent: null, value_percent: null, average_percent: null }, value_method: "Unit-test aggregate" }, trends: periods.map(period => ({ period, available: true, count: period.quarter * 100, value_inr: String(period.quarter * 1000), average_inr: "10.00" })), categories: [{ name: "Retail", count, value_inr: null, share_percent: "100.00", source_path: "synthetic-fixture.json" }], rankings: state ? [{ ...row("karnataka:north", 60), name: "North District" }] : [row("karnataka", 180), row("maharashtra", 120)] };
}
beforeEach(() => {
  vi.spyOn(analytics, "metadata").mockResolvedValue(metadata);
  vi.spyOn(analytics, "dashboard").mockImplementation(async (p, s) => dashboard(p, s));
  vi.spyOn(analytics, "compare").mockImplementation(async p => ({ period: p, rows: [row("karnataka", 180), row("maharashtra", 120)] }));
  URL.createObjectURL = vi.fn(() => "blob:public-test-csv"); URL.revokeObjectURL = vi.fn();
  vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
});
afterEach(() => { cleanup(); vi.restoreAllMocks(); });
async function start() { const user = userEvent.setup(); render(<BrowserRouter><Analytics /></BrowserRouter>); await screen.findByRole("heading", { name: "Quarterly trend" }); await waitFor(() => expect((screen.getByRole("button", { name: "Export analytics CSV" }) as HTMLButtonElement).disabled).toBe(false)); return user; }

it("uses the actual period list and labels public scope separately", async () => {
  const user = await start();
  const quarter = screen.getByRole("combobox", { name: "Quarter" });
  expect(within(quarter).queryByRole("option", { name: "Q4" })).toBeNull();
  expect(screen.getByRole("link", { name: "Workspace Overview" })).toBeTruthy();
  expect(screen.getByText(/Category monetary values are not published/)).toBeTruthy();
  await user.selectOptions(screen.getByRole("combobox", { name: "Year" }), "2025");
  await waitFor(() => expect(analytics.dashboard).toHaveBeenLastCalledWith(periods[0], "", "count", expect.any(AbortSignal)));
});

it("changes region and metric consistently and displays district results", async () => {
  const user = await start();
  await user.selectOptions(screen.getByRole("combobox", { name: "State or union territory" }), "karnataka");
  await screen.findByRole("heading", { name: "District breakdown" });
  await user.selectOptions(screen.getByRole("combobox", { name: "Chart metric" }), "value_inr");
  await waitFor(() => expect(analytics.dashboard).toHaveBeenLastCalledWith(periods[3], "karnataka", "value_inr", expect.any(AbortSignal)));
  expect(await screen.findByRole("rowheader", { name: "North District" })).toBeTruthy();
});

it("supports focused chart tooltips, Escape and selecting a historical quarter", async () => {
  const user = await start();
  const point = within(screen.getByRole("region", { name: "Quarterly transaction trend" })).getByRole("button", { name: /^2026-Q1:/ });
  await user.hover(point); expect(screen.getByRole("tooltip").textContent).toContain("2026-Q1");
  await user.keyboard("{Escape}"); expect(screen.queryByRole("tooltip")).toBeNull();
  await user.click(point);
  await waitFor(() => expect(analytics.dashboard).toHaveBeenLastCalledWith(periods[1], "", "count", expect.any(AbortSignal)));
});

it("rejects duplicate comparison regions without silently merging them", async () => {
  const user = await start();
  await user.selectOptions(screen.getByRole("combobox", { name: "Second state" }), "karnataka");
  await screen.findByText("Choose two different states.");
  expect(vi.mocked(analytics.compare).mock.calls).toHaveLength(1);
});

it("sorts regional rows and exports filtered CSV with provenance and license", async () => {
  const user = await start();
  await user.click(screen.getByRole("button", { name: "Sort regions by Transactions" }));
  const table = within(screen.getByRole("region", { name: /Regional analytics table/ })).getByRole("table");
  expect(within(table).getAllByRole("row")[1].textContent).toContain("Maharashtra");
  await user.click(screen.getByRole("button", { name: "Export analytics CSV" }));
  await screen.findByText(/Exported 2 rows for India, 2026-Q3/);
  expect(URL.createObjectURL).toHaveBeenCalled();
  const csv = csvText([row("karnataka", 180)], periods[3], "", metadata);
  expect(csv).toContain("transaction_count"); expect(csv).toContain(metadata.revision); expect(csv).toContain(metadata.license_text);
});

it("shows retrieval errors with retry and does not fabricate fallback metrics", async () => {
  vi.mocked(analytics.metadata).mockRejectedValueOnce(new Error("Processed data unavailable"));
  const user = userEvent.setup(); render(<BrowserRouter><Analytics /></BrowserRouter>);
  await screen.findByText("Processed data unavailable");
  expect(screen.queryByRole("heading", { name: "Quarterly trend" })).toBeNull();
  await user.click(screen.getByRole("button", { name: "Try again" }));
  await screen.findByRole("heading", { name: "Quarterly trend" });
});

it("rounds decimal INR exactly and protects spreadsheet exports", () => {
  expect(money("12345678901234.999")).toBe("\u20b91,23,45,67,89,01,235.00");
  expect(money("0.004")).toBe("\u20b90.00");
  const malicious = { ...row("karnataka", 1), name: "=CMD()" };
  expect(csvText([malicious], periods[3], "", metadata)).toContain("'=CMD()");
  expect(csvText([{ ...malicious, name: "  =CMD()" }], periods[3], "", metadata)).toContain("'  =CMD()");
});

it("ignores an aborted older filter response", async () => {
  const user = await start();
  let finish: (v: ReturnType<typeof dashboard>) => void = () => {};
  vi.mocked(analytics.dashboard).mockImplementationOnce(() => new Promise(resolve => { finish = resolve; }));
  await user.selectOptions(screen.getByRole("combobox", { name: "Quarter" }), "1");
  await user.selectOptions(screen.getByRole("combobox", { name: "Quarter" }), "2");
  await waitFor(() => expect(analytics.dashboard).toHaveBeenLastCalledWith(periods[2], "", "count", expect.any(AbortSignal)));
  finish(dashboard(periods[1], ""));
  await waitFor(() => expect(screen.getByText(/sorted by transactions/).textContent).toContain("2026-Q2"));
});
