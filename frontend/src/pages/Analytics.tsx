import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../lib/api";
import { analytics, csvText, formatMetric, metricLabels } from "../services/analytics";
import type { Metric, Period, PulseMetadata, Ranking } from "../models/analytics";
import { AnalyticsChart, AnalyticsTooltipProvider } from "../components/AnalyticsChart";
import { ErrorBox } from "../components/UI";
type Dashboard = Awaited<ReturnType<typeof analytics.dashboard>>;
const metrics: Metric[] = ["count", "value_inr", "average_inr"];
function percentage(value: string | null) { return value === null ? "Not comparable" : `${Number(value) > 0 ? "+" : ""}${value}%`; }
function decimalCompare(a: number | string, b: number | string) {
  const [aw, af = ""] = String(a).split("."); const [bw, bf = ""] = String(b).split(".");
  return aw.length - bw.length || aw.localeCompare(bw) || af.padEnd(Math.max(af.length, bf.length), "0").localeCompare(bf.padEnd(Math.max(af.length, bf.length), "0"));
}
export function Analytics() {
  const [metadata, setMetadata] = useState<PulseMetadata>();
  const [period, setPeriod] = useState<Period>();
  const [state, setState] = useState("");
  const [metric, setMetric] = useState<Metric>("count");
  const [data, setData] = useState<Dashboard>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(true);
  const [refresh, setRefresh] = useState(0);
  const [range, setRange] = useState("12");
  const [compareA, setCompareA] = useState("karnataka");
  const [compareB, setCompareB] = useState("maharashtra");
  const [comparison, setComparison] = useState<Ranking[]>([]);
  const [compareError, setCompareError] = useState("");
  const [compareBusy, setCompareBusy] = useState(false);
  const [sort, setSort] = useState<Metric | "name">("count");
  const [descending, setDescending] = useState(true);
  const [page, setPage] = useState(1);
  const [exportNotice, setExportNotice] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    analytics.metadata(controller.signal).then(meta => { if (!controller.signal.aborted) { setMetadata(meta); setPeriod(p => p ?? meta.periods.at(-1)); } }).catch(e => { if (!controller.signal.aborted) { setError(e instanceof Error ? e.message : "Dataset unavailable."); setBusy(false); } });
    return () => controller.abort();
  }, [refresh]);
  useEffect(() => {
    if (!period) return;
    const controller = new AbortController();
    void Promise.resolve().then(() => { if (!controller.signal.aborted) { setBusy(true); setError(""); } });
    analytics.dashboard(period, state, metric, controller.signal).then(next => { if (!controller.signal.aborted) setData(next); }).catch(e => { if (!controller.signal.aborted) setError(e instanceof Error ? e.message : "Analytics unavailable."); }).finally(() => { if (!controller.signal.aborted) setBusy(false); });
    return () => controller.abort();
  }, [period, state, metric, refresh]);
  useEffect(() => {
    if (!period) return;
    const controller = new AbortController();
    void Promise.resolve().then(() => { if (!controller.signal.aborted) { setCompareBusy(true); setCompareError(""); setComparison([]); } });
    if (compareA === compareB) { void Promise.resolve().then(() => { setCompareError("Choose two different states."); setCompareBusy(false); }); return () => controller.abort(); }
    analytics.compare(period, [compareA, compareB], metric, controller.signal).then(r => { if (!controller.signal.aborted) setComparison(r.rows); }).catch(e => { if (!controller.signal.aborted) setCompareError(e instanceof Error ? e.message : "Comparison unavailable."); }).finally(() => { if (!controller.signal.aborted) setCompareBusy(false); });
    return () => controller.abort();
  }, [period, compareA, compareB, metric, refresh]);
  function choosePeriod(next: Period) { setPeriod(next); setPage(1); setExportNotice(""); }
  const rows = [...(data?.rankings ?? [])].sort((a, b) => {
    if (sort === "name") return (descending ? -1 : 1) * a.name.localeCompare(b.name);
    if (a[sort] === null) return b[sort] === null ? 0 : 1;
    if (b[sort] === null) return -1;
    return (descending ? -1 : 1) * decimalCompare(a[sort]!, b[sort]!);
  });
  function changeSort(key: Metric | "name") { setDescending(sort === key ? !descending : key !== "name"); setSort(key); setPage(1); }
  function exportCSV() {
    if (!data || !metadata || busy || error) return;
    const text = csvText(rows, data.summary.period, data.summary.region.id === "india" ? "" : data.summary.region.id, metadata);
    const url = URL.createObjectURL(new Blob(["\ufeff", text], { type: "text/csv;charset=utf-8" }));
    const link = document.createElement("a"); link.href = url; link.download = `phonepe-${data.summary.period.id}-${data.summary.region.id}.csv`; link.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
    setExportNotice(`Exported ${rows.length} rows for ${data.summary.region.name}, ${data.summary.period.id}. Values are INR; source revision is included.`);
  }
  const selectedTrends = range === "all" ? data?.trends ?? [] : (data?.trends ?? []).slice(-Number(range));
  return <AnalyticsTooltipProvider><div className="analytics-page">
    <section className="panel analytics-intro"><h2>PhonePe Pulse</h2><p>Published PhonePe aggregate statistics. These figures describe PhonePe activity, not the entire Indian payments market.</p><p className="note">Synthetic refunds and disputes remain in <Link to="/">Workspace Overview</Link>; provider test activity stays in <Link to="/sandbox">Payment Sandbox</Link>. Public totals do not establish refund rates, payment failures or compensation.</p></section>
    {error && <ErrorBox message={error} retry={() => setRefresh(v => v + 1)} />}
    {metadata && period && <section className="panel analytics-filters" aria-label="Analytics filters"><label>Year<select value={period.year} onChange={e => { const available = metadata.periods.filter(p => p.year === Number(e.target.value)); choosePeriod(available.find(p => p.quarter === period.quarter) ?? available.at(-1)!); }}>{[...new Set(metadata.periods.map(p => p.year))].reverse().map(y => <option key={y}>{y}</option>)}</select></label><label>Quarter<select value={period.quarter} onChange={e => choosePeriod(metadata.periods.find(p => p.year === period.year && p.quarter === Number(e.target.value))!)}>{metadata.periods.filter(p => p.year === period.year).map(p => <option key={p.id} value={p.quarter}>Q{p.quarter}</option>)}</select></label><label>State or union territory<select value={state} onChange={e => { setState(e.target.value); setPage(1); setExportNotice(""); }}><option value="">India · all states/UTs</option>{metadata.states.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}</select></label><label>Chart metric<select value={metric} onChange={e => { const m = e.target.value as Metric; setMetric(m); setSort(m); setDescending(true); setPage(1); }}>{metrics.map(m => <option key={m} value={m}>{metricLabels[m]}</option>)}</select></label></section>}
    {busy && <p role="status" className="inline-notice">{data ? `Updating selection. Previous figures below are for ${data.summary.region.name}, ${data.summary.period.id}.` : "Loading the local PhonePe dataset…"}</p>}
    {data && !error && <div aria-busy={busy} className={busy ? "analytics-updating" : undefined}>
      <div className="analytics-context"><h2>{data.summary.region.name} <span>· {data.summary.period.id}</span></h2><p>{data.summary.value_method}. All monetary values are INR.</p></div>
      <dl className="analytics-metrics">{metrics.map(m => { const key = `${m === "count" ? "count" : m === "value_inr" ? "value" : "average"}_percent` as keyof typeof data.summary.qoq; return <div key={m}><dt>{metricLabels[m]}</dt><dd className="amount">{formatMetric(data.summary.metrics[m], m)}</dd><dd className="metric-change">QoQ {percentage(data.summary.qoq[key])}<br />YoY {percentage(data.summary.yoy[key])}</dd></div>; })}</dl>
      <section className="panel analytics-section"><div className="section-head"><div><h2>Quarterly trend</h2><p>{metricLabels[metric]} · {data.summary.region.name} · through {data.summary.period.id}</p></div><label>History range<select value={range} onChange={e => setRange(e.target.value)}><option value="8">8 quarters</option><option value="12">12 quarters</option><option value="all">All available</option></select></label></div><AnalyticsChart label="Quarterly transaction trend" items={selectedTrends.map(t => ({ id: t.period.id, label: t.period.id, value: t[metric] }))} metric={metric} disabled={busy} select={id => { const p = metadata?.periods.find(p => p.id === id); if (p) choosePeriod(p); }} /><details className="analytics-details"><summary>Quarterly data table and growth context</summary><p>QoQ compares the preceding calendar quarter; YoY compares the same quarter one year earlier. Missing periods and zero baselines are not comparable.</p><div className="table-scroll" role="region" aria-label="Quarterly trend data" tabIndex={0}><table><thead><tr><th>Quarter</th>{metrics.map(m => <th key={m} className="amount-column">{metricLabels[m]}{m !== "count" ? " (INR)" : ""}</th>)}</tr></thead><tbody>{data.trends.map(t => <tr key={t.period.id}><th scope="row">{t.period.id}</th>{metrics.map(m => <td key={m} className="amount">{formatMetric(t[m], m)}</td>)}</tr>)}</tbody></table></div></details></section>
      <div className="analytics-columns"><section className="panel analytics-section"><div className="section-head"><div><h2>Payment categories</h2><p>Transaction count · {data.summary.region.name}, {data.summary.period.id}</p></div></div><AnalyticsChart label="Payment category transaction counts" items={data.categories.map(c => ({ id: c.name, label: c.name, value: c.count }))} metric="count" horizontal disabled={busy} /><div className="analytics-body"><table><thead><tr><th>Source category</th><th className="amount-column">Transactions</th><th className="amount-column">Share</th></tr></thead><tbody>{data.categories.map(c => <tr key={c.name}><th scope="row">{c.name}</th><td className="amount">{formatMetric(c.count, "count")}</td><td className="amount">{c.share_percent === null ? "Not published" : `${c.share_percent}%`}</td></tr>)}</tbody></table><p className="note">Category monetary values are not published in this release. Labels are retained from the source; amounts are not inferred from category counts.</p></div></section>
      <section className="panel analytics-section"><div className="section-head"><div><h2>Compare states</h2><p>{metricLabels[metric]} · {data.summary.period.id} · national benchmark, independent of state filter</p></div></div><div className="analytics-compare-controls">{[["First state", compareA, setCompareA], ["Second state", compareB, setCompareB]].map(([label, value, change]) => <label key={String(label)}>{String(label)}<select value={String(value)} onChange={e => (change as (v: string) => void)(e.target.value)}>{metadata?.states.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}</select></label>)}</div>{compareBusy ? <p role="status" className="analytics-body">Loading comparison…</p> : compareError ? <p role="alert" className="analytics-body field-error">{compareError}</p> : <><AnalyticsChart label="Selected state comparison" items={comparison.map(r => ({ id: r.id, label: r.name, value: r[metric] }))} metric={metric} horizontal disabled={busy} /><dl className="analytics-comparison-values">{comparison.map(r => <div key={r.id}><dt>{r.name}</dt><dd className="amount">{formatMetric(r[metric], metric)}</dd></div>)}</dl></>}</section></div>
      <section className="panel analytics-section"><div className="section-head"><div><h2>{state ? "District breakdown" : "State and union territory rankings"}</h2><p>{data.summary.region.name} · {data.summary.period.id} · sorted by {sort === "name" ? "region" : metricLabels[sort].toLowerCase()}</p></div><button type="button" disabled={busy} onClick={exportCSV}>Export analytics CSV</button></div><AnalyticsChart label={state ? "Leading districts" : "Leading states and union territories"} items={data.rankings.slice(0, 5).map(r => ({ id: r.id, label: r.name, value: r[metric] }))} metric={metric} horizontal disabled={busy} /><div className="table-scroll" role="region" aria-label="Regional analytics table, scroll horizontally on smaller screens" tabIndex={0}><table><thead><tr>{(["name", ...metrics] as const).map(key => <th key={key} className={key === "name" ? undefined : "amount-column"} aria-sort={sort === key ? descending ? "descending" : "ascending" : "none"}><button type="button" className="sort-button" disabled={busy} onClick={() => changeSort(key)} aria-label={`Sort regions by ${key === "name" ? "name" : metricLabels[key]}`}>{key === "name" ? "Region" : metricLabels[key]}{sort === key ? descending ? " ↓" : " ↑" : ""}</button></th>)}</tr></thead><tbody>{rows.slice((page - 1) * 12, page * 12).map(r => <tr key={r.id}><th scope="row">{r.name}</th>{metrics.map(m => <td key={m} className="amount">{formatMetric(r[m], m)}</td>)}</tr>)}</tbody></table></div><div className="analytics-pagination"><span>{rows.length} published regions · page {page} of {Math.max(1, Math.ceil(rows.length / 12))}</span><button disabled={busy || page <= 1} onClick={() => setPage(p => p - 1)}>Previous regions</button><button disabled={busy || page * 12 >= rows.length} onClick={() => setPage(p => p + 1)}>Next regions</button></div>{exportNotice && <p role="status" className="inline-notice">{exportNotice}</p>}</section>
    </div>}
    {metadata && <section className="panel analytics-provenance"><h2>Source and coverage</h2><p><a href={metadata.source_url} target="_blank" rel="noreferrer">PhonePe Pulse</a> · {metadata.periods[0].id}–{metadata.periods.at(-1)?.id} · {metadata.periods.length} quarters · {metadata.states.length} states/UTs · <a href={metadata.source_url + "/blob/" + metadata.revision + "/LICENSE"} target="_blank" rel="noreferrer">{metadata.license}</a></p><p>Retrieved {new Date(metadata.retrieved_at).toLocaleDateString("en-IN")}. Revision <a className="reference" href={metadata.source_url + "/tree/" + metadata.revision} target="_blank" rel="noreferrer">{metadata.revision.slice(0, 12)}</a>. This is a local snapshot of one restated release; earlier releases must not be joined into this series.</p><details><summary>Provenance and limitations</summary><p>{metadata.methodology} {metadata.units}</p><ul>{metadata.warnings.map(w => <li key={w}>{w}</li>)}</ul><p>{metadata.source_files.toLocaleString("en-IN")} transaction files · {metadata.aggregate_rows.toLocaleString("en-IN")} normalized aggregate rows · {metadata.category_rows.toLocaleString("en-IN")} category rows. Missing calendar periods: {metadata.missing_periods.join(", ") || "none"}. District count reconciliation differences: {metadata.district_reconciliation_differences}. District/state value differences above INR 0.01: {metadata.district_value_differences_over_paise}; maximum INR {metadata.district_value_max_difference_inr}. Published values are retained without adjustment.</p><p className="reference">Processed SHA-256: {metadata.processed_sha256}</p><button type="button" onClick={() => { void api.text("/analytics/license").then(text => { const url = URL.createObjectURL(new Blob([text], { type: "text/plain" })); const a = document.createElement("a"); a.href = url; a.download = "PhonePe-CDLA-Permissive-2.0.txt"; a.click(); setTimeout(() => URL.revokeObjectURL(url), 1000); }).catch(e => setError(e instanceof Error ? e.message : "License unavailable.")); }}>Download data license</button></details></section>}
  </div></AnalyticsTooltipProvider>;
}
