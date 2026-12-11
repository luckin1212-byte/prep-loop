"use client";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { qs } from "@/lib/api";
import { LANG_LABEL, useApi, useLang, useOrigin } from "@/lib/hooks";
import { HitList } from "@/components/HitList";
import { Badge, Card, Chips, DIM_LABELS, Empty, ErrorBox, Input, LinkButton, Loading, MasteryBadge, OriginBadge, Score, Select, cx, fmtDate } from "@/components/ui";

const SORTS = [
  { value: "category", label: "Group by category" },
  { value: "weakest", label: "Weakest first" },
  { value: "frequent", label: "Most asked first" },
  { value: "recent", label: "Most recent first" },
];

export default function ReviewByQuestion() {
  const { origin } = useOrigin();
  const { lang } = useLang();
  const { data, error, loading } = useApi<any[]>(`/review/groups${qs({ origin, lang })}`);
  const [sel, setSel] = useState<string | null>(null);
  const [sort, setSort] = useState("category");
  const [q, setQ] = useState("");

  useEffect(() => {
    const g = new URLSearchParams(window.location.search).get("g");
    if (g) setSel(g);
  }, []);
  useEffect(() => {
    if (data?.length && (!sel || !data.some((g) => g.key === sel))) setSel(data[0].key);
  }, [data, sel]);
  const pick = (k: string) => {
    setSel(k);
    window.history.replaceState(null, "", `/review?g=${k}`);
  };

  const list = useMemo(() => {
    let xs = (data || []).filter((g) => !q || g.name.toLowerCase().includes(q.toLowerCase()) || (g.category || "").toLowerCase().includes(q.toLowerCase()));
    if (sort === "weakest") xs = [...xs].sort((a, b) => (a.latest_score ?? 9) - (b.latest_score ?? 9));
    if (sort === "frequent") xs = [...xs].sort((a, b) => b.times_asked - a.times_asked);
    if (sort === "recent") xs = [...xs].sort((a, b) => (b.last_asked || "").localeCompare(a.last_asked || ""));
    return xs;
  }, [data, q, sort]);

  const sections = useMemo(() => {
    if (sort !== "category") return [{ name: "", items: list }];
    const m = new Map<string, any[]>();
    list.forEach((g) => m.set(g.category || "Other", [...(m.get(g.category || "Other") || []), g]));
    return [...m.entries()].map(([name, items]) => ({ name, items }));
  }, [list, sort]);

  return (
    <div>
      <div className="mb-4 flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Review by question <span className="ml-1 rounded-md bg-[#e6f0fc] px-2 py-0.5 align-middle text-xs font-medium text-[#1c5cab]">{LANG_LABEL[lang]}</span></h1>
          <p className="mt-1 text-sm text-muted">
            {lang === "zh" ? "中文面试：重点看被追问的细节——数据口径、为什么这么做、备选方案、你个人做了什么。"
              : lang === "en" ? "English interviews: mostly behavioral — check structure (STAR), a clear 'I', and a result in the first 30 seconds."
              : "Similar questions from all your interviews are grouped together. Switch 中文 / English in the sidebar to review them separately."}
          </p>
        </div>
        <LinkButton href="/interviews/new">+ Add interview</LinkButton>
      </div>
      <ErrorBox error={error} />
      {loading && !data ? <Loading /> : !data?.length ? (
        <Empty title="No questions yet">Add an interview record first — its questions will appear here, grouped.</Empty>
      ) : (
        <div className="grid items-start gap-5 lg:grid-cols-[340px_minmax(0,1fr)]">
          <div className="rounded-xl border border-border bg-surface lg:sticky lg:top-20">
            <div className="space-y-2 border-b border-border p-3">
              <Input placeholder="Filter questions…" value={q} onChange={(e) => setQ(e.target.value)} />
              <Select value={sort} onChange={(e) => setSort(e.target.value)} options={SORTS} />
            </div>
            <div className="max-h-[calc(100vh-230px)] overflow-y-auto p-2">
              {sections.map((s) => (
                <div key={s.name || "all"} className="mb-2">
                  {s.name && <div className="px-2 pb-1 pt-2 text-[11px] font-medium uppercase tracking-wide text-muted">{s.name} · {s.items.length}</div>}
                  {s.items.map((g) => (
                    <button key={g.key} onClick={() => pick(g.key)}
                      className={cx("block w-full rounded-lg px-2.5 py-2 text-left", sel === g.key ? "bg-[#e6f0fc]" : "hover:bg-[#f6f5f2]")}>
                      <div className={cx("line-clamp-2 text-[13px]", sel === g.key && "font-medium text-[#1c5cab]")}>{g.name}</div>
                      <div className="mt-1 flex items-center gap-2 text-[11px] text-muted">
                        {g.times_asked ? <span>asked ×{g.times_asked}</span> : <span className="text-[#8a6a1f]">仅准备，未被问到</span>}
                        {g.variants > 1 && <span>{g.variants} wordings</span>}
                        <span className="ml-auto"><Score value={g.latest_score} /></span>
                      </div>
                    </button>
                  ))}
                </div>
              ))}
              {list.length === 0 && <p className="p-3 text-sm text-muted">No match.</p>}
            </div>
          </div>
          {sel ? <GroupDetail key={sel + lang} gkey={sel} lang={lang} /> : null}
        </div>
      )}
    </div>
  );
}

function GroupDetail({ gkey, lang }: { gkey: string; lang: string }) {
  const { data: d, error, loading } = useApi<any>(`/review/groups/${gkey}${qs({ lang })}`);
  if (loading && !d) return <Loading />;
  if (error || !d) return <ErrorBox error={error || "Not found"} />;
  const scores = d.asked.filter((a: any) => a.score != null).map((a: any) => a.score);
  const dims = Object.entries(d.dimension_avgs as Record<string, number>).sort((a, b) => a[1] - b[1]);

  return (
    <div className="min-w-0 space-y-4">
      <div className="rounded-xl border border-border bg-surface p-5">
        <div className="text-xs text-muted">{d.category} › {d.subcategory}</div>
        <h2 className="mt-1 text-lg font-semibold leading-snug">{d.name}</h2>
        <div className="mt-2 flex flex-wrap items-center gap-2 text-xs text-muted">
          <MasteryBadge status={d.variants.map((v: any) => v.mastery).sort()[0]} />
          <span>Asked {d.asked.length}× {(() => { const n = new Set(d.asked.map((a: any) => a.company)).size; return `at ${n} ${n === 1 ? "company" : "companies"}`; })()}</span>
          {scores.length > 1 && <span>· score {scores.map((s: number) => s.toFixed(1)).join(" → ")}</span>}
          {d.next_review && <span>· next review {fmtDate(d.next_review)}</span>}
        </div>
        <div className="mt-3"><Chips items={d.competencies} color="blue" /></div>
        {d.variants.length > 1 && (
          <div className="mt-4 border-t border-border pt-3">
            <div className="mb-1 text-xs font-medium text-muted">Same underlying question, different wordings</div>
            <ul className="space-y-0.5 text-sm">{d.variants.map((v: any) => <li key={v.id}>• {v.text}</li>)}</ul>
          </div>
        )}
        <div className="mt-4 flex flex-wrap gap-2">
          <LinkButton href={`/questions/${d.primary_question_id}?practice=1`} variant="primary">Practice this question</LinkButton>
          <LinkButton href={`/questions/${d.primary_question_id}`}>Answer versions & drafts</LinkButton>
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <Card title="Recurring weaknesses">
          {d.recurring_weaknesses.length === 0 ? <p className="text-sm text-muted">None detected.</p> : (
            <ul className="space-y-1.5 text-sm">
              {d.recurring_weaknesses.map((w: any) => (
                <li key={w.pattern} className="flex items-center justify-between">
                  <span>{w.label}</span>
                  <Badge color={w.count > 1 ? "amber" : "gray"}>{w.count}×</Badge>
                </li>
              ))}
            </ul>
          )}
        </Card>
        <Card title="Average by dimension (weakest first)">
          {dims.length === 0 ? <p className="text-sm text-muted">No scores yet.</p> : (
            <ul className="space-y-1 text-sm">
              {dims.map(([k, v]) => (
                <li key={k} className="flex items-center justify-between gap-3"><span>{DIM_LABELS[k] || k}</span><Score value={v} /></li>
              ))}
            </ul>
          )}
        </Card>
      </div>

      <div>
        <h3 className="mb-2 mt-2 text-sm font-semibold">Every time it was asked</h3>
        <div className="space-y-3">
          {d.asked.length === 0 && <p className="text-sm text-muted">在这个语言的面试里还没被问到过——下面是你为它准备的内容。</p>}
          {d.asked.map((a: any, i: number) => <AskedCard key={i} a={a} />)}
        </div>
      </div>

      {d.prepared.length > 0 && (
        <Card title={`我的准备稿 (${d.prepared.length})`} actions={<span className="text-xs text-muted">来自你的笔记，原文保留</span>}>
          <div className="space-y-3">
            {d.prepared.map((p: any) => (
              <div key={p.id} className="rounded-lg border border-border p-3">
                <div className="mb-1 flex flex-wrap items-center gap-2 text-xs text-muted">
                  <Badge color="green">{p.label || "准备稿"}</Badge>
                  {p.question_text !== d.name && <span>for: {p.question_text}</span>}
                </div>
                <p className="whitespace-pre-wrap text-sm">{p.text}</p>
              </div>
            ))}
          </div>
        </Card>
      )}

      {d.used_cases.length > 0 && (
        <Card title="你在这道题里用过的 case">
          <ul className="space-y-1 text-sm">
            {d.used_cases.map((c: any) => <li key={c.id}><Link href={`/cases/${c.id}`} className="text-accent hover:underline">{c.title}</Link> <span className="text-muted">· {c.company_name}</span></li>)}
          </ul>
        </Card>
      )}

      {d.best_answer && (
        <Card title={d.best_answer.source === "final_preferred" ? "Your final preferred answer" : "Best-scoring answer so far"}
          actions={<Score value={d.best_answer.overall_score} />}>
          <div className="mb-2 text-xs text-muted">{d.best_answer.label} · {fmtDate(d.best_answer.created_at)}</div>
          <p className="whitespace-pre-wrap text-sm">{d.best_answer.text}</p>
        </Card>
      )}

      {d.used_cases.length === 0 && <Card title="Cases from your case bank that fit this question">
        <HitList hits={d.related_cases} hrefFor={(h: any) => (h.entity_type === "case" ? `/cases/${h.entity_id}` : `/cases/${h.meta?.case_id || ""}`)} />
      </Card>}
    </div>
  );
}

function AskedCard({ a }: { a: any }) {
  const [showImproved, setShowImproved] = useState(false);
  return (
    <div className="rounded-xl border border-border bg-surface p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="text-sm">
          <Link href={`/interviews/${a.interview_id}`} className="font-medium hover:text-accent">{a.company}</Link>
          <span className="text-muted"> · {[a.position, a.stage, a.date && fmtDate(a.date)].filter(Boolean).join(" · ")}</span>{" "}
          <Badge color={a.language === "zh" ? "amber" : "blue"}>{a.language === "zh" ? "中文" : a.language === "mixed" ? "中英" : "EN"}</Badge> <OriginBadge origin={a.data_origin} />
        </div>
        <Score value={a.score} />
      </div>
      <div className="mt-2 text-sm italic text-[#52514e]">“{a.original_text}”</div>
      <div className="mt-3 rounded-lg bg-[#f6f5f2] p-3">
        <div className="mb-1 text-[11px] font-medium uppercase tracking-wide text-muted">What I answered {a.answer_label && <span className="normal-case tracking-normal">· {a.answer_label}</span>}</div>
        <p className="whitespace-pre-wrap text-sm">{a.answer || <span className="text-muted">No answer recorded.</span>}</p>
      </div>
      {a.interviewer_feedback && <div className="mt-2 text-xs"><b>Interviewer feedback:</b> {a.interviewer_feedback}</div>}
      {(a.weaknesses.length > 0 || a.strengths.length > 0) && (
        <div className="mt-3 grid gap-3 md:grid-cols-2">
          {a.strengths.length > 0 && (
            <div>
              <div className="text-xs font-medium" style={{ color: "var(--good)" }}>Worked</div>
              <ul className="mt-0.5 space-y-0.5 text-xs">{a.strengths.map((s: string) => <li key={s}>+ {s}</li>)}</ul>
            </div>
          )}
          {a.weaknesses.length > 0 && (
            <div>
              <div className="text-xs font-medium" style={{ color: "var(--critical)" }}>To fix</div>
              <ul className="mt-0.5 space-y-0.5 text-xs">{a.weaknesses.map((s: string) => <li key={s}>– {s}</li>)}</ul>
            </div>
          )}
        </div>
      )}
      {a.follow_ups.length > 0 && (
        <div className="mt-3 border-t border-border pt-2">
          <div className="text-xs font-medium text-muted">Follow-ups</div>
          {a.follow_ups.map((f: any, i: number) => (
            <div key={i} className="mt-1.5 text-sm">
              <div>↳ <i>{f.question}</i> {f.score != null && <span className="ml-1 inline-block align-middle"><Score value={f.score} /></span>}</div>
              {f.answer && <div className="ml-4 text-[#52514e]">{f.answer}</div>}
            </div>
          ))}
        </div>
      )}
      {a.review_notes.length > 0 && (
        <details className="mt-3 rounded-lg border border-[#e9e3cf] bg-[#fbf9f2] p-3">
          <summary className="cursor-pointer text-xs font-medium text-[#6b5a1f]">复盘笔记（来自你的文档）</summary>
          {a.review_notes.map((n: any, i: number) => (
            <div key={i} className="mt-2">
              <div className="text-[11px] text-muted">{n.label}</div>
              <p className="whitespace-pre-wrap text-sm">{n.text}</p>
            </div>
          ))}
        </details>
      )}
      {a.improved && (
        <div className="mt-3">
          <button className="text-xs text-accent" onClick={() => setShowImproved(!showImproved)}>{showImproved ? "Hide" : "Show"} suggested restructure</button>
          {showImproved && (
            <div className="mt-2 rounded-lg border border-[#f5d48a] bg-[#fffaf0] p-3">
              <p className="mb-1 text-[11px] text-muted">Restructured from your own answer. Anything in [ADD …] brackets is a gap only you can fill with real facts.</p>
              <p className="whitespace-pre-wrap text-sm">{a.improved}</p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
