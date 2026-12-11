"use client";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import { EvaluationView } from "@/components/Review";
import { Badge, Button, Card, Empty, ErrorBox, KV, Loading, MasteryBadge, OriginBadge, PageHeader, Score, Tabs, Textarea, fmtDate, fmtTs } from "@/components/ui";

export default function InterviewDetail() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const { data, error, loading, reload } = useApi<any>(`/interviews/${id}`);
  const [tab, setTab] = useState("questions");
  const [busy, setBusy] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState("");
  const [open, setOpen] = useState<string | null>(null);
  const [job, setJob] = useState<any>(null);

  useEffect(() => {
    if (!job || job.status === "done" || job.status === "failed") return;
    const t = setTimeout(async () => {
      const j = await api.get(`/jobs/${job.id}`);
      setJob(j);
      if (j.status === "done") reload();
    }, 1500);
    return () => clearTimeout(t);
  }, [job, reload]);

  async function run(label: string, fn: () => Promise<any>) {
    setBusy(label);
    setErr(null);
    try {
      await fn();
      await reload();
    } catch (e: any) {
      setErr(e.message);
    } finally {
      setBusy(null);
    }
  }

  if (loading && !data) return <Loading />;
  if (error || !data) return <ErrorBox error={error} />;
  const main = data.questions.filter((q: any) => !q.is_follow_up);
  const fups = (pid: string) => data.questions.filter((q: any) => q.parent_instance_id === pid);
  const segments = data.transcript?.segments || [];

  const pending = data.notes?.includes("[auto-import: needs review]");
  return (
    <div>
      {pending && (
        <div className="mb-4 flex flex-wrap items-center gap-3 rounded-xl border border-amber-300 bg-amber-50 p-3 text-sm">
          <span className="font-semibold text-amber-900">Auto-imported · needs review</span>
          <span className="text-amber-900/80">Check that the company, round and question split are correct.</span>
          <Button size="sm" variant="primary" onClick={async () => {
            await api.patch(`/interviews/${id}`, { notes: data.notes.replace(/\n?\[auto-import: needs review\][^\n]*/, "") });
            reload();
          }}>Looks right</Button>
          <span className="text-xs text-amber-900/70">Not an interview or wrong? Use Delete (top right).</span>
        </div>
      )}
      <PageHeader
        title={`${data.company_name} — ${data.position || "Interview"}`}
        subtitle={
          <span className="flex flex-wrap items-center gap-2">
            <OriginBadge origin={data.data_origin} /> {data.job_function} · {data.stage} · {fmtDate(data.interview_date)} · {data.language}
            {data.summary && <span>· {data.summary}</span>}
          </span>
        }
        actions={
          <>
            <Button onClick={() => run("process", () => api.post(`/interviews/${id}/process`))} loading={busy === "process"} disabled={!data.transcript}>
              Extract questions
            </Button>
            <Button variant="primary" onClick={() => run("eval", () => api.post(`/interviews/${id}/evaluate`))} loading={busy === "eval"} disabled={!data.questions.length}>
              Run AI review
            </Button>
            <Button variant="danger" onClick={async () => { if (confirm("Delete this interview and its extracted questions' instances? The original file stays in Knowledge Import.")) { await api.del(`/interviews/${id}`); router.push("/interviews"); } }}>
              Delete
            </Button>
          </>
        }
      />
      <ErrorBox error={err} />
      {job && <div className="mb-3 rounded-lg bg-[#f1f0ec] px-3 py-2 text-sm">Job: {job.job_type} — {job.status} {job.message} {job.error && <span className="text-[#a12b2b]">{job.error}</span>}</div>}
      <Tabs
        tabs={[
          { key: "questions", label: `Questions & review (${data.questions.length})` },
          { key: "transcript", label: "Transcript" },
          { key: "info", label: "Details" },
        ]}
        active={tab}
        onChange={setTab}
      />
      {tab === "questions" &&
        (main.length === 0 ? (
          <Empty title="No questions extracted yet">{data.transcript ? "Click “Extract questions”." : "Add a transcript or upload audio first (Transcript tab)."}</Empty>
        ) : (
          <div className="space-y-3">
            {main.map((q: any, i: number) => (
              <QuestionBlock key={q.id} q={q} idx={i + 1} followUps={fups(q.id)} open={open} setOpen={setOpen} onChanged={reload} />
            ))}
          </div>
        ))}
      {tab === "transcript" && (
        <Card
          title={`Transcript v${data.transcript?.version ?? "–"} (${data.transcript?.provider ?? "none"})`}
          actions={
            <div className="flex gap-2">
              <label className="cursor-pointer text-xs text-accent">
                Upload audio/transcript
                <input
                  type="file"
                  className="hidden"
                  accept=".mp3,.wav,.m4a,.mp4,.txt,.docx,.pdf,.md"
                  onChange={async (e) => {
                    const f = e.target.files?.[0];
                    if (!f) return;
                    const fd = new FormData();
                    fd.append("file", f);
                    try {
                      const r = await api.form(`/interviews/${id}/upload`, fd);
                      if (r.job) setJob(r.job);
                      reload();
                    } catch (er: any) {
                      setErr(er.message);
                    }
                  }}
                />
              </label>
              <Button size="sm" onClick={() => { setDraft(data.transcript?.text || ""); setEditing(!editing); }}>{editing ? "Cancel" : "Correct transcript"}</Button>
            </div>
          }
        >
          {editing ? (
            <div className="space-y-2">
              <Textarea rows={18} value={draft} onChange={(e) => setDraft(e.target.value)} className="font-mono text-xs" />
              <p className="text-xs text-muted">Saving creates a new version; earlier versions (and the original file) are kept. Fix speaker labels as “Interviewer:” / “Candidate:”.</p>
              <Button variant="primary" size="sm" onClick={() => run("save", async () => { await api.post(`/interviews/${id}/transcript`, { text: draft, note: "manual correction" }); setEditing(false); })}>
                Save as new version
              </Button>
            </div>
          ) : segments.length ? (
            <div className="space-y-1.5">
              {segments.map((s: any, i: number) => (
                <div key={i} className="grid grid-cols-[48px_100px_1fr] gap-2 text-sm">
                  <span className="text-xs tabular-nums text-muted">{fmtTs(s.start)}</span>
                  <span className={s.role === "interviewer" ? "font-medium text-[#1c5cab]" : "font-medium text-[#3d3c39]"}>{s.speaker || s.role}</span>
                  <span>{s.text}</span>
                </div>
              ))}
            </div>
          ) : (
            <Empty title="No transcript">Upload audio or a transcript, or paste one via “Correct transcript”.</Empty>
          )}
          {data.transcript_versions.length > 1 && (
            <div className="mt-4 border-t border-border pt-3 text-xs">
              <b>Versions:</b>{" "}
              {data.transcript_versions.map((v: any) => (
                <button key={v.id} className={`mr-2 ${v.id === data.current_transcript_id ? "font-semibold" : "text-accent"}`} onClick={() => run("act", () => api.post(`/interviews/${id}/transcript/${v.id}/activate`))}>
                  v{v.version} ({v.provider}{v.note ? `, ${v.note}` : ""})
                </button>
              ))}
            </div>
          )}
        </Card>
      )}
      {tab === "info" && (
        <Card>
          <KV k="Company" v={data.company_name} />
          <KV k="Position" v={data.position} />
          <KV k="Industry" v={data.industry} />
          <KV k="Interviewer" v={data.interviewer} />
          <KV k="Notes" v={data.notes} />
          <KV k="Outcome" v={data.outcome} />
          <KV k="Source file" v={data.source_file ? <Link className="text-accent" href={`/import/${data.source_file.id}`}>{data.source_file.filename}</Link> : null} />
        </Card>
      )}
    </div>
  );
}

function QuestionBlock({ q, idx, followUps, open, setOpen, onChanged }: any) {
  const orig = q.answers.find((a: any) => a.version_type === "original");
  const improved = q.answers.find((a: any) => a.version_type === "ai_improved");
  const isOpen = open === q.id;
  return (
    <Card pad={false}>
      <button className="flex w-full items-start justify-between gap-3 px-4 py-3 text-left" onClick={() => setOpen(isOpen ? null : q.id)}>
        <div>
          <div className="text-xs text-muted">
            Q{idx} {q.ts_start != null && `· ${fmtTs(q.ts_start)}`} · {q.question?.category} › {q.question?.subcategory}
          </div>
          <div className="font-medium">{q.original_text}</div>
          {q.question && q.question.text !== q.original_text && <div className="text-xs text-muted">Normalized: {q.question.text}</div>}
        </div>
        <div className="flex shrink-0 items-center gap-2">
          {q.answer_completeness && <Badge color={q.answer_completeness === "complete" ? "green" : q.answer_completeness === "partial" ? "amber" : "red"}>{q.answer_completeness}</Badge>}
          <Score value={orig?.overall_score} />
        </div>
      </button>
      {isOpen && (
        <div className="space-y-4 border-t border-border px-4 py-4">
          <div>
            <h4 className="mb-1 text-xs font-semibold uppercase tracking-wide text-muted">Your original answer (preserved verbatim)</h4>
            <p className="whitespace-pre-wrap rounded-lg bg-[#f7f7f5] p-3 text-sm">{orig?.text || <i className="text-muted">No answer captured</i>}</p>
          </div>
          {q.interviewer_feedback && <p className="text-sm"><b>Interviewer feedback:</b> {q.interviewer_feedback}</p>}
          {followUps.length > 0 && (
            <div>
              <h4 className="mb-1 text-xs font-semibold uppercase tracking-wide text-muted">Follow-up questions</h4>
              {followUps.map((f: any) => {
                const fa = f.answers.find((a: any) => a.version_type === "original");
                return (
                  <div key={f.id} className="mb-2 border-l-2 border-[#cde2fb] pl-3 text-sm">
                    <div className="font-medium">↳ {f.original_text} <Score value={fa?.overall_score} /></div>
                    <div className="text-[#52514e]">{fa?.text}</div>
                  </div>
                );
              })}
            </div>
          )}
          {orig?.evaluation ? <EvaluationView ev={orig.evaluation} /> : <p className="text-sm text-muted">Not reviewed yet — click “Run AI review”.</p>}
          <div className="flex flex-wrap gap-2 border-t border-border pt-3">
            {q.question && <Link className="text-sm text-accent" href={`/questions/${q.question.id}`}>Open in Question Bank →</Link>}
            {q.question && <Link className="text-sm text-accent" href={`/practice?mode=weakness&question_id=${q.question.id}`}>Practice this question →</Link>}
            {orig && <button className="text-sm text-accent" onClick={async () => { await api.post(`/answers/${orig.id}/evaluate`); onChanged(); }}>Re-evaluate</button>}
            {improved && <button className="text-sm text-accent" onClick={async () => { await api.post(`/answers/${improved.id}/preferred`); onChanged(); }}>Set improved as Final Preferred</button>}
            {q.question && <MasteryBadge status={q.question.mastery_status} />}
          </div>
        </div>
      )}
    </Card>
  );
}
