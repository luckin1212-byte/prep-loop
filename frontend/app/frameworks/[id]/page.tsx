"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useApi } from "@/lib/hooks";
import { Badge, Card, ErrorBox, KV, LinkButton, Loading, PageHeader } from "@/components/ui";

const USAGE: Record<string, string> = { personally_used: "Personally used", learning_material: "In my learning materials", ai_general: "General (AI-suggested)" };

export default function FrameworkDetail() {
  const { id } = useParams<{ id: string }>();
  const { data, error, loading } = useApi<any>(`/frameworks/${id}`);
  if (loading && !data) return <Loading />;
  if (error || !data) return <ErrorBox error={error} />;
  return (
    <div className="space-y-5">
      <PageHeader
        title={data.name}
        subtitle={<span className="flex items-center gap-2">{data.category} · {data.kind} · <Badge color={data.usage_type === "personally_used" ? "green" : "gray"}>{USAGE[data.usage_type]}</Badge></span>}
        actions={<LinkButton href={`/practice?mode=framework&framework_id=${id}`} variant="primary">Apply to a business problem</LinkButton>}
      />
      <div className="grid gap-5 lg:grid-cols-3">
        <Card title="Framework" className="lg:col-span-2">
          <KV k="Definition" v={data.definition} />
          <KV k="Purpose" v={data.purpose} />
          <KV k="When to use" v={data.when_to_use} />
          <KV k="Steps" v={data.steps?.length ? <ol className="list-decimal pl-5">{data.steps.map((s: string, i: number) => <li key={i}>{s}</li>)}</ol> : null} />
          <KV k="Example" v={data.example} />
          <KV k="Common mistakes" v={data.common_mistakes} />
          <KV k="Limitations" v={data.limitations} />
          <KV k="Related metrics" v={(data.related_metrics || []).join(", ")} />
        </Card>
        <div className="space-y-5">
          <Card title="Applied in my cases">
            {data.related_cases.length === 0 ? <p className="text-sm text-muted">No case evidence — don't claim professional use.</p> : (
              <ul className="text-sm">{data.related_cases.map((c: any) => <li key={c.id}><Link href={`/cases/${c.id}`} className="hover:text-accent">• {c.title}</Link></li>)}</ul>
            )}
          </Card>
          <Card title="Related interview questions">
            <ul className="text-sm">{data.related_questions.map((q: any) => <li key={q.id}><Link href={`/questions/${q.id}`} className="hover:text-accent">• {q.text}</Link></li>)}</ul>
          </Card>
        </div>
      </div>
    </div>
  );
}
