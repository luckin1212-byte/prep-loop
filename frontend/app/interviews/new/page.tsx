"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { api } from "@/lib/api";
import { useOrigin, useTaxonomy } from "@/lib/hooks";
import { Button, Card, ErrorBox, Field, Input, PageHeader, Select, Tabs, Textarea } from "@/components/ui";

type FU = { question: string; answer: string };
type QA = { question: string; answer: string; interviewer_feedback?: string; follow_ups: FU[] };
const blank = (): QA => ({ question: "", answer: "", interviewer_feedback: "", follow_ups: [] });

export default function NewInterview() {
  const router = useRouter();
  const tax = useTaxonomy();
  const { origin } = useOrigin();
  const [meta, setMeta] = useState<any>({ company_name: "", position: "", job_function: "Product Management", industry: "", stage: "First Round",
    interview_date: new Date().toISOString().slice(0, 10), language: "en", interviewer: "", notes: "" });
  const [mode, setMode] = useState("manual");
  const [transcript, setTranscript] = useState("");
  const [qa, setQa] = useState<QA[]>([blank()]);
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const set = (k: string) => (e: any) => setMeta({ ...meta, [k]: e.target.value });

  async function submit() {
    setBusy(true);
    setErr(null);
    try {
      if (!meta.company_name) throw new Error("Company is required");
      const body: any = { ...meta, data_origin: origin === "demo" ? "demo" : "real" };
      if (mode === "transcript") body.transcript = transcript;
      if (mode === "manual") body.qa = qa.filter((x) => x.question.trim());
      const iv = await api.post("/interviews", body);
      if (mode === "file" && file) {
        const fd = new FormData();
        fd.append("file", file);
        await api.form(`/interviews/${iv.id}/upload`, fd);
      }
      if (mode !== "file" && (transcript.trim() || body.qa?.length)) {
        await api.post(`/interviews/${iv.id}/process`);
      }
      router.push(`/interviews/${iv.id}`);
    } catch (e: any) {
      setErr(e.message);
      setBusy(false);
    }
  }

  return (
    <div className="max-w-4xl">
      <PageHeader title="Add interview record" subtitle="Fill in the basics, then paste the transcript, upload a recording, or type the questions and your answers. Saved as REAL data unless the sidebar filter is set to Demo." />
      <div className="space-y-5">
        <Card title="Interview metadata">
          <div className="grid gap-3 md:grid-cols-3">
            <Field label="Company *"><Input value={meta.company_name} onChange={set("company_name")} /></Field>
            <Field label="Position"><Input value={meta.position} onChange={set("position")} /></Field>
            <Field label="Job function"><Select value={meta.job_function} onChange={set("job_function")} options={tax?.job_functions || []} /></Field>
            <Field label="Industry"><Input value={meta.industry} onChange={set("industry")} /></Field>
            <Field label="Stage"><Select value={meta.stage} onChange={set("stage")} options={["Recruiter Screen", "First Round", "Hiring Manager", "Case Interview", "Technical Screen", "Final Round", "Other"]} /></Field>
            <Field label="Date"><Input type="date" value={meta.interview_date} onChange={set("interview_date")} /></Field>
            <Field label="Language"><Select value={meta.language} onChange={set("language")} options={[{ value: "en", label: "English" }, { value: "zh", label: "Chinese" }, { value: "mixed", label: "Mixed" }]} /></Field>
            <Field label="Interviewer (optional)"><Input value={meta.interviewer} onChange={set("interviewer")} /></Field>
          </div>
          <div className="mt-3"><Field label="Notes"><Textarea rows={2} value={meta.notes} onChange={set("notes")} /></Field></div>
        </Card>
        <Card title="Content">
          <Tabs tabs={[{ key: "manual", label: "Type questions & answers" }, { key: "transcript", label: "Paste transcript" }, { key: "file", label: "Upload recording / document" }]} active={mode} onChange={setMode} />
          {mode === "transcript" && (
            <Field label="Transcript" hint="Use 'Interviewer:' / 'Candidate:' prefixes. Optional [mm:ss] timestamps are preserved.">
              <Textarea rows={14} value={transcript} onChange={(e) => setTranscript(e.target.value)} placeholder={"[00:00] Interviewer: Tell me about yourself.\n[00:05] Candidate: …"} className="font-mono text-xs" />
            </Field>
          )}
          {mode === "file" && (
            <div className="space-y-2">
              <input type="file" accept=".mp3,.wav,.m4a,.mp4,.txt,.docx,.pdf,.md" onChange={(e) => setFile(e.target.files?.[0] || null)} />
              <p className="text-xs text-muted">
                Audio/video is transcribed in the background by the configured provider (Settings). <b>Transcription with OpenAI sends the audio to an external API.</b> The original file is stored read-only.
              </p>
            </div>
          )}
          {mode === "manual" && (
            <div className="space-y-3">
              <p className="text-xs text-muted">Write the question as close to the interviewer&apos;s wording as you remember, and your answer as you actually gave it — not an improved version.</p>
              {qa.map((x, i) => {
                const up = (patch: Partial<QA>) => setQa(qa.map((y, j) => (j === i ? { ...y, ...patch } : y)));
                return (
                  <div key={i} className="space-y-2 rounded-lg border border-border p-3">
                    <div className="flex items-center justify-between text-xs font-medium text-muted">
                      Question {i + 1}
                      {qa.length > 1 && <button className="hover:text-[var(--critical)]" onClick={() => setQa(qa.filter((_, j) => j !== i))}>Remove</button>}
                    </div>
                    <Input placeholder="Question asked" value={x.question} onChange={(e) => up({ question: e.target.value })} />
                    <Textarea rows={3} placeholder="Your answer (as you gave it)" value={x.answer} onChange={(e) => up({ answer: e.target.value })} />
                    <Input placeholder="Interviewer reaction / feedback (optional)" value={x.interviewer_feedback} onChange={(e) => up({ interviewer_feedback: e.target.value })} />
                    {x.follow_ups.map((f, k) => (
                      <div key={k} className="ml-5 space-y-1.5 border-l-2 border-border pl-3">
                        <div className="flex items-center justify-between text-xs text-muted">
                          ↳ Follow-up {k + 1}
                          <button className="hover:text-[var(--critical)]" onClick={() => up({ follow_ups: x.follow_ups.filter((_, m) => m !== k) })}>Remove</button>
                        </div>
                        <Input placeholder="Follow-up question" value={f.question} onChange={(e) => up({ follow_ups: x.follow_ups.map((g, m) => (m === k ? { ...g, question: e.target.value } : g)) })} />
                        <Textarea rows={2} placeholder="Your answer" value={f.answer} onChange={(e) => up({ follow_ups: x.follow_ups.map((g, m) => (m === k ? { ...g, answer: e.target.value } : g)) })} />
                      </div>
                    ))}
                    <button className="ml-5 text-xs text-accent" onClick={() => up({ follow_ups: [...x.follow_ups, { question: "", answer: "" }] })}>+ Add follow-up</button>
                  </div>
                );
              })}
              <Button size="sm" onClick={() => setQa([...qa, blank()])}>+ Add question</Button>
            </div>
          )}
        </Card>
        <ErrorBox error={err} />
        <div className="flex gap-2">
          <Button variant="primary" onClick={submit} loading={busy}>Create & extract questions</Button>
          <Button variant="ghost" onClick={() => router.back()}>Cancel</Button>
        </div>
      </div>
    </div>
  );
}
