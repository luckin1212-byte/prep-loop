"use client";
import { TagEditor } from "./CaseColors";
import { useState } from "react";
import { useTaxonomy } from "@/lib/hooks";
import { Button, Field, Input, Select, Textarea } from "./ui";

export type CaseFieldDef = { key: string; label: string; prompt: string };
export const CASE_SECTIONS: { key: string; title: string; fields: CaseFieldDef[] }[] = [
  { key: "situation", title: "1 · Situation", fields: [
    { key: "business_context", label: "Business context", prompt: "Company, product, market, team size. What was going on?" },
    { key: "problem", label: "Problem", prompt: "What was wrong or at stake? How did you notice it?" },
    { key: "objective", label: "Objective", prompt: "What did success look like, and by when?" },
    { key: "kpis", label: "KPIs", prompt: "Which metrics defined success? Baseline values if you have them." },
  ] },
  { key: "role", title: "2 · My role", fields: [
    { key: "my_role", label: "My role", prompt: "Your title and what you were responsible for." },
    { key: "ownership", label: "Ownership (me vs team)", prompt: "What did YOU personally do vs. what the team or others did?" },
  ] },
  { key: "approach", title: "3 · Analysis & approach", fields: [
    { key: "research", label: "Research & analysis", prompt: "Data you looked at, users you talked to, what you found." },
    { key: "hypothesis", label: "Hypothesis", prompt: "What did you believe was the root cause / opportunity?" },
    { key: "strategy", label: "Strategy", prompt: "The approach you chose." },
    { key: "alternatives", label: "Alternatives considered", prompt: "What else could you have done, and why not?" },
  ] },
  { key: "action", title: "4 · Execution", fields: [
    { key: "execution", label: "Execution", prompt: "Concrete steps, in order. Who you worked with." },
    { key: "challenges", label: "Challenges", prompt: "Obstacles, pushback, constraints — and how you handled them." },
    { key: "decisions", label: "Key decisions & reasoning", prompt: "The 1–3 judgment calls that mattered, and why you made them." },
  ] },
  { key: "result", title: "5 · Results & reflection", fields: [
    { key: "results", label: "Results", prompt: "Outcome with numbers (baseline → result, timeframe). Only verified figures." },
    { key: "lessons", label: "Lessons", prompt: "What you learned / would do differently." },
  ] },
];
export const CASE_FIELDS: [string, string][] = CASE_SECTIONS.flatMap((s) => s.fields.map((f) => [f.key, f.label] as [string, string]));

export function caseCompleteness(c: any) {
  const all = CASE_SECTIONS.flatMap((s) => s.fields);
  const filled = all.filter((f) => (c?.[f.key] || "").toString().trim().length > 0);
  return { filled: filled.length, total: all.length, pct: Math.round((filled.length / all.length) * 100), missing: all.filter((f) => !filled.includes(f)) };
}

export function CaseForm({ initial, onSave, saving }: { initial?: any; onSave: (c: any) => void; saving?: boolean }) {
  const tax = useTaxonomy();
  const [c, setC] = useState<any>(initial || { title: "", company_name: "", industry: "", project_date: "", category: "", ownership_type: "individual", verification_status: "unverified", competencies: [], job_functions: [], tags: [] });
  const set = (k: string) => (e: any) => setC({ ...c, [k]: e.target.value });
  const toggle = (k: string, v: string) => setC({ ...c, [k]: (c[k] || []).includes(v) ? c[k].filter((x: string) => x !== v) : [...(c[k] || []), v] });
  return (
    <div className="space-y-4">
      <div className="grid gap-3 md:grid-cols-3">
        <Field label="Title *"><Input value={c.title} onChange={set("title")} /></Field>
        <Field label="Company"><Input value={c.company_name || ""} onChange={set("company_name")} /></Field>
        <Field label="Industry"><Input value={c.industry || ""} onChange={set("industry")} /></Field>
        <Field label="Project date"><Input value={c.project_date || ""} onChange={set("project_date")} placeholder="e.g. Feb–May 2024" /></Field>
        <Field label="Category"><Select value={c.category || ""} onChange={set("category")} options={tax ? Object.keys(tax.case_categories) : []} placeholder="—" /></Field>
        <Field label="Ownership type"><Select value={c.ownership_type || ""} onChange={set("ownership_type")} options={["individual", "team", "company"]} /></Field>
        <Field label="Verification status" hint="Only mark verified when a source supports it."><Select value={c.verification_status} onChange={set("verification_status")} options={["verified", "unverified", "requires_verification"]} /></Field>
      </div>
      <Field label="Tags (pick any)"><TagEditor value={c.tags || []} onChange={(tags) => setC({ ...c, tags })} /></Field>
      <Field label="Competencies demonstrated">
        <div className="flex flex-wrap gap-1.5">
          {(tax?.competencies || []).map((x: string) => (
            <button type="button" key={x} onClick={() => toggle("competencies", x)} className={`rounded-full border px-2 py-0.5 text-xs ${(c.competencies || []).includes(x) ? "border-accent bg-[#e6f0fc] text-[#1c5cab]" : "border-border text-muted"}`}>{x}</button>
          ))}
        </div>
      </Field>
      <Field label="Relevant job functions">
        <div className="flex flex-wrap gap-1.5">
          {(tax?.job_functions || []).map((x: string) => (
            <button type="button" key={x} onClick={() => toggle("job_functions", x)} className={`rounded-full border px-2 py-0.5 text-xs ${(c.job_functions || []).includes(x) ? "border-accent bg-[#e6f0fc] text-[#1c5cab]" : "border-border text-muted"}`}>{x}</button>
          ))}
        </div>
      </Field>
      {CASE_SECTIONS.map((sec) => (
        <div key={sec.key} className="rounded-lg border border-border p-3">
          <div className="mb-2 text-sm font-semibold">{sec.title}</div>
          <div className="grid gap-3 md:grid-cols-2">
            {sec.fields.map((f) => (
              <Field key={f.key} label={f.label}><Textarea rows={3} placeholder={f.prompt} value={c[f.key] || ""} onChange={set(f.key)} /></Field>
            ))}
          </div>
        </div>
      ))}
      <Button variant="primary" loading={saving} disabled={!c.title} onClick={() => onSave(c)}>Save case</Button>
    </div>
  );
}
