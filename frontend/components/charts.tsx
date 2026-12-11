"use client";
// Charts follow the data-viz reference palette: series-1 blue / series-2 orange,
// single-hue blue sequential ramp for magnitude, thin marks, recessive axes, hover tooltips.
import { Area, AreaChart, Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { useState } from "react";

const AXIS = { stroke: "#c9c8c2", fontSize: 11, tickLine: false, axisLine: false } as const;
const TIP = {
  contentStyle: { borderRadius: 8, border: "1px solid #e4e3de", fontSize: 12, boxShadow: "0 4px 12px rgba(0,0,0,.06)" },
  labelStyle: { color: "#52514e", marginBottom: 2 },
};
const short = (d: string) => (d?.length >= 10 ? new Date(d).toLocaleDateString(undefined, { month: "short", day: "numeric" }) : d);

export function TrendChart({ data, height = 220 }: { data: { date: string; interview?: number | null; practice?: number | null }[]; height?: number }) {
  if (!data?.length) return <EmptyChart />;
  return (
    <ResponsiveContainer width="100%" height={height}>
      <LineChart data={data} margin={{ top: 8, right: 12, left: -18, bottom: 0 }}>
        <CartesianGrid stroke="#efeee9" vertical={false} />
        <XAxis dataKey="date" tickFormatter={short} {...AXIS} />
        <YAxis domain={[1, 5]} ticks={[1, 2, 3, 4, 5]} {...AXIS} />
        <Tooltip {...TIP} labelFormatter={(l) => short(String(l))} formatter={(v: any, n: any) => [Number(v).toFixed(2) + " / 5", n]} />
        <Legend iconType="plainline" wrapperStyle={{ fontSize: 12 }} />
        <Line name="Interview answers" type="monotone" dataKey="interview" stroke="var(--series-1)" strokeWidth={2} dot={{ r: 4, strokeWidth: 2, stroke: "#fff", fill: "var(--series-1)" }} connectNulls />
        <Line name="Practice attempts" type="monotone" dataKey="practice" stroke="var(--series-2)" strokeWidth={2} dot={{ r: 4, strokeWidth: 2, stroke: "#fff", fill: "var(--series-2)" }} connectNulls />
      </LineChart>
    </ResponsiveContainer>
  );
}

export function SimpleBars({ data, x, y, height = 220, label, horizontal = false }: { data: any[]; x: string; y: string; height?: number; label: string; horizontal?: boolean }) {
  if (!data?.length) return <EmptyChart />;
  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={data} layout={horizontal ? "vertical" : "horizontal"} margin={{ top: 8, right: 16, left: horizontal ? 8 : -18, bottom: 0 }} barCategoryGap={horizontal ? 6 : "25%"}>
        <CartesianGrid stroke="#efeee9" vertical={horizontal} horizontal={!horizontal} />
        {horizontal ? (
          <>
            <XAxis type="number" allowDecimals={false} {...AXIS} />
            <YAxis type="category" dataKey={x} width={130} {...AXIS} tick={{ fill: "#52514e", fontSize: 11 }} />
          </>
        ) : (
          <>
            <XAxis dataKey={x} tickFormatter={short} {...AXIS} />
            <YAxis allowDecimals={false} {...AXIS} />
          </>
        )}
        <Tooltip {...TIP} cursor={{ fill: "#f1f0ec" }} labelFormatter={(l) => short(String(l))} />
        <Bar name={label} dataKey={y} fill="var(--series-1)" radius={horizontal ? [0, 4, 4, 0] : [4, 4, 0, 0]} maxBarSize={28} />
      </BarChart>
    </ResponsiveContainer>
  );
}

export function GrowthArea({ data, height = 200 }: { data: { date: string; total: number }[]; height?: number }) {
  if (!data?.length) return <EmptyChart />;
  return (
    <ResponsiveContainer width="100%" height={height}>
      <AreaChart data={data} margin={{ top: 8, right: 12, left: -18, bottom: 0 }}>
        <CartesianGrid stroke="#efeee9" vertical={false} />
        <XAxis dataKey="date" tickFormatter={short} {...AXIS} />
        <YAxis allowDecimals={false} {...AXIS} />
        <Tooltip {...TIP} labelFormatter={(l) => short(String(l))} />
        <Area name="Knowledge items" type="stepAfter" dataKey="total" stroke="var(--series-1)" strokeWidth={2} fill="var(--seq-100)" />
      </AreaChart>
    </ResponsiveContainer>
  );
}

const SEQ = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95"];
function seqColor(v: number) {
  const t = Math.max(0, Math.min(0.999, (v - 1) / 4));
  return SEQ[Math.floor(t * SEQ.length)];
}

/** Competency heatmap: rows = competency, cols = job function, magnitude = avg score (1–5, sequential blue). */
export function Heatmap({ data }: { data: { functions: string[]; competencies: string[]; cells: { function: string; competency: string; avg: number; n: number }[] } }) {
  const [hover, setHover] = useState<string | null>(null);
  if (!data?.cells?.length) return <EmptyChart />;
  const map = new Map(data.cells.map((c) => [`${c.function}|${c.competency}`, c]));
  const abbrev: Record<string, string> = { "Product Management": "Product", "Strategy & Operations": "Strategy & Ops", "Data & Analytics": "Data", "General Behavioral": "Behavioral" };
  return (
    <div className="overflow-x-auto">
      <table className="w-full border-separate text-[11px]" style={{ borderSpacing: 2 }}>
        <thead>
          <tr>
            <th />
            {data.functions.map((f) => (
              <th key={f} className="px-1 pb-1 text-center font-normal text-muted" title={f}>{abbrev[f] || f}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {data.competencies.map((c) => (
            <tr key={c}>
              <td className="whitespace-nowrap pr-2 text-right text-[#52514e]">{c}</td>
              {data.functions.map((f) => {
                const cell = map.get(`${f}|${c}`);
                const key = `${f}|${c}`;
                return (
                  <td
                    key={f}
                    onMouseEnter={() => setHover(key)}
                    onMouseLeave={() => setHover(null)}
                    className="relative h-6 min-w-[44px] rounded text-center tabular-nums"
                    style={{ background: cell ? seqColor(cell.avg) : "#f4f3ef", color: cell && cell.avg >= 3.2 ? "#fff" : "#1a1a19" }}
                  >
                    {cell ? cell.avg.toFixed(1) : ""}
                    {hover === key && cell && (
                      <div className="pointer-events-none absolute bottom-full left-1/2 z-20 mb-1 -translate-x-1/2 whitespace-nowrap rounded-md border border-border bg-white px-2 py-1 text-left text-[11px] text-foreground shadow">
                        <b>{c}</b> · {f}
                        <br />
                        Avg {cell.avg.toFixed(2)} / 5 · {cell.n} scored answers
                      </div>
                    )}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
      <div className="mt-2 flex items-center gap-2 text-[11px] text-muted">
        <span>Score 1</span>
        {SEQ.map((c) => (
          <span key={c} className="h-2.5 w-6 rounded-sm" style={{ background: c }} />
        ))}
        <span>5</span>
        <span className="ml-3">Empty = no evidence yet</span>
      </div>
    </div>
  );
}

export function DimensionBars({ scores, compare }: { scores: Record<string, number>; compare?: Record<string, number> | null }) {
  const labels: Record<string, string> = {
    relevance: "Relevance", structure: "Structure", specificity: "Specificity", analytical_depth: "Analytical depth", evidence: "Evidence",
    business_understanding: "Business understanding", ownership: "Ownership", role_fit: "Role fit", communication: "Communication",
  };
  return (
    <div className="space-y-1.5">
      {Object.entries(labels).map(([k, l]) => {
        const v = scores?.[k];
        if (v === undefined) return null;
        const p = compare?.[k];
        const d = p !== undefined ? v - p : 0;
        return (
          <div key={k} className="grid grid-cols-[150px_1fr_60px] items-center gap-2 text-xs">
            <span className="text-muted">{l}</span>
            <div className="relative h-2 rounded-full bg-[#ecebe6]">
              {p !== undefined && <div className="absolute top-[-2px] h-3 w-0.5 bg-[#8d8c86]" style={{ left: `${(p / 5) * 100}%` }} title={`Previous: ${p}`} />}
              <div className="h-2 rounded-full" style={{ width: `${(v / 5) * 100}%`, background: "var(--series-1)" }} />
            </div>
            <span className="tabular-nums">
              {v}/5{" "}
              {p !== undefined && d !== 0 && <span className={d > 0 ? "text-[#086d08]" : "text-[#a12b2b]"}>{d > 0 ? `▲${d}` : `▼${-d}`}</span>}
            </span>
          </div>
        );
      })}
      {compare && <div className="pt-1 text-[11px] text-muted">Gray tick = previous attempt</div>}
    </div>
  );
}

function EmptyChart() {
  return <div className="flex h-40 items-center justify-center text-sm text-muted">No data yet</div>;
}
