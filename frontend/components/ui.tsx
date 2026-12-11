"use client";
import clsx from "clsx";
import Link from "next/link";
import { ReactNode, useState } from "react";

export const cx = clsx;

export function PageHeader({ title, subtitle, actions }: { title: string; subtitle?: ReactNode; actions?: ReactNode }) {
  return (
    <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 className="text-xl font-semibold tracking-tight">{title}</h1>
        {subtitle && <p className="mt-1 text-sm text-muted">{subtitle}</p>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </div>
  );
}

export function Card({ title, actions, children, className, pad = true }: { title?: ReactNode; actions?: ReactNode; children: ReactNode; className?: string; pad?: boolean }) {
  return (
    <section className={cx("rounded-xl border border-border bg-surface shadow-[0_1px_2px_rgba(0,0,0,0.03)]", className)}>
      {(title || actions) && (
        <div className="flex items-center justify-between gap-2 border-b border-border px-4 py-2.5">
          <h2 className="text-[13px] font-semibold">{title}</h2>
          {actions}
        </div>
      )}
      <div className={pad ? "p-4" : ""}>{children}</div>
    </section>
  );
}

export function Stat({ label, value, hint, href }: { label: string; value: ReactNode; hint?: ReactNode; href?: string }) {
  const body = (
    <div className="rounded-xl border border-border bg-surface px-4 py-3 transition hover:border-[#c9c8c2]">
      <div className="text-xs text-muted">{label}</div>
      <div className="mt-1 text-2xl font-semibold tabular-nums">{value ?? "—"}</div>
      {hint && <div className="mt-0.5 text-xs text-muted">{hint}</div>}
    </div>
  );
  return href ? <Link href={href}>{body}</Link> : body;
}

type BtnProps = React.ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "secondary" | "ghost" | "danger"; size?: "sm" | "md"; loading?: boolean };
export function Button({ variant = "secondary", size = "md", loading, className, children, disabled, ...rest }: BtnProps) {
  return (
    <button
      {...rest}
      disabled={disabled || loading}
      className={cx(
        "inline-flex items-center justify-center gap-1.5 rounded-lg font-medium transition disabled:cursor-not-allowed disabled:opacity-50",
        size === "sm" ? "h-7 px-2.5 text-xs" : "h-9 px-3.5 text-sm",
        variant === "primary" && "bg-accent text-white hover:bg-[#256abf]",
        variant === "secondary" && "border border-border bg-surface hover:bg-[#f1f0ec]",
        variant === "ghost" && "hover:bg-[#efeee9]",
        variant === "danger" && "border border-[#f0c4c4] bg-[#fff5f5] text-[#b42318] hover:bg-[#ffe9e9]",
        className,
      )}
    >
      {loading && <span className="h-3 w-3 animate-spin rounded-full border-2 border-current border-t-transparent" />}
      {children}
    </button>
  );
}

export function LinkButton({ href, children, variant = "secondary" }: { href: string; children: ReactNode; variant?: "primary" | "secondary" }) {
  return (
    <Link
      href={href}
      className={cx(
        "inline-flex h-9 items-center gap-1.5 rounded-lg px-3.5 text-sm font-medium",
        variant === "primary" ? "bg-accent text-white hover:bg-[#256abf]" : "border border-border bg-surface hover:bg-[#f1f0ec]",
      )}
    >
      {children}
    </Link>
  );
}

const inputCls = "w-full rounded-lg border border-border bg-surface px-3 py-2 text-sm outline-none focus:border-accent focus:ring-2 focus:ring-[#cde2fb]";
export function Input(props: React.InputHTMLAttributes<HTMLInputElement>) {
  return <input {...props} className={cx(inputCls, "h-9 py-0", props.className)} />;
}
export function Textarea(props: React.ComponentProps<"textarea">) {
  return <textarea {...props} className={cx(inputCls, props.className)} />;
}
export function Select({ options, placeholder, ...props }: React.SelectHTMLAttributes<HTMLSelectElement> & { options: (string | { value: string; label: string })[]; placeholder?: string }) {
  return (
    <select {...props} className={cx(inputCls, "h-9 py-0 pr-8", props.className)}>
      {placeholder !== undefined && <option value="">{placeholder}</option>}
      {options.map((o) => (typeof o === "string" ? <option key={o} value={o}>{o}</option> : <option key={o.value} value={o.value}>{o.label}</option>))}
    </select>
  );
}
export function Field({ label, children, hint }: { label: string; children: ReactNode; hint?: string }) {
  return (
    <label className="block">
      <span className="mb-1 block text-xs font-medium text-muted">{label}</span>
      {children}
      {hint && <span className="mt-1 block text-xs text-muted">{hint}</span>}
    </label>
  );
}

const tone: Record<string, string> = {
  gray: "bg-[#efeee9] text-[#52514e]",
  blue: "bg-[#e6f0fc] text-[#1c5cab]",
  green: "bg-[#e7f6e7] text-[#086d08]",
  amber: "bg-[#fff4dc] text-[#8a5a00]",
  red: "bg-[#fdeaea] text-[#a12b2b]",
  violet: "bg-[#efedfc] text-[#4a3bb0]",
};
export function Badge({ children, color = "gray", title }: { children: ReactNode; color?: keyof typeof tone; title?: string }) {
  return (
    <span title={title} className={cx("inline-flex items-center gap-1 whitespace-nowrap rounded-md px-1.5 py-0.5 text-[11px] font-medium", tone[color])}>
      {children}
    </span>
  );
}

export function OriginBadge({ origin }: { origin?: string }) {
  if (origin === "demo") return <Badge color="violet" title="Fictional demo record — not your real data">DEMO</Badge>;
  if (origin === "real") return <Badge color="blue" title="Your real data">REAL</Badge>;
  return null;
}

const VER: Record<string, [string, keyof typeof tone]> = {
  verified: ["✓ Verified", "green"],
  unverified: ["Unverified", "gray"],
  requires_verification: ["⚠ Requires verification", "amber"],
  general_knowledge: ["General knowledge", "gray"],
};
export function VerificationBadge({ status }: { status?: string | null }) {
  if (!status) return null;
  const [label, c] = VER[status] || [status.replace(/_/g, " "), "gray"];
  return <Badge color={c}>{label}</Badge>;
}

const EVID: Record<string, keyof typeof tone> = {
  "Verified Personal Experience": "green",
  "Personal Experience (not yet verified)": "amber",
  "Historical Interview Record": "blue",
  "General Professional Knowledge": "gray",
  "External Research": "violet",
  "AI-Generated Suggestions": "amber",
  "Unverified Information": "red",
};
export function EvidenceBadge({ label }: { label: string }) {
  return <Badge color={EVID[label] || "gray"}>{label}</Badge>;
}

const MASTERY: Record<string, [string, keyof typeof tone]> = {
  new: ["New", "gray"],
  weak: ["Weak", "red"],
  needs_improvement: ["Needs improvement", "amber"],
  good: ["Good", "blue"],
  strong: ["Strong", "green"],
  mastered: ["Mastered", "green"],
};
export function MasteryBadge({ status }: { status?: string | null }) {
  const [l, c] = MASTERY[status || "new"] || [status, "gray"];
  return <Badge color={c}>{l}</Badge>;
}

export function GeneratorNote({ generator }: { generator?: string }) {
  if (!generator) return null;
  const local = generator.startsWith("local");
  return (
    <span className="text-[11px] text-muted" title={local ? "Computed offline on this machine" : "Generated by an external AI API"}>
      {local ? "⚙ Offline heuristic coach" : `✦ AI: ${generator}`} · {local ? "no data left this machine" : "sent to external API"}
    </span>
  );
}

export function Score({ value, max = 5 }: { value?: number | null; max?: number }) {
  if (value === null || value === undefined) return <span className="text-muted">—</span>;
  const pct = Math.max(0, Math.min(1, value / max));
  const c = value >= 4 ? "var(--good)" : value >= 3 ? "var(--seq-400)" : value >= 2.5 ? "var(--warning)" : "var(--critical)";
  return (
    <span className="inline-flex items-center gap-1.5 tabular-nums">
      <span className="h-1.5 w-12 overflow-hidden rounded-full bg-[#ecebe6]">
        <span className="block h-full rounded-full" style={{ width: `${pct * 100}%`, background: c }} />
      </span>
      <span className="text-xs font-medium">{value.toFixed(1)}</span>
    </span>
  );
}

export function Empty({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="rounded-xl border border-dashed border-border bg-surface/60 px-6 py-10 text-center">
      <div className="font-medium">{title}</div>
      {children && <div className="mt-1 text-sm text-muted">{children}</div>}
    </div>
  );
}

export function Loading({ label = "Loading…" }: { label?: string }) {
  return (
    <div className="flex items-center gap-2 py-6 text-sm text-muted">
      <span className="h-4 w-4 animate-spin rounded-full border-2 border-[#c9c8c2] border-t-accent" />
      {label}
    </div>
  );
}

export function ErrorBox({ error }: { error?: string | null }) {
  if (!error) return null;
  return <div className="rounded-lg border border-[#f0c4c4] bg-[#fff5f5] px-3 py-2 text-sm text-[#a12b2b]">⚠ {error}</div>;
}

export function Tabs({ tabs, active, onChange }: { tabs: { key: string; label: ReactNode }[]; active: string; onChange: (k: string) => void }) {
  return (
    <div className="mb-4 flex gap-1 border-b border-border">
      {tabs.map((t) => (
        <button
          key={t.key}
          onClick={() => onChange(t.key)}
          className={cx("-mb-px border-b-2 px-3 py-2 text-sm", active === t.key ? "border-accent font-medium text-foreground" : "border-transparent text-muted hover:text-foreground")}
        >
          {t.label}
        </button>
      ))}
    </div>
  );
}

export function KV({ k, v }: { k: string; v?: ReactNode }) {
  if (v === undefined || v === null || v === "") return null;
  return (
    <div className="grid grid-cols-[150px_1fr] gap-3 border-b border-border py-2 last:border-0">
      <div className="text-xs font-medium text-muted">{k}</div>
      <div className="whitespace-pre-wrap text-sm">{v}</div>
    </div>
  );
}

export function Chips({ items, color = "gray" }: { items?: string[] | null; color?: keyof typeof tone }) {
  if (!items?.length) return null;
  return (
    <div className="flex flex-wrap gap-1">
      {items.map((x) => (
        <Badge key={x} color={color}>
          {x}
        </Badge>
      ))}
    </div>
  );
}

/** Tiny markdown renderer: headings, bold/italic, lists, tables, paragraphs. */
export function Markdown({ text }: { text?: string | null }) {
  if (!text) return null;
  const esc = (s: string) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  const inline = (s: string) =>
    esc(s)
      .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
      .replace(/(^|[^\w])_(.+?)_(?=[^\w]|$)/g, "$1<em>$2</em>")
      .replace(/`(.+?)`/g, "<code>$1</code>");
  const lines = text.split("\n");
  let html = "";
  let inList = false;
  let table: string[] = [];
  const flushTable = () => {
    if (!table.length) return;
    const rows = table.filter((r) => !/^\|\s*-/.test(r)).map((r) => r.replace(/^\||\|$/g, "").split("|").map((c) => c.trim()));
    html += "<table>" + rows.map((r, i) => "<tr>" + r.map((c) => (i === 0 ? `<th>${inline(c)}</th>` : `<td>${inline(c)}</td>`)).join("") + "</tr>").join("") + "</table>";
    table = [];
  };
  for (const raw of lines) {
    const l = raw.trimEnd();
    if (l.startsWith("|")) {
      table.push(l);
      continue;
    }
    flushTable();
    if (/^\s*[-*] /.test(l)) {
      if (!inList) {
        html += "<ul>";
        inList = true;
      }
      html += `<li>${inline(l.replace(/^\s*[-*] /, ""))}</li>`;
      continue;
    }
    if (inList) {
      html += "</ul>";
      inList = false;
    }
    if (/^### /.test(l)) html += `<h3>${inline(l.slice(4))}</h3>`;
    else if (/^## /.test(l)) html += `<h2>${inline(l.slice(3))}</h2>`;
    else if (/^# /.test(l)) html += `<h1>${inline(l.slice(2))}</h1>`;
    else if (l.trim()) html += `<p>${inline(l)}</p>`;
  }
  flushTable();
  if (inList) html += "</ul>";
  return <div className="prose-lite text-sm" dangerouslySetInnerHTML={{ __html: html }} />;
}

export function useToggle(init = false): [boolean, () => void] {
  const [v, setV] = useState(init);
  return [v, () => setV((x) => !x)];
}

export function fmtDate(s?: string | null) {
  if (!s) return "—";
  const d = new Date(s);
  return isNaN(d.getTime()) ? s : d.toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" });
}

export function fmtTs(sec?: number | null) {
  if (sec === null || sec === undefined) return null;
  const m = Math.floor(sec / 60);
  const s = Math.floor(sec % 60);
  return `${m}:${String(s).padStart(2, "0")}`;
}

export const DIM_LABELS: Record<string, string> = {
  relevance: "Relevance",
  structure: "Structure",
  specificity: "Specificity",
  analytical_depth: "Analytical Depth",
  evidence: "Evidence",
  business_understanding: "Business Understanding",
  ownership: "Ownership",
  role_fit: "Role Fit",
  communication: "Communication",
};
