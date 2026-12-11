"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { api } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import { Badge, Card, Chips, ErrorBox, Loading, OriginBadge, PageHeader, VerificationBadge, fmtDate } from "@/components/ui";

const CONF: Record<string, any> = { high: "green", medium: "blue", low: "amber", none: "red" };

export default function PackPage() {
  const { id } = useParams<{ id: string }>();
  const { data, error, loading, reload } = useApi<any>(`/packs/${id}`);
  if (loading && !data) return <Loading />;
  if (error || !data) return <ErrorBox error={error} />;
  const c = data.content;
  const ro = c.role_overview;
  const done = data.items.filter((i: any) => i.done).length;
  return (
    <div className="space-y-5">
      <PageHeader
        title={`Preparation Pack — ${data.title}`}
        subtitle={<span className="flex items-center gap-2"><OriginBadge origin={data.data_origin} /> Generated {fmtDate(data.created_at)} · {data.generator} · {done}/{data.items.length} tasks done</span>}
        actions={
          <>
            <a className="inline-flex h-9 items-center rounded-lg border border-border bg-surface px-3.5 text-sm hover:bg-[#f1f0ec]" href={api.url(`/packs/${id}/export.md`)}>Export Markdown</a>
            <a className="inline-flex h-9 items-center rounded-lg border border-border bg-surface px-3.5 text-sm hover:bg-[#f1f0ec]" href={api.url(`/packs/${id}/export.pdf`)}>Export PDF</a>
            <Link className="inline-flex h-9 items-center rounded-lg bg-accent px-3.5 text-sm font-medium text-white" href={`/practice?mode=mock&jd_id=${data.jd_id}`}>Mock interview</Link>
          </>
        }
      />
      <div className="grid gap-5 lg:grid-cols-3">
        <div className="space-y-5 lg:col-span-2">
          <Card title="1 · Role overview">
            <p className="text-sm"><b>{ro.function}</b> · {ro.seniority}</p>
            <ul className="mt-2 list-disc pl-5 text-sm">{ro.responsibilities.map((r: string) => <li key={r}>{r}</li>)}</ul>
            {ro.required_skills.length > 0 && <><div className="mt-2 text-xs font-semibold text-muted">Required skills</div><ul className="list-disc pl-5 text-sm">{ro.required_skills.map((r: string) => <li key={r}>{r}</li>)}</ul></>}
            <div className="mt-2"><Chips items={[...ro.technical, ...ro.kpis]} /></div>
          </Card>
          <Card title="2 · Company & industry context">
            {c.company_industry_context.length ? c.company_industry_context.map((x: any) => <p key={x.title} className="text-sm"><b>{x.title}</b> <Badge color="violet">{x.label}</Badge><br /><span className="text-muted">{x.snippet}</span></p>) : <p className="text-sm text-muted">No research stored for this company/industry — add notes in Industry & Research.</p>}
          </Card>
          <Card title="3–4 · Key competencies & requirement matching">
            <Chips items={c.key_competencies} color="blue" />
            <table className="mt-3 w-full text-sm">
              <tbody>
                {c.requirement_matches.map((m: any, i: number) => (
                  <tr key={i} className="border-b border-border align-top last:border-0">
                    <td className="py-2 pr-3">{m.requirement}</td>
                    <td className="py-2 pr-3">{m.match_title ? <>{m.case_id ? <Link className="hover:text-accent" href={`/cases/${m.case_id}`}>{m.match_title}</Link> : m.match_title}<div className="text-xs text-muted">{m.why}</div></> : <span className="text-[#a12b2b]">Knowledge gap</span>}</td>
                    <td className="py-2"><Badge color={CONF[m.confidence]}>{m.confidence}</Badge></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>
          <Card title="5 · Relevant personal cases">
            <ul className="space-y-2 text-sm">{c.relevant_cases.map((x: any) => <li key={x.id}><Link href={`/cases/${x.id}`} className="font-medium hover:text-accent">{x.title}</Link> <VerificationBadge status={x.verification} /><div className="text-xs text-muted">{x.why}</div></li>)}</ul>
          </Card>
          <div className="grid gap-5 md:grid-cols-2">
            <Card title="6 · Metrics to memorize">
              <ul className="space-y-1 text-sm">{c.metrics_to_memorize.map((m: any) => <li key={m.id}>{m.value ? <>{m.label}: <b>{m.value}</b> <VerificationBadge status={m.verification} /></> : <Link className="hover:text-accent" href={`/metrics/${m.id}`}>{m.label} <span className="text-xs text-muted">(definition)</span></Link>}</li>)}</ul>
            </Card>
            <Card title="7 · Frameworks to review">
              <ul className="space-y-1 text-sm">{c.frameworks_to_review.map((f: any) => <li key={f.id}><Link className="hover:text-accent" href={`/frameworks/${f.id}`}>{f.title}</Link></li>)}</ul>
            </Card>
            <Card title="8 · Relevant historical questions">
              <ul className="space-y-1 text-sm">{c.historical_questions.map((q: any) => <li key={q.id}><Link className="hover:text-accent" href={`/questions/${q.id}`}>• {q.text}</Link></li>)}</ul>
            </Card>
            <Card title="9 · Weak historical answers">
              {c.weak_historical_answers.length === 0 ? <p className="text-sm text-muted">None.</p> : <ul className="space-y-1 text-sm">{c.weak_historical_answers.map((q: any) => <li key={q.id}><Link className="hover:text-accent" href={`/practice?mode=weakness&question_id=${q.id}`}>• {q.text}</Link> <span className="text-xs text-muted">({q.score.toFixed(1)})</span></li>)}</ul>}
            </Card>
            <Card title="10 · Potential new questions">
              <ul className="space-y-1 text-sm">{c.potential_new_questions.map((q: string) => <li key={q}>• {q}</li>)}</ul>
              <p className="mt-2 text-[11px] text-muted">AI-generated suggestions.</p>
            </Card>
            <Card title="11 · Knowledge gaps">
              {c.knowledge_gaps.length === 0 ? <p className="text-sm text-muted">No gaps found.</p> : <ul className="space-y-1 text-sm">{c.knowledge_gaps.map((g: any) => <li key={g.requirement}>⚠ {g.requirement}</li>)}</ul>}
            </Card>
          </div>
        </div>
        <div className="space-y-5">
          <Card title="12 · Preparation schedule">
            {c.schedule.map((d: any) => <div key={d.day} className="mb-2 text-sm"><b>{d.day}</b><ul className="list-disc pl-5">{d.tasks.map((t: string) => <li key={t}>{t}</li>)}</ul></div>)}
          </Card>
          <Card title="Checklist">
            <ul className="space-y-1.5 text-sm">
              {data.items.map((i: any) => (
                <li key={i.id} className="flex items-start gap-2">
                  <input type="checkbox" className="mt-1" checked={i.done} onChange={async () => { await api.patch(`/pack-items/${i.id}`, { done: !i.done }); reload(); }} />
                  <span className={i.done ? "text-muted line-through" : ""}>{i.title}</span>
                </li>
              ))}
            </ul>
          </Card>
        </div>
      </div>
    </div>
  );
}
