"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useApi } from "@/lib/hooks";
import { Badge, Card, ErrorBox, KV, LinkButton, Loading, OriginBadge, PageHeader, VerificationBadge } from "@/components/ui";

export default function MetricDetail() {
  const { id } = useParams<{ id: string }>();
  const { data, error, loading } = useApi<any>(`/metrics/${id}`);
  if (loading && !data) return <Loading />;
  if (error || !data) return <ErrorBox error={error} />;
  return (
    <div className="space-y-5">
      <PageHeader
        title={`${data.name}${data.abbreviation ? ` (${data.abbreviation})` : ""}`}
        subtitle={<span className="flex items-center gap-2">{data.category} · <Badge>{data.knowledge_type.replace(/_/g, " ")}</Badge> <span className="text-xs">Source: {data.source}</span></span>}
        actions={<LinkButton href={`/practice?mode=metrics_recall&metric_id=${id}`} variant="primary">Recall drill</LinkButton>}
      />
      <div className="grid gap-5 lg:grid-cols-3">
        <Card title="Definition" className="lg:col-span-2">
          <KV k="Definition" v={data.definition} />
          <KV k="Formula" v={data.formula && <code className="rounded bg-[#f4f3ef] px-1.5">{data.formula}</code>} />
          <KV k="Numerator" v={data.numerator} />
          <KV k="Denominator" v={data.denominator} />
          <KV k="Unit" v={data.unit} />
          <KV k="Business meaning" v={data.business_meaning} />
          <KV k="When to use" v={data.when_to_use} />
          <KV k="Factors affecting it" v={data.factors} />
          <KV k="Common misinterpretations" v={data.misinterpretations} />
          <KV k="Related metrics" v={(data.related_metrics || []).join(", ")} />
        </Card>
        <div className="space-y-5">
          <Card title="My historical usage">
            {data.related_cases.length === 0 ? <p className="text-sm text-muted">Not linked to any of your cases yet.</p> : (
              <ul className="space-y-1 text-sm">{data.related_cases.map((c: any) => <li key={c.id}><Link href={`/cases/${c.id}`} className="hover:text-accent">{c.title}</Link> <OriginBadge origin={c.data_origin} /></li>)}</ul>
            )}
          </Card>
          <Card title="My numbers for this metric">
            {data.my_numbers.length === 0 ? <p className="text-sm text-muted">None recorded.</p> : data.my_numbers.map((n: any) => (
              <div key={n.id} className="text-sm">{n.label}: <b>{n.value}</b> <VerificationBadge status={n.verification_status} /></div>
            ))}
          </Card>
          {data.definitions.length > 0 && (
            <Card title="Alternative definitions">
              {data.definitions.map((d: any) => <div key={d.id} className="text-sm">{d.definition} <span className="text-xs text-muted">({d.context})</span></div>)}
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
