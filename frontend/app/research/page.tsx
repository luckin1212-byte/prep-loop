"use client";
import { useState } from "react";
import { api, qs } from "@/lib/api";
import { useApi, useOrigin } from "@/lib/hooks";
import { Badge, Button, Card, Empty, Field, Input, KV, Loading, OriginBadge, PageHeader, Select, Textarea } from "@/components/ui";

const STATUS: Record<string, any> = { verified: "green", historical: "gray", estimated: "amber", hypothesis: "violet", requires_update: "red" };
const FIELDS: [string, string][] = [
  ["market_size", "Market size"], ["market_growth", "Market growth"], ["customer_segments", "Customer segments"], ["consumer_behavior", "Consumer behavior"],
  ["competitors", "Competitors"], ["business_models", "Business models"], ["revenue_models", "Revenue models"], ["trends", "Industry trends"],
  ["opportunities", "Opportunities"], ["risks", "Risks"], ["strategic_implications", "Strategic implications"],
];

export default function Research() {
  const { origin } = useOrigin();
  const [ind, setInd] = useState("");
  const industries = useApi<any[]>("/industries");
  const docs = useApi<any[]>(`/research${qs({ origin, industry_id: ind })}`);
  const [open, setOpen] = useState<string | null>(null);
  const detail = useApi<any>(open ? `/research/${open}` : null);
  const [form, setForm] = useState<any>(null);
  const indName = (id: string) => industries.data?.find((i) => i.id === id)?.name;
  return (
    <div>
      <PageHeader title="Industry & Research Library" subtitle="Each fact carries a status and publication date — outdated information is never treated as current."
        actions={<Button variant="primary" onClick={() => setForm({ title: "", industry_id: "", source: "", source_url: "", publication_date: "" })}>+ Research note</Button>} />
      <div className="mb-4 flex flex-wrap gap-1.5">
        <button onClick={() => setInd("")} className={`rounded-full border px-3 py-1 text-xs ${!ind ? "border-accent bg-[#e6f0fc]" : "border-border"}`}>All</button>
        {(industries.data || []).map((i) => (
          <button key={i.id} onClick={() => setInd(i.id)} className={`rounded-full border px-3 py-1 text-xs ${ind === i.id ? "border-accent bg-[#e6f0fc]" : "border-border"}`}>{i.name}</button>
        ))}
      </div>
      {form && (
        <Card title="New research note" className="mb-5">
          <div className="grid gap-3 md:grid-cols-3">
            <Field label="Title"><Input value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} /></Field>
            <Field label="Industry"><Select value={form.industry_id} onChange={(e) => setForm({ ...form, industry_id: e.target.value })} options={(industries.data || []).map((i) => ({ value: i.id, label: i.name }))} placeholder="—" /></Field>
            <Field label="Publication date"><Input value={form.publication_date} onChange={(e) => setForm({ ...form, publication_date: e.target.value })} placeholder="YYYY-MM" /></Field>
            <Field label="Source"><Input value={form.source} onChange={(e) => setForm({ ...form, source: e.target.value })} /></Field>
            <Field label="Source URL"><Input value={form.source_url} onChange={(e) => setForm({ ...form, source_url: e.target.value })} /></Field>
          </div>
          <div className="mt-3 grid gap-3 md:grid-cols-2">
            {FIELDS.map(([k, l]) => <Field key={k} label={l}><Textarea rows={2} value={form[k] || ""} onChange={(e) => setForm({ ...form, [k]: e.target.value })} /></Field>)}
          </div>
          <div className="mt-3 flex gap-2">
            <Button variant="primary" disabled={!form.title} onClick={async () => { await api.post("/research", { ...form, data_origin: "real" }); setForm(null); docs.reload(); }}>Save</Button>
            <Button variant="ghost" onClick={() => setForm(null)}>Cancel</Button>
          </div>
        </Card>
      )}
      {docs.loading && !docs.data ? <Loading /> : !docs.data?.length ? <Empty title="No research notes yet">Upload industry reports in Knowledge Import (category: Industry Research) or add a note.</Empty> : (
        <div className="space-y-3">
          {docs.data.map((d) => (
            <Card key={d.id} title={<button onClick={() => setOpen(open === d.id ? null : d.id)} className="text-left">{d.title} <OriginBadge origin={d.data_origin} /></button>}
              actions={<span className="text-xs text-muted">{indName(d.industry_id)} · published {d.publication_date || "unknown"}</span>}>
              {open === d.id && detail.data ? (
                <>
                  {FIELDS.map(([k, l]) => <KV key={k} k={l} v={d[k]} />)}
                  <KV k="Source" v={d.source_url ? <a className="text-accent" href={d.source_url} target="_blank">{d.source}</a> : d.source} />
                  <h4 className="mt-3 mb-1 text-xs font-semibold uppercase text-muted">Facts</h4>
                  <ul className="space-y-1 text-sm">
                    {detail.data.facts.map((f: any) => <li key={f.id}><Badge color={STATUS[f.status]}>{f.status}</Badge> {f.statement} <span className="text-xs text-muted">({f.publication_date})</span></li>)}
                  </ul>
                </>
              ) : <p className="line-clamp-2 text-sm text-[#52514e]">{d.strategic_implications || d.market_size}</p>}
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
