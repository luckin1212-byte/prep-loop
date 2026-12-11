"use client";
import Link from "next/link";
import { ArrowRight, Lightbulb } from "lucide-react";
import { useApi, useOrigin } from "@/lib/hooks";
import { qs } from "@/lib/api";
import { Badge, Card, Empty, ErrorBox, Loading, Markdown, OriginBadge, PageHeader, Stat, fmtDate } from "@/components/ui";
import { GrowthArea, Heatmap, SimpleBars, TrendChart } from "@/components/charts";

function insightHref(a: any) {
  if (a?.type === "practice") return `/practice?mode=${a.mode}`;
  if (a?.type === "question_bank") return `/questions?subcategory=${encodeURIComponent(a.subcategory)}`;
  if (a?.type === "prep") return `/prep/pack/${a.pack_id}`;
  return "/practice";
}

export default function Dashboard() {
  const { origin } = useOrigin();
  const { data, error, loading } = useApi<any>(`/dashboard${qs({ origin })}`);
  if (loading && !data) return <Loading />;
  if (error) return <ErrorBox error={`${error} — is the backend running on :8000?`} />;
  if (!data) return null;
  const c = data.counts;
  const mastery = data.trends.mastery_distribution;
  return (
    <div className="space-y-5">
      <PageHeader title="Analytics dashboard" subtitle="Detailed readiness metrics across all modules." />
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4 lg:grid-cols-7">
        <Stat label="Interviews" value={c.interviews} href="/interviews" />
        <Stat label="Questions" value={c.questions} href="/questions" />
        <Stat label="Cases / stories" value={`${c.cases} / ${c.stories}`} href="/cases" />
        <Stat label="Practice attempts" value={c.practice_attempts} hint={`${c.practice_sessions} sessions`} href="/practice" />
        <Stat label="Questions mastered" value={c.questions_mastered} href="/questions?mastery=mastered" />
        <Stat label="Documents" value={c.documents} hint={c.pending_review ? `${c.pending_review} items to review` : undefined} href="/import" />
        <Stat label="Key numbers" value={c.key_numbers} href="/metrics?tab=numbers" />
      </div>

      <div className="grid gap-5 lg:grid-cols-3">
        <Card title={<span className="flex items-center gap-1.5"><Lightbulb size={14} /> What to do next</span>} className="lg:col-span-2">
          {data.insights.length === 0 ? (
            <Empty title="No insights yet">Add interviews or practice a question — insights are computed only from your stored records.</Empty>
          ) : (
            <ul className="divide-y divide-border">
              {data.insights.map((i: any, idx: number) => (
                <li key={idx} className="flex items-center justify-between gap-3 py-2.5">
                  <div className="min-w-0">
                    <Markdown text={i.text} />
                    <div className="mt-0.5 flex gap-2 text-[11px] text-muted">
                      Based on {i.basis} {i.origin === "demo" && <Badge color="violet">from DEMO data</Badge>}
                      {i.origin === "all" && <span>(demo + real)</span>}
                    </div>
                  </div>
                  <Link href={insightHref(i.action)} className="flex shrink-0 items-center gap-1 text-xs font-medium text-accent">
                    Act <ArrowRight size={12} />
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </Card>
        <Card title="Recommended practice">
          {data.recommendations.length === 0 ? (
            <div className="text-sm text-muted">Nothing due. 🎉</div>
          ) : (
            <ul className="space-y-2">
              {data.recommendations.map((r: any) => (
                <li key={r.question_id}>
                  <Link href={`/practice?mode=${r.mode}&question_id=${r.question_id}`} className="block rounded-lg border border-border p-2.5 hover:bg-[#f7f7f5]">
                    <div className="text-sm">{r.title}</div>
                    <div className="mt-0.5 text-[11px] text-muted">{r.reason}</div>
                  </Link>
                </li>
              ))}
            </ul>
          )}
          {data.upcoming.length > 0 && (
            <div className="mt-4">
              <div className="mb-1.5 text-xs font-medium text-muted">Upcoming interviews</div>
              {data.upcoming.map((u: any) => (
                <Link key={u.id} href={`/prep/${u.id}`} className="flex items-center justify-between rounded-lg px-1 py-1.5 text-sm hover:bg-[#f7f7f5]">
                  <span>
                    {u.company} — {u.position} <OriginBadge origin={u.origin} />
                  </span>
                  <span className="text-xs text-muted">{fmtDate(u.date)}</span>
                </Link>
              ))}
            </div>
          )}
        </Card>
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        <Card title="Interview & practice performance (avg score / 5)">
          <TrendChart data={data.trends.performance} />
        </Card>
        <Card title="Competency heatmap (avg score by function)">
          <Heatmap data={data.heatmap} />
        </Card>
      </div>
      <div className="grid gap-5 lg:grid-cols-2">
        <Card title="Question categories">
          <SimpleBars data={data.trends.category_distribution} x="category" y="count" label="Questions" horizontal height={220} />
        </Card>
        <Card title="Question mastery">
          <SimpleBars data={mastery.map((m: any) => ({ ...m, status: m.status.replace("_", " ") }))} x="status" y="count" label="Questions" horizontal height={220} />
        </Card>
        <Card title="Practice activity (attempts per day)">
          <SimpleBars data={data.trends.activity} x="date" y="count" label="Attempts" height={200} />
        </Card>
        <Card title="Knowledge base growth (cumulative items)">
          <GrowthArea data={data.trends.knowledge_growth} />
        </Card>
      </div>
      <div className="grid gap-5">
        <Card title="Recently added knowledge">
          <ul className="divide-y divide-border text-sm">
            {data.recent.map((r: any) => (
              <li key={r.kind + r.id} className="flex items-center justify-between gap-2 py-1.5">
                <span className="truncate">
                  <Badge>{r.kind}</Badge> {r.title}
                </span>
                <span className="flex shrink-0 items-center gap-1.5 text-xs text-muted">
                  <OriginBadge origin={r.origin} /> {fmtDate(r.created_at)}
                </span>
              </li>
            ))}
          </ul>
        </Card>
      </div>
    </div>
  );
}
