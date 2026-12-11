"use client";
import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { useApi, useLang, useOrigin } from "@/lib/hooks";
import { qs } from "@/lib/api";
import { caseCompleteness } from "@/components/CaseForm";
import { Card, ErrorBox, LinkButton, Loading, OriginBadge, Score, fmtDate } from "@/components/ui";

export default function Home() {
  const { origin } = useOrigin();
  const { lang } = useLang();
  const ivs = useApi<any[]>(`/interviews${qs({ origin, lang })}`);
  const groups = useApi<any[]>(`/review/groups${qs({ origin, lang })}`);
  const cases = useApi<any[]>(`/cases${qs({ origin })}`);
  if (ivs.error) return <ErrorBox error={`${ivs.error} — is the backend running on :8000?`} />;
  if (!ivs.data || !groups.data || !cases.data) return <Loading />;

  const weakest = [...groups.data].filter((g) => g.latest_score != null).sort((a, b) => a.latest_score - b.latest_score).slice(0, 5);
  const repeated = groups.data.filter((g) => g.times_asked > 1).sort((a, b) => b.times_asked - a.times_asked).slice(0, 5);
  const incomplete = cases.data.map((c) => ({ ...c, pct: caseCompleteness(c).pct })).filter((c) => c.pct < 100).sort((a, b) => a.pct - b.pct).slice(0, 5);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold tracking-tight">Interview review</h1>
        <p className="mt-1 text-sm text-muted">Log interviews → review each question across every time it was asked → turn your experience into a structured case bank.</p>
      </div>

      <div className="grid gap-4 md:grid-cols-3">
        <Step n={1} title="Interview records" stat={`${ivs.data.length} interviews`} body="Paste a transcript, upload a recording, or type Q&A. Questions and your answers are extracted and scored."
          href="/interviews" action={<LinkButton href="/interviews/new" variant="primary">+ Add interview</LinkButton>} />
        <Step n={2} title="Review by question" stat={`${groups.data.length} question groups`} body="Similar questions are grouped. See every answer you gave, the scores, follow-ups and recurring weaknesses."
          href="/review" action={<LinkButton href="/review">Start reviewing</LinkButton>} />
        <Step n={3} title="Case bank" stat={`${cases.data.length} cases`} body="Break each experience down section by section: context, your role, actions, decisions, results, lessons."
          href="/cases" action={<LinkButton href="/cases/new">+ New case</LinkButton>} />
      </div>

      <div className="grid gap-5 lg:grid-cols-3">
        <Card title="Weakest answers — review first">
          <GroupList items={weakest} empty="No scored answers yet." right={(g) => <Score value={g.latest_score} />} />
        </Card>
        <Card title="Asked most often">
          <GroupList items={repeated} empty="No question asked more than once yet." right={(g) => <span className="text-xs tabular-nums text-muted">×{g.times_asked}</span>} />
        </Card>
        <Card title="Cases to finish">
          {incomplete.length === 0 ? <p className="text-sm text-muted">{cases.data.length ? "All cases fully filled in." : "No cases yet."}</p> : (
            <ul className="divide-y divide-border">
              {incomplete.map((c) => (
                <li key={c.id} className="flex items-center justify-between gap-3 py-2 text-sm">
                  <Link href={`/cases/${c.id}`} className="min-w-0 truncate hover:text-accent">{c.title} <OriginBadge origin={c.data_origin} /></Link>
                  <span className="shrink-0 text-xs tabular-nums text-muted">{c.pct}% filled</span>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>

      {ivs.data.length > 0 && (
        <Card title="Recent interviews" actions={<Link href="/interviews" className="text-xs text-accent">All interviews</Link>}>
          <ul className="divide-y divide-border">
            {ivs.data.slice(0, 5).map((iv) => (
              <li key={iv.id} className="flex items-center justify-between gap-3 py-2 text-sm">
                <Link href={`/interviews/${iv.id}`} className="hover:text-accent">
                  <b className="font-medium">{iv.company_name}</b> <span className="text-muted">· {iv.position} · {iv.stage}</span> <OriginBadge origin={iv.data_origin} />
                </Link>
                <span className="flex shrink-0 items-center gap-4 text-xs text-muted">
                  {iv.question_count} questions <Score value={iv.avg_score} /> {fmtDate(iv.interview_date)}
                </span>
              </li>
            ))}
          </ul>
        </Card>
      )}
    </div>
  );
}

function Step({ n, title, stat, body, href, action }: { n: number; title: string; stat: string; body: string; href: string; action: React.ReactNode }) {
  return (
    <div className="flex flex-col rounded-xl border border-border bg-surface p-5">
      <div className="flex items-center gap-2.5">
        <span className="flex h-6 w-6 items-center justify-center rounded-full bg-[#1c5cab] text-xs font-semibold text-white">{n}</span>
        <Link href={href} className="font-semibold hover:text-accent">{title}</Link>
      </div>
      <div className="mt-3 text-2xl font-semibold tabular-nums">{stat.split(" ")[0]} <span className="text-sm font-normal text-muted">{stat.split(" ").slice(1).join(" ")}</span></div>
      <p className="mt-2 flex-1 text-sm text-[#52514e]">{body}</p>
      <div className="mt-4">{action}</div>
    </div>
  );
}

function GroupList({ items, empty, right }: { items: any[]; empty: string; right: (g: any) => React.ReactNode }) {
  if (!items.length) return <p className="text-sm text-muted">{empty}</p>;
  return (
    <ul className="divide-y divide-border">
      {items.map((g) => (
        <li key={g.key} className="flex items-center justify-between gap-3 py-2 text-sm">
          <Link href={`/review?g=${g.key}`} className="min-w-0 hover:text-accent">
            <span className="line-clamp-1">{g.name}</span>
            <span className="text-xs text-muted">{g.category}</span>
          </Link>
          <span className="flex shrink-0 items-center gap-1">{right(g)} <ArrowRight size={12} className="text-muted" /></span>
        </li>
      ))}
    </ul>
  );
}
