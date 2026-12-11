"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api, qs } from "@/lib/api";
import { useApi, useOrigin, useTaxonomy } from "@/lib/hooks";
import { Badge, Button, Card, Empty, EvidenceBadge, GeneratorNote, Input, Loading, Markdown, OriginBadge, PageHeader, Select, Tabs } from "@/components/ui";

const HREF: Record<string, (h: any) => string> = {
  case: (h) => `/cases/${h.entity_id}`, story: (h) => `/cases/${h.meta?.case_id}`, project: () => "/cases", question: (h) => `/questions/${h.entity_id}`,
  metric: (h) => `/metrics/${h.entity_id}`, framework: (h) => `/frameworks/${h.entity_id}`, research: () => "/research", interview: (h) => `/interviews/${h.entity_id}`,
  source_file: (h) => `/import/${h.entity_id}`, key_number: () => "/metrics?tab=numbers",
};
const ASK = [
  "Which projects demonstrate analytical thinking?", "Which cases are most relevant to Growth PM?", "Which metrics have I used in real projects?",
  "Which questions have I repeatedly struggled with?", "Which frameworks have I applied in my projects?", "Which of my cases demonstrate product experimentation?",
];

export default function SearchPage() {
  const { origin } = useOrigin();
  const tax = useTaxonomy();
  const [tab, setTab] = useState("search");
  const [q, setQ] = useState("");
  const [submitted, setSubmitted] = useState("");
  const [f, setF] = useState<any>({ collection: "", entity_type: "", company: "", competency: "" });
  const [ask, setAsk] = useState<any>(null);
  const [asking, setAsking] = useState(false);
  useEffect(() => {
    const p = new URLSearchParams(window.location.search).get("q");
    if (p) { setQ(p); setSubmitted(p); }
  }, []);
  const res = useApi<any[]>(submitted ? `/search${qs({ q: submitted, origin, ...f, limit: 30 })}` : null);
  const graph = useApi<any>(tab === "graph" ? `/graph${qs({ origin })}` : null);

  async function doAsk(question: string) {
    setQ(question);
    setAsking(true);
    try { setAsk(await api.post("/ask", { query: question, origin: origin === "all" ? null : origin })); } finally { setAsking(false); }
  }

  return (
    <div>
      <PageHeader title="Ask & Knowledge Graph" subtitle="Hybrid search (keyword + semantic + metadata + rerank) across interviews, experiences and professional knowledge." />
      <Tabs tabs={[{ key: "search", label: "Search" }, { key: "ask", label: "Ask a question" }, { key: "graph", label: "Knowledge graph" }]} active={tab} onChange={setTab} />
      {tab === "search" && (
        <>
          <form className="mb-3 flex flex-wrap gap-2" onSubmit={(e) => { e.preventDefault(); setSubmitted(q); }}>
            <Input className="min-w-[300px] flex-1" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search…" />
            <Select className="w-44" value={f.collection} onChange={(e) => setF({ ...f, collection: e.target.value })} options={[{ value: "interview", label: "Interview knowledge" }, { value: "experience", label: "Experience knowledge" }, { value: "professional", label: "Professional knowledge" }]} placeholder="All collections" />
            <Select className="w-40" value={f.entity_type} onChange={(e) => setF({ ...f, entity_type: e.target.value })} options={Object.keys(HREF)} placeholder="All types" />
            <Select className="w-52" value={f.competency} onChange={(e) => setF({ ...f, competency: e.target.value })} options={tax?.competencies || []} placeholder="Any competency" />
            <Button variant="primary">Search</Button>
          </form>
          {!submitted ? <Empty title="Type a query" /> : res.loading && !res.data ? <Loading /> : !res.data?.length ? <Empty title="No results" /> : (
            <div className="space-y-2">
              {res.data.map((h) => (
                <Card key={h.entity_type + h.entity_id}>
                  <div className="flex flex-wrap items-center gap-1.5">
                    <Badge>{h.entity_type.replace("_", " ")}</Badge>
                    <Link href={(HREF[h.entity_type] || (() => "#"))(h)} className="font-medium hover:text-accent">{h.title}</Link>
                    <EvidenceBadge label={h.evidence_label} /> <OriginBadge origin={h.data_origin} />
                    <span className="ml-auto text-[11px] tabular-nums text-muted">score {h.score.toFixed(2)} · kw {h.keyword_score} · vec {h.vector_score}</span>
                  </div>
                  <p className="mt-1 line-clamp-3 text-sm text-[#52514e]">{h.snippet}</p>
                  <div className="mt-1 text-[11px] text-muted">
                    {h.why}
                    {h.provenance?.page && ` · page ${h.provenance.page}`}{h.provenance?.section && ` · § ${h.provenance.section}`}{h.provenance?.sheet && ` · sheet ${h.provenance.sheet} ${h.provenance.cell_range || ""}`}
                  </div>
                </Card>
              ))}
            </div>
          )}
        </>
      )}
      {tab === "ask" && (
        <div className="space-y-4">
          <form className="flex gap-2" onSubmit={(e) => { e.preventDefault(); doAsk(q); }}>
            <Input className="flex-1" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Ask about your career knowledge…" />
            <Button variant="primary" loading={asking}>Ask</Button>
          </form>
          <div className="flex flex-wrap gap-1.5">{ASK.map((a) => <button key={a} onClick={() => doAsk(a)} className="rounded-full border border-border px-2.5 py-0.5 text-xs text-muted hover:border-accent hover:text-accent">{a}</button>)}</div>
          {ask && (
            <Card title="Answer" actions={<GeneratorNote generator={ask.generator} />}>
              <Markdown text={ask.answer} />
              {ask.gaps?.length > 0 && <p className="mt-2 text-sm text-[#8a5a00]">Missing evidence: {ask.gaps.join("; ")}</p>}
              <div className="mt-3 border-t border-border pt-2 text-xs text-muted">
                Sources:
                <ol className="mt-1 list-decimal pl-5">
                  {ask.sources.map((h: any) => <li key={h.entity_id}><Link className="text-accent" href={(HREF[h.entity_type] || (() => "#"))(h)}>{h.title}</Link> — {h.evidence_label}</li>)}
                </ol>
              </div>
            </Card>
          )}
        </div>
      )}
      {tab === "graph" && (graph.loading && !graph.data ? <Loading /> : graph.data && <GraphView g={graph.data} />)}
    </div>
  );
}

function GraphView({ g }: { g: any }) {
  const [sel, setSel] = useState<string | null>(null);
  const byType: Record<string, any[]> = {};
  g.nodes.forEach((n: any) => (byType[n.type] ||= []).push(n));
  const label = Object.fromEntries(g.nodes.map((n: any) => [n.id, n]));
  const edges = sel ? g.edges.filter((e: any) => e.source === sel || e.target === sel) : [];
  return (
    <div className="grid gap-5 lg:grid-cols-3">
      <Card title={`Nodes (${g.nodes.length}) · edges (${g.edges.length})`} className="lg:col-span-2">
        <div className="space-y-3">
          {["competency", "project", "case", "story", "question", "metric", "framework"].filter((t) => byType[t]).map((t) => (
            <div key={t}>
              <div className="mb-1 text-xs font-semibold uppercase text-muted">{t} ({byType[t].length})</div>
              <div className="flex flex-wrap gap-1">
                {byType[t].map((n) => (
                  <button key={n.id} onClick={() => setSel(n.id)} className={`max-w-[260px] truncate rounded-md border px-2 py-0.5 text-xs ${sel === n.id ? "border-accent bg-[#e6f0fc]" : "border-border hover:border-[#c9c8c2]"}`}>
                    {n.label}
                  </button>
                ))}
              </div>
            </div>
          ))}
        </div>
      </Card>
      <div className="space-y-5">
        <Card title={sel ? `Connections of “${label[sel]?.label}”` : "Select a node"}>
          {!sel ? <p className="text-sm text-muted">Click any node to see its relationships (demonstrates, tested_by, uses_metric, contains_story…).</p> : (
            <ul className="space-y-1 text-sm">
              {edges.map((e: any, i: number) => {
                const other = e.source === sel ? e.target : e.source;
                return <li key={i}><Badge>{e.rel.replace(/_/g, " ")}</Badge> <button className="text-accent" onClick={() => setSel(other)}>{label[other]?.label}</button> <span className="text-xs text-muted">({label[other]?.type})</span></li>;
              })}
            </ul>
          )}
        </Card>
        <Card title="Competencies with thin evidence">
          {g.coverage_gaps.length === 0 ? <p className="text-sm text-muted">All competencies have ≥2 supporting records.</p> : (
            <ul className="space-y-1 text-sm">{g.coverage_gaps.map((c: any) => <li key={c.competency} className="flex justify-between"><span>{c.competency}</span><Badge color={c.supporting_records ? "amber" : "red"}>{c.supporting_records} records</Badge></li>)}</ul>
          )}
        </Card>
      </div>
    </div>
  );
}
