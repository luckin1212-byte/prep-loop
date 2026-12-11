"use client";
import Link from "next/link";
import { qs } from "@/lib/api";
import { useApi, useOrigin } from "@/lib/hooks";
import { Heatmap, SimpleBars, TrendChart } from "@/components/charts";
import { Badge, Card, ErrorBox, Loading, Markdown, PageHeader, Stat } from "@/components/ui";

const PATTERN_MODE: Record<string, string> = {
  insufficient_metrics: "metrics_recall", weak_structure: "thinking", lack_strategic_thinking: "thinking", unclear_ownership: "case_recall",
  generic_answers: "case_recall", weak_business_impact: "weakness", poor_follow_up: "follow_up", framework_difficulty: "framework",
  overly_long: "weakness", weak_communication: "weakness",
};
const DIM: Record<string, string> = {
  relevance: "Relevance", structure: "Structure", specificity: "Specificity", analytical_depth: "Analytical depth", evidence: "Evidence",
  business_understanding: "Business understanding", ownership: "Ownership", role_fit: "Role fit", communication: "Communication",
};

export default function Progress() {
  const { origin } = useOrigin();
  const { data, error, loading } = useApi<any>(`/progress${qs({ origin })}`);
  if (loading && !data) return <Loading />;
  if (error || !data) return <ErrorBox error={error} />;
  const c = data.core;
  const recall = Object.fromEntries((c.recall || []).map((r: any) => [r.type, r]));
  const dims = [...data.dimensions].sort((a: any, b: any) => a.avg - b.avg).map((d: any) => ({ ...d, label: DIM[d.dimension] || d.dimension }));
  const mastery = data.trends.mastery_distribution;
  return (
    <div className="space-y-5">
      <PageHeader title="Progress Analytics" subtitle="Are you actually improving? Every number here is computed from your stored attempts and evaluations." />
      <div className="grid grid-cols-2 gap-3 md:grid-cols-6">
        <Stat label="Questions practised" value={c.questions_practiced} />
        <Stat label="Average practice score" value={c.average_score?.toFixed(2)} hint="out of 5" />
        <Stat label="Questions mastered" value={c.questions_mastered} />
        <Stat label="Case recall accuracy" value={recall.case ? `${recall.case.avg}%` : "—"} hint={recall.case ? `${recall.case.n} drills` : undefined} />
        <Stat label="Metrics recall accuracy" value={recall.metric ? `${recall.metric.avg}%` : "—"} hint={recall.metric ? `${recall.metric.n} drills` : undefined} />
        <Stat label="Recurring weakness patterns" value={data.patterns.filter((p: any) => p.count >= 2).length} />
      </div>
      <div className="grid gap-5 lg:grid-cols-2">
        <Card title="Performance trend (avg score / 5)"><TrendChart data={data.trends.performance} height={240} /></Card>
        <Card title="Competency heatmap"><Heatmap data={data.heatmap} /></Card>
      </div>
      <div className="grid gap-5 lg:grid-cols-3">
        <Card title="Weakness patterns" className="lg:col-span-2">
          {data.patterns.length === 0 ? <p className="text-sm text-muted">No recurring patterns yet.</p> : (
            <table className="w-full text-sm">
              <thead className="text-left text-xs text-muted"><tr className="border-b border-border"><th className="py-1.5 font-medium">Pattern</th><th className="font-medium">Total</th><th className="font-medium">Last 30 days</th><th /></tr></thead>
              <tbody>
                {data.patterns.map((p: any) => (
                  <tr key={p.pattern} className="border-b border-border last:border-0">
                    <td className="py-2">{p.label}</td>
                    <td className="tabular-nums">{p.count}</td>
                    <td className="tabular-nums">{p.last_30_days}</td>
                    <td className="text-right"><Link className="text-xs text-accent" href={`/practice?mode=${PATTERN_MODE[p.pattern] || "weakness"}`}>Targeted practice →</Link></td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Card>
        <Card title="Insights">
          <ul className="space-y-2">{data.insights.map((i: any, k: number) => <li key={k}><Markdown text={i.text} /><span className="text-[11px] text-muted">Based on {i.basis}</span></li>)}</ul>
        </Card>
      </div>
      <div className="grid gap-5 lg:grid-cols-3">
        <Card title="Average score by dimension (weakest first)">
          <SimpleBars data={dims} x="label" y="avg" label="Avg score" horizontal height={260} />
        </Card>
        <Card title="Practice frequency (attempts per ISO week)">
          <SimpleBars data={c.practice_frequency} x="week" y="count" label="Attempts" height={260} />
        </Card>
        <Card title="Question mastery distribution">
          <SimpleBars data={mastery.map((m: any) => ({ ...m, status: m.status.replace("_", " ") }))} x="status" y="count" label="Questions" horizontal height={260} />
          <p className="mt-1 text-[11px] text-muted">Mastered = 3 consecutive good/strong attempts incl. one variation. <Badge>AI scores are for longitudinal comparison, not objective outcomes</Badge></p>
        </Card>
      </div>
    </div>
  );
}
