"use client";
import Link from "next/link";
import { useState } from "react";
import { api, qs } from "@/lib/api";
import { useApi, useOrigin, useTaxonomy } from "@/lib/hooks";
import { HitList } from "@/components/HitList";
import { caseCompleteness } from "@/components/CaseForm";
import { CompanyDot, TagChip, companyColor, tagColor, tint } from "@/components/CaseColors";
import { Badge, Button, Card, Chips, Empty, ErrorBox, Input, LinkButton, Loading, OriginBadge, PageHeader, Select, Tabs, VerificationBadge } from "@/components/ui";

const EXAMPLES = [
  "Which projects demonstrate analytical thinking?",
  "Which cases can I use for a Growth PM interview?",
  "Give me an example of a project involving user acquisition",
  "Which cases demonstrate stakeholder management?",
  "Which experiences show that I can improve conversion?",
  "Which cases involve experimentation and A/B testing?",
];

export default function CaseLibrary() {
  const { origin } = useOrigin();
  const tax = useTaxonomy();
  const [tab, setTab] = useState("cases");
  const [query, setQuery] = useState("");
  const [comp, setComp] = useState("");
  const [fn, setFn] = useState("");
  const [hits, setHits] = useState<any[] | null>(null);
  const [busy, setBusy] = useState(false);
  const cases = useApi<any[]>(`/cases${qs({ origin })}`);
  const projects = useApi<any[]>(tab === "projects" ? `/projects${qs({ origin })}` : null);
  const stories = useApi<any[]>(tab === "stories" ? `/stories${qs({ origin })}` : null);

  async function retrieve(q = query) {
    setBusy(true);
    setQuery(q);
    try {
      setHits(await api.post("/cases/retrieve", { query: q, origin: origin === "all" ? null : origin, competencies: comp || undefined, job_functions: fn || undefined, limit: 8 }));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <PageHeader
        title="Case bank"
        subtitle="Your experiences, each broken down: situation → my role → analysis → execution → results. Only what you can verify."
        actions={<LinkButton href="/cases/new" variant="primary">+ New case</LinkButton>}
      />
      <Tabs tabs={[{ key: "cases", label: `Cases${cases.data ? ` (${cases.data.length})` : ""}` }, { key: "stories", label: "Story angles" }, { key: "projects", label: "Projects" }]} active={tab} onChange={setTab} />
      {tab === "cases" && (
        <>
          <ErrorBox error={cases.error} />
          {cases.loading && !cases.data ? <Loading /> : !cases.data?.length ? <Empty title="No cases yet">Create one manually with “+ New case”.</Empty> : (
            <ByCompany cases={cases.data} />
          )}
        </>
      )}
      {tab === "stories" && (stories.loading ? <Loading /> : (
        <div className="grid gap-3 md:grid-cols-2">
          {(stories.data || []).map((s) => (
            <Link key={s.id} href={`/cases/${s.case_id}`} className="block rounded-xl border border-border bg-surface p-4 hover:border-[#c9c8c2]">
              <div className="flex items-center justify-between text-xs text-muted"><span>{s.angle}</span><OriginBadge origin={s.data_origin} /></div>
              <div className="mt-1 font-medium">{s.title}</div>
              <div className="mt-2"><Chips items={s.competencies} /></div>
              {s.potential_questions?.length > 0 && <div className="mt-2 text-xs text-muted">Answers: “{s.potential_questions[0]}”</div>}
            </Link>
          ))}
        </div>
      ))}
      {tab === "projects" && (projects.loading ? <Loading /> : (
        <div className="space-y-3">
          {(projects.data || []).map((p) => (
            <Card key={p.id} title={<span>{p.title} <OriginBadge origin={p.data_origin} /></span>} actions={<span className="text-xs text-muted">{p.start_date} – {p.end_date}</span>}>
              <p className="text-sm">{p.summary}</p>
              <p className="mt-1 text-sm text-muted"><b>My role:</b> {p.my_role}</p>
            </Card>
          ))}
          <NewProject onDone={projects.reload} />
        </div>
      ))}
      <Card title="Which case fits this question?" className="mt-8">
        <form className="flex flex-wrap gap-2" onSubmit={(e) => { e.preventDefault(); retrieve(); }}>
          <Input className="min-w-[280px] flex-1" placeholder="e.g. Which cases demonstrate stakeholder management?" value={query} onChange={(e) => setQuery(e.target.value)} />
          <Select className="w-52" value={comp} onChange={(e) => setComp(e.target.value)} options={tax?.competencies || []} placeholder="Any competency" />
          <Select className="w-48" value={fn} onChange={(e) => setFn(e.target.value)} options={tax?.job_functions || []} placeholder="Any function" />
          <Button variant="primary" loading={busy}>Retrieve</Button>
        </form>
        <div className="mt-2 flex flex-wrap gap-1.5">
          {EXAMPLES.map((e) => (
            <button key={e} onClick={() => retrieve(e)} className="rounded-full border border-border px-2.5 py-0.5 text-xs text-muted hover:border-accent hover:text-accent">{e}</button>
          ))}
        </div>
        {hits && (
          <div className="mt-4 border-t border-border pt-3">
            {hits.length === 0 ? <p className="text-sm text-muted">No supporting cases found — this may be a knowledge gap.</p> : (
              <HitList hits={hits} hrefFor={(h) => (h.entity_type === "case" ? `/cases/${h.entity_id}` : `/cases/${h.meta?.case_id}`)} />
            )}
          </div>
        )}
      </Card>

    </div>
  );
}

function NewProject({ onDone }: { onDone: () => void }) {
  const [p, setP] = useState<any>({ title: "", company_name: "", summary: "", my_role: "" });
  return (
    <Card title="Add project">
      <div className="grid gap-2 md:grid-cols-2">
        <Input placeholder="Title" value={p.title} onChange={(e) => setP({ ...p, title: e.target.value })} />
        <Input placeholder="Company" value={p.company_name} onChange={(e) => setP({ ...p, company_name: e.target.value })} />
        <Input placeholder="Summary" value={p.summary} onChange={(e) => setP({ ...p, summary: e.target.value })} />
        <Input placeholder="My role" value={p.my_role} onChange={(e) => setP({ ...p, my_role: e.target.value })} />
      </div>
      <Button size="sm" className="mt-2" disabled={!p.title} onClick={async () => { await api.post("/projects", { ...p, data_origin: "real" }); setP({ title: "", company_name: "", summary: "", my_role: "" }); onDone(); }}>Save project</Button>
    </Card>
  );
}

function ByCompany({ cases }: { cases: any[] }) {
  const [sel, setSel] = useState<string[]>([]);
  const tagCount: Record<string, number> = {};
  cases.forEach((c) => (c.tags || []).forEach((t: string) => (tagCount[t] = (tagCount[t] || 0) + 1)));
  const tags = Object.keys(tagCount).sort((a, b) => tagCount[b] - tagCount[a]);
  const shown = sel.length ? cases.filter((c) => (c.tags || []).some((t: string) => sel.includes(t))) : cases;
  const groups: Record<string, any[]> = {};
  shown.forEach((c) => (groups[c.company_name || "No company"] ||= []).push(c));
  const companies = Object.keys(groups).sort((a, b) => groups[b].length - groups[a].length);
  const toggle = (t: string) => setSel(sel.includes(t) ? sel.filter((x) => x !== t) : [...sel, t]);
  return (
    <div className="space-y-6">
      <div className="space-y-2 rounded-xl border border-border bg-surface p-3">
        <div className="flex flex-wrap items-center gap-1.5">
          <span className="mr-1 text-xs text-muted">Filter by tag</span>
          <button type="button" onClick={() => setSel([])} className={`rounded-full border px-2 py-0.5 text-[11px] font-semibold ${sel.length ? "border-border text-muted" : "border-[#1f1e1d] bg-[#1f1e1d] text-white"}`}>All {cases.length}</button>
          {tags.map((t) => <TagChip key={t} tag={t} count={tagCount[t]} active={!sel.length || sel.includes(t)} onClick={() => toggle(t)} />)}
        </div>
        <div className="flex flex-wrap items-center gap-1.5">
          <span className="mr-1 text-xs text-muted">Jump to company</span>
          {companies.map((co) => (
            <a key={co} href={`#co-${co}`} className="inline-flex items-center gap-1.5 rounded-full border px-2 py-0.5 text-[11px] font-medium hover:opacity-80"
              style={{ borderColor: tint(companyColor(co), 0.4), background: tint(companyColor(co), 0.08), color: companyColor(co) }}>
              <span className="h-2 w-2 rounded-full" style={{ background: companyColor(co) }} />{co} <span className="opacity-70">{groups[co].length}</span>
            </a>
          ))}
        </div>
      </div>
      {companies.map((co) => {
        const color = companyColor(co);
        const coTags = Array.from(new Set(groups[co].flatMap((c) => c.tags || [])));
        return (
          <section key={co} id={`co-${co}`} className="scroll-mt-20 rounded-2xl border p-4" style={{ borderColor: tint(color, 0.35), background: tint(color, 0.05) }}>
            <div className="mb-3 flex flex-wrap items-center gap-3">
              <CompanyDot name={co} size={32} />
              <div>
                <div className="text-base font-semibold" style={{ color }}>{co}</div>
                <div className="text-xs text-muted">{groups[co].length} {groups[co].length === 1 ? "case" : "cases"}</div>
              </div>
              <div className="ml-auto flex flex-wrap gap-1">{coTags.map((t) => <TagChip key={t} tag={t} />)}</div>
            </div>
            <div className="grid gap-3 md:grid-cols-2">
              {groups[co].map((c) => (
                <Link key={c.id} href={`/cases/${c.id}`} className="block overflow-hidden rounded-xl border border-border bg-surface p-4 shadow-sm transition hover:-translate-y-0.5 hover:shadow"
                  style={{ borderLeft: `5px solid ${(c.tags?.[0] && tagColor(c.tags[0])) || color}` }}>
                  <div className="flex items-center justify-between gap-2 text-xs text-muted">
                    <span>{c.code} · {c.project_date}</span>
                    <VerificationBadge status={c.verification_status} />
                  </div>
                  <div className="mt-1 font-semibold">{c.title.replace(/^[^·]+·\s*/, "")}</div>
                  <p className="mt-1 line-clamp-2 text-sm text-[#52514e]">{c.problem || c.objective || c.business_context}</p>
                  <div className="mt-2 flex flex-wrap gap-1">
                    {(c.tags || []).map((t: string) => <TagChip key={t} tag={t} />)}
                    {!(c.tags || []).length && <span className="text-[11px] text-muted">No tags yet — open the case to add some</span>}
                  </div>
                  <Completeness c={c} color={color} />
                </Link>
              ))}
            </div>
          </section>
        );
      })}
    </div>
  );
}

function Completeness({ c, color }: { c: any; color?: string }) {
  const { pct, filled, total } = caseCompleteness(c);
  return (
    <div className="mt-3 flex items-center gap-2 text-[11px] text-muted">
      <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-[#ecebe6]">
        <div className="h-full rounded-full" style={{ width: `${pct}%`, background: pct === 100 ? "var(--good)" : color || "var(--series-1)" }} />
      </div>
      <span className="tabular-nums">{filled}/{total} filled</span>
    </div>
  );
}
