"use client";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useApi, useLang } from "@/lib/hooks";
import { CASE_SECTIONS, CaseForm, caseCompleteness } from "@/components/CaseForm";
import { CompanyDot, TagEditor, companyColor, tint } from "@/components/CaseColors";
import { Badge, Button, Card, Chips, ErrorBox, Input, LinkButton, Loading, OriginBadge, PageHeader, Tabs, Textarea, VerificationBadge } from "@/components/ui";

export default function CaseDetail() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const { data, error, loading, reload } = useApi<any>(`/cases/${id}`);
  const [edit, setEdit] = useState(false);
  const [secEdit, setSecEdit] = useState<string | null>(null);
  const [draft, setDraft] = useState<any>({});
  const [saving, setSaving] = useState(false);
  const [story, setStory] = useState<any>({ title: "", angle: "", actions: "", results: "" });
  const { lang } = useLang();
  const [view, setView] = useState("structure");
  useEffect(() => {
    setView(lang === "zh" ? "zh" : lang === "en" ? "en" : "structure");
  }, [lang]);
  if (loading && !data) return <Loading />;
  if (error || !data) return <ErrorBox error={error} />;
  const comp = caseCompleteness(data);
  const startSec = (key: string) => {
    const sec = CASE_SECTIONS.find((x) => x.key === key)!;
    setDraft(Object.fromEntries(sec.fields.map((f) => [f.key, data[f.key] || ""])));
    setSecEdit(key);
  };
  const saveSec = async () => {
    setSaving(true);
    try {
      await api.patch(`/cases/${id}`, draft);
      setSecEdit(null);
      reload();
    } finally {
      setSaving(false);
    }
  };
  return (
    <div className="space-y-5">
      <PageHeader
        title={data.title}
        subtitle={
          <span className="flex flex-wrap items-center gap-2">
            {data.code} · {data.company_name} · {data.project_date} <OriginBadge origin={data.data_origin} /> <VerificationBadge status={data.verification_status} />
            {data.ownership_type && <Badge>{data.ownership_type} contribution</Badge>}
            {data.project && <span>· Project: {data.project.title}</span>}
          </span>
        }
        actions={
          <>
            <LinkButton href={`/practice?mode=case_recall&case_id=${id}`} variant="primary">Case recall drill</LinkButton>
            <LinkButton href={`/practice?mode=cross_role&case_id=${id}`}>Cross-role transfer</LinkButton>
            <Button onClick={() => setEdit(!edit)}>{edit ? "Cancel" : "Edit"}</Button>
            <Button variant="danger" onClick={async () => { if (confirm("Delete this case?")) { await api.del(`/cases/${id}`); router.push("/cases"); } }}>Delete</Button>
          </>
        }
      />
      <div className="flex flex-wrap items-center gap-3 rounded-xl border p-3" style={{ borderColor: tint(companyColor(data.company_name), 0.4), background: tint(companyColor(data.company_name), 0.07) }}>
        <CompanyDot name={data.company_name} size={30} />
        <div className="text-sm font-semibold" style={{ color: companyColor(data.company_name) }}>{data.company_name || "未填公司"}</div>
        <div className="ml-auto flex items-center gap-2">
          <span className="text-xs text-muted">标签</span>
          <TagEditor value={data.tags || []} onChange={async (tags) => { await api.patch(`/cases/${id}`, { tags }); reload(); }} />
        </div>
      </div>
      <Tabs tabs={[{ key: "structure", label: "结构梳理 Structure" }, { key: "zh", label: "中文讲法 · 细节深挖" }, { key: "en", label: "English story · Behavioral" }]} active={view} onChange={setView} />
      {view !== "structure" && <LangView lang={view as "zh" | "en"} data={data} id={id} reload={reload} />}
      {view === "structure" && (edit ? (
        <Card><CaseForm initial={data} onSave={async (c) => { await api.patch(`/cases/${id}`, c); setEdit(false); reload(); }} /></Card>
      ) : (
        <div className="grid gap-5 lg:grid-cols-3">
          <div className="space-y-4 lg:col-span-2">
            <div className="rounded-xl border border-border bg-surface p-4">
              <div className="flex items-center justify-between text-sm">
                <span className="font-medium">Breakdown completeness</span>
                <span className="tabular-nums text-muted">{comp.filled} / {comp.total} sections filled</span>
              </div>
              <div className="mt-2 h-2 overflow-hidden rounded-full bg-[#ecebe6]">
                <div className="h-full rounded-full" style={{ width: `${comp.pct}%`, background: comp.pct === 100 ? "var(--good)" : "var(--series-1)" }} />
              </div>
              {comp.missing.length > 0 && <p className="mt-2 text-xs text-muted">Missing: {comp.missing.map((m) => m.label).join(", ")}</p>}
              <div className="mt-3 space-y-2">
                <Chips items={data.competencies} color="blue" />
                <Chips items={data.job_functions} />
              </div>
            </div>
            {CASE_SECTIONS.map((sec) => {
              const filled = sec.fields.filter((f) => (data[f.key] || "").trim()).length;
              return (
                <Card key={sec.key} title={<span>{sec.title} <span className="ml-1 text-xs font-normal text-muted">{filled}/{sec.fields.length}</span></span>}
                  actions={secEdit === sec.key ? null : <button className="text-xs text-accent" onClick={() => startSec(sec.key)}>Edit section</button>}>
                  {secEdit === sec.key ? (
                    <div className="space-y-3">
                      {sec.fields.map((f) => (
                        <div key={f.key}>
                          <div className="mb-1 text-xs font-medium">{f.label}</div>
                          <Textarea rows={3} placeholder={f.prompt} value={draft[f.key]} onChange={(e) => setDraft({ ...draft, [f.key]: e.target.value })} />
                        </div>
                      ))}
                      <div className="flex gap-2">
                        <Button size="sm" variant="primary" loading={saving} onClick={saveSec}>Save section</Button>
                        <Button size="sm" variant="ghost" onClick={() => setSecEdit(null)}>Cancel</Button>
                      </div>
                    </div>
                  ) : (
                    <dl className="space-y-3">
                      {sec.fields.map((f) => (
                        <div key={f.key}>
                          <dt className="text-xs font-medium text-muted">{f.label}</dt>
                          {(data[f.key] || "").trim() ? (
                            <dd className="mt-0.5 whitespace-pre-wrap text-sm">{data[f.key]}</dd>
                          ) : (
                            <dd className="mt-0.5 cursor-pointer rounded-md border border-dashed border-border px-2 py-1.5 text-xs text-muted hover:border-accent hover:text-accent" onClick={() => startSec(sec.key)}>
                              Not filled in yet — {f.prompt}
                            </dd>
                          )}
                        </div>
                      ))}
                    </dl>
                  )}
                </Card>
              );
            })}
          </div>
          <div className="space-y-5">
            <Card title="Achievements & numbers">
              {data.conflicts.length > 0 && (
                <div className="mb-3 rounded-lg border border-[#f5d48a] bg-[#fffaf0] p-2.5 text-xs">
                  <b>⚠ Conflicting figures — not auto-resolved.</b>
                  {data.conflicts.map((g: any[], i: number) => (
                    <ul key={i} className="mt-1">
                      {g.map((a) => <li key={a.id}>• {a.statement}: <b>{a.value}</b> — {a.source_ref?.document}</li>)}
                    </ul>
                  ))}
                  <p className="mt-1 text-muted">Verify against the original source before using either number.</p>
                </div>
              )}
              <ul className="space-y-2 text-sm">
                {data.achievements.filter((a: any) => !a.conflict_group).map((a: any) => (
                  <li key={a.id}>
                    <div>{a.statement}: <b>{a.value}</b></div>
                    <div className="mt-0.5 flex flex-wrap gap-1">
                      <VerificationBadge status={a.verification_status} />
                      {a.contribution_type && <Badge>{a.contribution_type}</Badge>}
                      {a.initiative_status && <Badge color="blue">{a.initiative_status.replace(/_/g, " ")}</Badge>}
                    </div>
                  </li>
                ))}
              </ul>
            </Card>
            <Card title="Metrics used">
              <div className="flex flex-wrap gap-1.5">{data.metrics.map((m: any) => <Link key={m.id} href={`/metrics/${m.id}`}><Badge color="blue">{m.abbreviation || m.name}</Badge></Link>)}</div>
            </Card>
            <Card title="Frameworks applied">
              <div className="flex flex-wrap gap-1.5">{data.frameworks.map((f: any) => <Link key={f.id} href={`/frameworks/${f.id}`}><Badge color="violet">{f.name}</Badge></Link>)}</div>
            </Card>
            <Card title="Sources">
              {data.sources.length === 0 ? <p className="text-xs text-muted">No source document linked{data.data_origin === "demo" ? " (demo record)" : " — consider uploading supporting material"}.</p> : (
                <ul className="text-sm">{data.sources.map((s: any) => <li key={s.id}><Link className="text-accent" href={`/import/${s.id}`}>{s.filename}</Link></li>)}</ul>
              )}
            </Card>
          </div>
        </div>
      ))}
      <Card title={`Stories from this case (${data.stories.length})`} actions={<span className="text-xs text-muted">One project → several competency-angled stories</span>}>
        <div className="grid gap-3 md:grid-cols-2">
          {data.stories.map((s: any) => (
            <div key={s.id} className="rounded-lg border border-border p-3">
              <div className="text-xs text-muted">{s.angle}</div>
              <div className="font-medium">{s.title}</div>
              <div className="mt-1 text-sm text-[#52514e]">{s.actions}</div>
              <div className="mt-2"><Chips items={s.competencies} /></div>
              {s.potential_questions?.map((q: string) => <div key={q} className="mt-1 text-xs text-muted">Q: {q}</div>)}
            </div>
          ))}
        </div>
        <div className="mt-4 grid gap-2 border-t border-border pt-3 md:grid-cols-2">
          <Input placeholder="Story title" value={story.title} onChange={(e) => setStory({ ...story, title: e.target.value })} />
          <Input placeholder="Angle (e.g. Referral Mechanism Design)" value={story.angle} onChange={(e) => setStory({ ...story, angle: e.target.value })} />
          <Textarea placeholder="Actions" value={story.actions} onChange={(e) => setStory({ ...story, actions: e.target.value })} />
          <Textarea placeholder="Results" value={story.results} onChange={(e) => setStory({ ...story, results: e.target.value })} />
          <Button size="sm" disabled={!story.title} onClick={async () => {
            await api.post("/stories", { ...story, case_id: id, project_id: data.project_id, data_origin: data.data_origin, competencies: data.competencies, job_functions: data.job_functions, context: data.business_context });
            setStory({ title: "", angle: "", actions: "", results: "" });
            reload();
          }}>Add story</Button>
        </div>
      </Card>
      {data.related_questions.length > 0 && (
        <Card title="Questions this case has been used for">
          <ul className="text-sm">{data.related_questions.map((q: any) => <li key={q.id}><Link href={`/questions/${q.id}`} className="hover:text-accent">• {q.text}</Link></li>)}</ul>
        </Card>
      )}
    </div>
  );
}

const ZH_CHECKS = ["数字是绝对值还是相对值（百分点 vs 相对提升）？", "实验周期、样本量、是否显著？", "为什么这么做、考虑过哪些备选方案？", "你个人做了什么，团队做了什么？", "遇到的阻力 / 冲突，怎么解决的？", "如果重来一次会怎么改？"];
const EN_TIPS = ["Lead with the result in one sentence, then STAR.", "Keep it to 60–90 seconds; let them pull details.", "Say “I” for your actions, “we” only for the team.", "End with what you learned or would repeat."];

function LangView({ lang, data, id, reload }: { lang: "zh" | "en"; data: any; id: string; reload: () => void }) {
  const field = lang === "zh" ? "story_zh" : "story_en";
  const [text, setText] = useState<string>(data[field] || "");
  const [editing, setEditing] = useState(false);
  const [saving, setSaving] = useState(false);
  useEffect(() => setText(data[field] || ""), [data, field]);
  const qs = (data.linked_questions || []).filter((q: any) => q.languages.includes(lang) || q.languages.includes("mixed"));
  const nums = data.achievements || [];
  return (
    <div className="grid gap-5 lg:grid-cols-3">
      <div className="space-y-5 lg:col-span-2">
        <Card title={lang === "zh" ? "中文讲法（你自己的版本）" : "English version (your own wording)"}
          actions={!editing && <button className="text-xs text-accent" onClick={() => setEditing(true)}>{text ? "Edit" : "Write"}</button>}>
          {editing ? (
            <div className="space-y-2">
              <Textarea rows={14} value={text} onChange={(e) => setText(e.target.value)}
                placeholder={lang === "zh" ? "用你自己的话写中文面试时怎么讲这个 case。" : "How you tell this story in an English interview."} />
              <div className="flex gap-2">
                <Button size="sm" variant="primary" loading={saving} onClick={async () => { setSaving(true); try { await api.patch(`/cases/${id}`, { [field]: text }); setEditing(false); reload(); } finally { setSaving(false); } }}>Save</Button>
                <Button size="sm" variant="ghost" onClick={() => { setText(data[field] || ""); setEditing(false); }}>Cancel</Button>
              </div>
            </div>
          ) : text ? <p className="whitespace-pre-wrap text-sm leading-relaxed">{text}</p> : (
            <p className="text-sm text-muted">{lang === "zh" ? "你的材料里还没有这个 case 的中文讲法。" : "No English version in your materials yet."}</p>
          )}
        </Card>
        <Card title={lang === "zh" ? `中文面试里被问过的问题 / 追问 (${qs.length})` : `Questions this story was used for (${qs.length})`}>
          {qs.length === 0 ? <p className="text-sm text-muted">{lang === "zh" ? "还没有关联到中文面试的问题。" : "Not linked to any English interview question yet."}</p> : (
            <ul className="divide-y divide-border">
              {qs.map((q: any) => (
                <li key={q.id} className="py-2.5 text-sm">
                  <div className="font-medium">{q.text}</div>
                  {q.asked.filter((x: any) => x.language === lang || x.language === "mixed").map((x: any, i: number) => (
                    <div key={i} className="mt-1 text-xs text-muted">
                      {x.is_follow_up ? "↳ 追问" : "问"} @ <Link className="text-accent" href={`/interviews/${x.interview_id}`}>{x.company}</Link>{x.stage ? ` · ${x.stage}` : ""}
                      {x.answer && <div className="mt-0.5 line-clamp-3 text-[#52514e]">{x.answer}</div>}
                    </div>
                  ))}
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>
      <div className="space-y-5">
        <Card title={lang === "zh" ? "中文面试常追问（自查）" : "English delivery checklist"}>
          <ul className="space-y-1.5 text-sm">{(lang === "zh" ? ZH_CHECKS : EN_TIPS).map((t) => <li key={t}>☐ {t}</li>)}</ul>
        </Card>
        <Card title={lang === "zh" ? "数字口径核对" : "Numbers you may cite"}>
          {nums.length === 0 ? <p className="text-sm text-muted">No numbers recorded.</p> : (
            <ul className="space-y-2 text-sm">
              {nums.map((a: any) => (
                <li key={a.id}>
                  <div>{a.statement}{a.value ? <>: <b>{a.value}</b></> : null}</div>
                  <div className="mt-0.5 flex flex-wrap gap-1">
                    <VerificationBadge status={a.verification_status} />
                    {a.conflict_group && <Badge color="amber">与其他数字冲突</Badge>}
                    {a.source_ref?.document && <span className="text-[11px] text-muted">{a.source_ref.document}</span>}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>
    </div>
  );
}
