import { createContext, useContext, useEffect, useId, useState, type ReactNode } from "react";
import type { Metric } from "../models/analytics";
import { compact, formatMetric } from "../services/analytics";
export interface ChartItem { id: string; label: string; value: string | number | null }
const TooltipContext = createContext<{ active: string | undefined; setActive: (value: string | undefined) => void }>({ active: undefined, setActive: () => {} });
export function AnalyticsTooltipProvider({ children }: { children: ReactNode }) {
  const [active, setActive] = useState<string>();
  useEffect(() => {
    const dismiss = (event: KeyboardEvent) => { if (event.key === "Escape") setActive(undefined); };
    window.addEventListener("keydown", dismiss);
    return () => window.removeEventListener("keydown", dismiss);
  }, []);
  return <TooltipContext.Provider value={{ active, setActive }}>{children}</TooltipContext.Provider>;
}
export function AnalyticsChart({ label, items, metric, horizontal = false, select, disabled = false }: { label: string; items: ChartItem[]; metric: Metric; horizontal?: boolean; select?: (id: string) => void; disabled?: boolean }) {
  const id = useId();
  const { active, setActive } = useContext(TooltipContext);
  const tooltip = active?.startsWith(id + ":") ? active.slice(id.length + 1) : undefined;
  const setTooltip = (value: string | undefined) => setActive(value === undefined ? undefined : id + ":" + value);
  const maximum = Math.max(0, ...items.map(i => Number(i.value ?? 0)));
  return <div className={`analytics-chart ${horizontal ? "horizontal" : ""}`}>
    <p className="chart-scale">{metric === "count" ? "Transaction count" : "INR"} · Scale 0–{compact(maximum, metric)} · L = lakh, Cr = crore</p>
    <div className="analytics-plot" role="region" aria-label={label} tabIndex={0}>
      {items.map(item => <div className="analytics-bar-item" key={item.id}>
        <button type="button" className="analytics-bar" aria-label={`${item.label}: ${formatMetric(item.value, metric)}${select ? ". Select quarter" : ". Show value"}`} disabled={disabled || item.value === null} onMouseEnter={() => setTooltip(item.id)} onMouseLeave={() => setTooltip(undefined)} onFocus={() => setTooltip(item.id)} onBlur={() => setTooltip(undefined)} onKeyDown={e => { if (e.key === "Escape") { e.stopPropagation(); setTooltip(undefined); } }} onClick={() => { setTooltip(item.id); select?.(item.id); }}>
          <span className="analytics-bar-fill" style={horizontal ? { width: `${maximum ? Number(item.value ?? 0) / maximum * 100 : 0}%` } : { height: `${maximum ? Number(item.value ?? 0) / maximum * 100 : 0}%` }} />
          <span className="analytics-bar-label">{item.label}</span>
          {horizontal && <span className="analytics-bar-value">{item.value === null ? "Not published" : compact(Number(item.value), metric)}</span>}
          {tooltip === item.id && <span className="analytics-tooltip" role="tooltip">{item.label}<br />{formatMetric(item.value, metric)}</span>}
        </button>
      </div>)}
    </div>
    <p className="note">{select ? "Select a quarter to update the dashboard. " : ""}Bars share the same scale. Focus or hover for exact values; press Escape to dismiss. Data tables provide an accessible alternative.</p>
  </div>;
}
