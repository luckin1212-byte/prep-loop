"use client";
import { useState } from "react";

/** Colours that make cases memorable: one per company, one per tag. Unknown names get a stable colour from a palette. */
// Optional fixed colours per company name, e.g. { "Acme": "#059669" }. Unlisted companies get a stable colour from PALETTE.
const COMPANY: Record<string, string> = {};
export const TAG_COLORS: Record<string, string> = {
  Product: "#7c3aed",
  Marketing: "#ea580c",
  Growth: "#16a34a",
  Data: "#0891b2",
  Ops: "#475569",
  Sales: "#dc2626",
  AI: "#db2777",
  Research: "#a16207",
};
export const PRESET_TAGS = Object.keys(TAG_COLORS);
const PALETTE = ["#0284c7", "#059669", "#d97706", "#7c3aed", "#e11d48", "#0d9488", "#c026d3", "#4f46e5", "#65a30d", "#ea580c"];

function hashColor(s: string) {
  let h = 0;
  for (const ch of s) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
  return PALETTE[h % PALETTE.length];
}
export const companyColor = (name?: string | null) => (name ? COMPANY[name] || hashColor(name) : "#8a8984");
export const tagColor = (t: string) => TAG_COLORS[t] || hashColor(t);
/** Translucent fill of a hex colour (alpha 0–1). */
export const tint = (hex: string, a: number) => hex + Math.round(a * 255).toString(16).padStart(2, "0");

export function TagChip({ tag, active = true, onClick, count }: { tag: string; active?: boolean; onClick?: () => void; count?: number }) {
  const c = tagColor(tag);
  const style = active ? { background: tint(c, 0.14), color: c, borderColor: tint(c, 0.45) } : { color: "#8a8984", borderColor: "#e3e2dc" };
  const cls = "inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[11px] font-semibold";
  const inner = (
    <>
      <span className="h-1.5 w-1.5 rounded-full" style={{ background: active ? c : "#c9c8c2" }} />
      {tag}
      {count != null && <span className="font-normal opacity-70">{count}</span>}
    </>
  );
  return onClick ? <button type="button" onClick={onClick} className={cls} style={style}>{inner}</button> : <span className={cls} style={style}>{inner}</span>;
}

export function CompanyDot({ name, size = 28 }: { name?: string | null; size?: number }) {
  const c = companyColor(name);
  return (
    <span className="inline-flex shrink-0 items-center justify-center rounded-lg font-semibold text-white" style={{ background: c, width: size, height: size, fontSize: size * 0.45 }}>
      {(name || "?").replace(/^[^\p{L}]+/u, "").slice(0, 1).toUpperCase()}
    </span>
  );
}

/** Toggle preset tags and add custom ones. */
export function TagEditor({ value, onChange }: { value: string[]; onChange: (tags: string[]) => void }) {
  const [custom, setCustom] = useState("");
  const all = Array.from(new Set([...PRESET_TAGS, ...value]));
  const toggle = (t: string) => onChange(value.includes(t) ? value.filter((x) => x !== t) : [...value, t]);
  return (
    <div className="flex flex-wrap items-center gap-1.5">
      {all.map((t) => <TagChip key={t} tag={t} active={value.includes(t)} onClick={() => toggle(t)} />)}
      <form className="inline-flex" onSubmit={(e) => { e.preventDefault(); const t = custom.trim(); if (t && !value.includes(t)) onChange([...value, t]); setCustom(""); }}>
        <input value={custom} onChange={(e) => setCustom(e.target.value)} placeholder="+ Custom tag" className="w-28 rounded-full border border-dashed border-border bg-transparent px-2 py-0.5 text-[11px] outline-none focus:border-accent" />
      </form>
    </div>
  );
}
