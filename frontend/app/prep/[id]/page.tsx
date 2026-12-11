"use client";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useState } from "react";
import { api } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import { Badge, Button, Card, Chips, ErrorBox, LinkButton, Loading, OriginBadge, PageHeader, fmtDate } from "@/components/ui";

const CONF: Record<string, any> = { high: "green", medium: "blue", low: "amber", none: "red" };

export default function JDDetail() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const { data, error, loading, reload } = useApi<any>(`/jds/${id}`);
  const [busy, setBusy] = useState(false);
  if (loading && !data) return <Loading />;
  if (error || !data) return <ErrorBox error={error} />;
  const ex = data.extracted || {};
  return (
    <div className="space-y-5">
      <PageHeader
        title={`${data.company || "Company"} — ${data.position || "Role"}`}
        subtitle={<span className="flex items-center gap-2"><OriginBadge origin={data.data_origin} /> {data.job_function} · {data.seniority} {data.interview_date && `· interview ${fmtDate(data.interview_date)}`} · extracted by {ex.generator}</span>}
        actions={
          <>
            <Button variant="primary" loading={busy} onClick={async () => { setBusy(true); const p = await api.post(`/jds/${id}/pack`); router.push(`/prep/pack/${p.id}`); }}>Generate new pack</Button>
            <LinkButton href={`/practice?mode=mock&jd_id=${id}`}>Mock interview</LinkButton>
            <Button variant="danger" onClick={async () => { if (confirm("Delete this JD and its packs?")) { await api.del(`/jds/${id}`); router.push("/prep"); } }}>Delete</Button>
          </>
        }
      />
      <div className="grid gap-5 lg:grid-cols-3">
        <Card title="Extracted from JD">
          <div className="space-y-3 text-sm">
            <div><b className="text-xs text-muted">Competencies</b><Chips items={ex.competencies} color="blue" /></div>
            <div><b className="text-xs text-muted">Technical</b><Chips items={ex.technical_requirements} /></div>
            <div><b className="text-xs text-muted">KPIs</b><Chips items={ex.kpis} /></div>
            {ex.business_objectives?.length > 0 && <div><b className="text-xs text-muted">Business objectives</b><ul>{ex.business_objectives.map((x: string) => <li key={x}>• {x}</li>)}</ul></div>}
          </div>
        </Card>
        <Card title="Requirement → experience matching" className="lg:col-span-2" actions={<Button size="sm" onClick={async () => { await api.post(`/jds/${id}/match`); reload(); }}>Re-match</Button>}>
          <table className="w-full text-sm">
            <thead className="text-left text-xs text-muted"><tr className="border-b border-border"><th className="py-1.5 font-medium">Requirement</th><th className="font-medium">Best evidence</th><th className="font-medium">Confidence</th></tr></thead>
            <tbody>
              {data.requirements.map((r: any) => {
                const m = r.matches[0];
                return (
                  <tr key={r.id} className="border-b border-border align-top last:border-0">
                    <td className="py-2 pr-3">{r.text}<div className="mt-0.5 flex gap-1"><Badge>{r.req_type}</Badge><Badge color="blue">{r.competency}</Badge>{r.priority === "high" && <Badge color="red">high priority</Badge>}</div></td>
                    <td className="py-2 pr-3">
                      {m ? (<><Link href={`/cases/${m.case_id}`} className="font-medium hover:text-accent">{m.story_title || m.case_title}</Link><div className="text-xs text-muted">{m.rationale}</div>
                        <div className="mt-0.5 text-[11px]">{m.evidence?.label}</div></>) : <span className="text-[#a12b2b]">Gap — no supporting record</span>}
                    </td>
                    <td className="py-2"><Badge color={CONF[m?.confidence || "none"]}>{m?.confidence || "none"}</Badge></td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </Card>
      </div>
      <Card title="Preparation packs">
        <ul className="text-sm">{data.packs.map((p: any) => <li key={p.id}><Link href={`/prep/pack/${p.id}`} className="text-accent">{p.title}</Link> <span className="text-xs text-muted">{fmtDate(p.created_at)} · {p.generator}</span></li>)}</ul>
      </Card>
      <Card title="Original job description"><pre className="whitespace-pre-wrap font-sans text-sm text-[#3d3c39]">{data.raw_text}</pre></Card>
    </div>
  );
}
