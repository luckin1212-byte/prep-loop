"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api, qs } from "@/lib/api";
import { useApi, useOrigin, useTaxonomy } from "@/lib/hooks";
import { Badge, Button, Card, Empty, ErrorBox, Input, Loading, MasteryBadge, OriginBadge, PageHeader, Score, Select, Tabs } from "@/components/ui";

export default function QuestionBank() {
  const { origin } = useOrigin();
  const tax = useTaxonomy();
  const [f, setF] = useState<any>({ category: "", subcategory: "", competency: "", mastery: "", q: "" });
  const [tab, setTab] = useState("all");
  const [sel, setSel] = useState<string[]>([]);
  useEffect(() => {
    const p = new URLSearchParams(window.location.search);
    setF((x: any) => ({ ...x, subcategory: p.get("subcategory") || "", mastery: p.get("mastery") || "" }));
  }, []);
  const { data, error, loading, reload } = useApi<any[]>(`/questions${qs({ origin, ...f })}`);
  const clusters = useApi<any[]>(tab === "clusters" ? `/question-clusters${qs({ origin })}` : null);
  const cats = tax ? Object.keys(tax.question_categories) : [];
  const subs = tax && f.category ? tax.question_categories[f.category] : [];
  const set = (k: string) => (e: any) => setF({ ...f, [k]: e.target.value, ...(k === "category" ? { subcategory: "" } : {}) });

  return (
    <div>
      <PageHeader title="Question Bank" subtitle="All questions from every interview, normalized, categorized and clustered by underlying intent." />
      <Tabs tabs={[{ key: "all", label: "All questions" }, { key: "clusters", label: "Similar-question clusters" }]} active={tab} onChange={setTab} />
      {tab === "all" && (
        <>
          <div className="mb-4 grid gap-2 md:grid-cols-5">
            <Input placeholder="Search text…" value={f.q} onChange={set("q")} />
            <Select value={f.category} onChange={set("category")} options={cats} placeholder="All categories" />
            <Select value={f.subcategory} onChange={set("subcategory")} options={subs || []} placeholder="All subcategories" />
            <Select value={f.competency} onChange={set("competency")} options={tax?.competencies || []} placeholder="All competencies" />
            <Select value={f.mastery} onChange={set("mastery")} options={["new", "weak", "needs_improvement", "good", "strong", "mastered"]} placeholder="Any mastery" />
          </div>
          {sel.length > 1 && (
            <div className="mb-3 flex items-center gap-2 rounded-lg bg-[#e6f0fc] px-3 py-2 text-sm">
              {sel.length} selected
              <Button size="sm" onClick={async () => { await api.post("/question-clusters/merge", { question_ids: sel }); setSel([]); reload(); }}>
                Merge into one cluster
              </Button>
            </div>
          )}
          <ErrorBox error={error} />
          {loading && !data ? (
            <Loading />
          ) : !data?.length ? (
            <Empty title="No questions match" />
          ) : (
            <Card pad={false}>
              <table className="w-full text-sm">
                <thead className="text-left text-xs text-muted">
                  <tr className="border-b border-border">
                    <th className="w-8 px-3" />
                    <th className="py-2 font-medium">Question</th>
                    <th className="px-2 font-medium">Category</th>
                    <th className="px-2 font-medium">Asked at</th>
                    <th className="px-2 font-medium">Practice</th>
                    <th className="px-2 font-medium">Latest score</th>
                    <th className="px-2 font-medium">Mastery</th>
                  </tr>
                </thead>
                <tbody>
                  {data.map((q) => (
                    <tr key={q.id} className="border-b border-border last:border-0 hover:bg-[#f9f9f7]">
                      <td className="px-3">
                        <input type="checkbox" checked={sel.includes(q.id)} onChange={(e) => setSel(e.target.checked ? [...sel, q.id] : sel.filter((x) => x !== q.id))} />
                      </td>
                      <td className="py-2.5 pr-2">
                        <Link href={`/questions/${q.id}`} className="hover:text-accent">{q.text}</Link> <OriginBadge origin={q.data_origin} />
                        <div className="mt-0.5 flex flex-wrap gap-1">{(q.competencies || []).map((c: string) => <Badge key={c}>{c}</Badge>)}</div>
                      </td>
                      <td className="px-2 text-xs">{q.category}<div className="text-muted">{q.subcategory}</div></td>
                      <td className="px-2 text-xs">{q.companies.join(", ") || "—"} {q.appearances > 1 && <Badge color="blue">×{q.appearances}</Badge>}</td>
                      <td className="px-2 tabular-nums">{q.practice_count}</td>
                      <td className="px-2"><Score value={q.latest_score} /></td>
                      <td className="px-2"><MasteryBadge status={q.mastery_status} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </Card>
          )}
        </>
      )}
      {tab === "clusters" && (
        <div className="space-y-3">
          <p className="text-sm text-muted">
            Clusters combine semantic similarity, shared competency and expected answer structure — keyword overlap alone never merges questions. Manual merges/splits are locked.
          </p>
          <Button size="sm" onClick={async () => { await api.post(`/question-clusters/recluster${qs({ origin: origin === "all" ? "real" : origin })}`); clusters.reload(); }}>
            Re-cluster {origin === "all" ? "real" : origin} questions
          </Button>
          {clusters.loading ? <Loading /> : !clusters.data?.length ? <Empty title="No multi-question clusters yet" /> : clusters.data.map((c) => (
            <Card key={c.id} title={<span>{c.name} {c.locked && <Badge color="amber">manually edited</Badge>}</span>}>
              <ul className="space-y-1 text-sm">
                {c.members.map((m: any) => (
                  <li key={m.id} className="flex items-center justify-between">
                    <Link href={`/questions/${m.id}`} className="hover:text-accent">• {m.text}</Link>
                    <button className="text-xs text-muted hover:text-accent" onClick={async () => { await api.post(`/questions/${m.id}/split`); clusters.reload(); }}>Split out</button>
                  </li>
                ))}
              </ul>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
