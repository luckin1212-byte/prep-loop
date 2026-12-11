"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api, qs } from "@/lib/api";
import { useApi, useEffectiveOrigin, useOrigin } from "@/lib/hooks";
import { Badge, Button, Card, ErrorBox, Loading, OriginBadge, PageHeader, Score, Select, cx, fmtDate } from "@/components/ui";

const MODES: { key: string; title: string; desc: string }[] = [
  { key: "weakness", title: "Weakness-Based", desc: "Your weakest / overdue questions, with variations once you've practised them." },
  { key: "high_frequency", title: "High-Frequency", desc: "Questions that recur most across companies." },
  { key: "thinking", title: "Thinking Framework", desc: "Always Socratic: find the question behind the question, then structure." },
  { key: "follow_up", title: "Follow-up Challenge", desc: "Answer, then face increasingly hard follow-ups." },
  { key: "cross_role", title: "Cross-Role Transfer", desc: "Retell one experience from Marketing, Product, Growth and Strategy angles." },
  { key: "mock", title: "Mock Interview", desc: "A full sequence of questions for a chosen JD." },
  { key: "case_recall", title: "Case Recall", desc: "Recall context, role, strategy, results and metrics from memory." },
  { key: "metrics_recall", title: "Metrics Recall", desc: "Definitions, formulas, interpretation and related metrics." },
  { key: "framework", title: "Framework Application", desc: "Pick and apply the right framework to a business problem." },
];

export default function PracticeHome() {
  const router = useRouter();
  const { origin } = useOrigin();
  const effOrigin = useEffectiveOrigin() || "demo";
  const [mode, setMode] = useState("weakness");
  const [socratic, setSocratic] = useState(true);
  const [params, setParams] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const sessions = useApi<any[]>(`/practice/sessions${qs({ origin })}`);
  const queue = useApi<any[]>(`/practice/review-queue${qs({ origin })}`);
  const cases = useApi<any[]>(`/cases${qs({ origin: effOrigin })}`);
  const jds = useApi<any[]>(`/jds${qs({ origin: effOrigin })}`);
  const tracked = new Set(["question_id", "case_id", "jd_id", "metric_id", "framework_id"]);

  useEffect(() => {
    const p = new URLSearchParams(window.location.search);
    if (p.get("mode")) setMode(p.get("mode")!);
    const ps: Record<string, string> = {};
    p.forEach((v, k) => { if (tracked.has(k)) ps[k] = v; });
    setParams(ps);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function start() {
    setBusy(true);
    setErr(null);
    try {
      const s = await api.post("/practice/sessions", { mode, socratic, origin: effOrigin, ...params });
      router.push(`/practice/${s.id}`);
    } catch (e: any) {
      setErr(e.message);
      setBusy(false);
    }
  }

  return (
    <div className="space-y-5">
      <PageHeader title="Practice Studio" subtitle="Train thinking, not memorization. Socratic mode guides your reasoning before any model answer is shown." />
      <div className="grid gap-3 md:grid-cols-3">
        {MODES.map((m) => (
          <button key={m.key} onClick={() => setMode(m.key)} className={cx("rounded-xl border bg-surface p-3.5 text-left transition", mode === m.key ? "border-accent ring-2 ring-[#cde2fb]" : "border-border hover:border-[#c9c8c2]")}>
            <div className="font-medium">{m.title}</div>
            <div className="mt-0.5 text-xs text-muted">{m.desc}</div>
          </button>
        ))}
      </div>
      <Card>
        <div className="flex flex-wrap items-end gap-4">
          {["weakness", "high_frequency", "follow_up", "cross_role", "framework"].includes(mode) && (
            <label className="flex items-center gap-2 text-sm">
              <input type="checkbox" checked={socratic} onChange={(e) => setSocratic(e.target.checked)} /> Socratic mode (default) — uncheck for Direct Answer mode
            </label>
          )}
          {["cross_role", "case_recall"].includes(mode) && (
            <div className="w-80"><Select value={params.case_id || ""} onChange={(e) => setParams({ ...params, case_id: e.target.value })} options={(cases.data || []).map((c) => ({ value: c.id, label: c.title }))} placeholder="Auto-pick a case" /></div>
          )}
          {mode === "mock" && (
            <div className="w-80"><Select value={params.jd_id || ""} onChange={(e) => setParams({ ...params, jd_id: e.target.value })} options={(jds.data || []).map((j) => ({ value: j.id, label: `${j.company} — ${j.position}` }))} placeholder="General mock (no JD)" /></div>
          )}
          {params.question_id && <Badge color="blue">Specific question selected</Badge>}
          <Button variant="primary" loading={busy} onClick={start}>Start {MODES.find((m) => m.key === mode)?.title} session</Button>
          <span className="text-xs text-muted">Using {effOrigin === "real" ? "your real" : "demo"} data</span>
        </div>
        <ErrorBox error={err} />
      </Card>
      <div className="grid gap-5 lg:grid-cols-2">
        <Card title="Spaced-repetition queue">
          {queue.loading && !queue.data ? <Loading /> : !queue.data?.length ? <p className="text-sm text-muted">Nothing scheduled yet. Practise a question to start its review schedule.</p> : (
            <ul className="divide-y divide-border text-sm">
              {queue.data.map((r) => (
                <li key={r.id} className="flex items-center justify-between gap-2 py-2">
                  <span className="min-w-0">
                    <Badge>{r.item_type}</Badge> {r.item_type === "question" ? <Link className="hover:text-accent" href={`/questions/${r.item_id}?practice=1`}>{r.title}</Link> : r.title}
                  </span>
                  <span className="flex shrink-0 items-center gap-1.5 text-xs">
                    {r.mastered && <Badge color="green">mastered</Badge>}
                    <Badge color={r.due ? "red" : "gray"}>{r.due ? "due" : fmtDate(r.next_review)}</Badge>
                    <span className="text-muted">streak {r.success_streak}{r.variation_success ? " · variation ✓" : ""}</span>
                  </span>
                </li>
              ))}
            </ul>
          )}
          <p className="mt-2 text-[11px] text-muted">Intervals: weak 1d · needs improvement 2–3d · good 5–7d · strong 14d · mastered 30d. Mastery needs 3 consecutive good/strong attempts including one variation.</p>
        </Card>
        <Card title="Recent sessions">
          {sessions.loading && !sessions.data ? <Loading /> : (
            <ul className="divide-y divide-border text-sm">
              {(sessions.data || []).slice(0, 15).map((s) => (
                <li key={s.id} className="flex items-center justify-between py-2">
                  <Link href={`/practice/${s.id}`} className="hover:text-accent">{s.title}</Link>
                  <span className="flex items-center gap-2 text-xs text-muted"><OriginBadge origin={s.data_origin} />{s.attempts} attempts · {fmtDate(s.created_at)} <Badge color={s.status === "completed" ? "green" : "blue"}>{s.status}</Badge></span>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>
    </div>
  );
}
