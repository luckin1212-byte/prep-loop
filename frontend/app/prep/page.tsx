"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { api, qs } from "@/lib/api";
import { useApi, useOrigin, useTaxonomy } from "@/lib/hooks";
import { Button, Card, Empty, ErrorBox, Field, Input, Loading, OriginBadge, PageHeader, Select, Textarea, fmtDate } from "@/components/ui";

export default function Prep() {
  const router = useRouter();
  const { origin } = useOrigin();
  const tax = useTaxonomy();
  const jds = useApi<any[]>(`/jds${qs({ origin })}`);
  const [f, setF] = useState<any>({ company: "", position: "", job_function: "", interview_date: "", raw_text: "" });
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  async function create() {
    setBusy(true);
    setErr(null);
    try {
      const fd = new FormData();
      Object.entries(f).forEach(([k, v]) => fd.append(k, String(v)));
      fd.append("data_origin", origin === "demo" ? "demo" : "real");
      if (file) fd.append("file", file);
      const jd = await api.form("/jds", fd);
      const pack = await api.post(`/jds/${jd.id}/pack`);
      router.push(`/prep/pack/${pack.id}`);
    } catch (e: any) {
      setErr(e.message);
      setBusy(false);
    }
  }

  return (
    <div className="space-y-5">
      <PageHeader title="Interview Preparation" subtitle="Paste or upload a job description → requirements are matched to your verified cases → a saved preparation workspace." />
      <Card title="New job description">
        <div className="grid gap-3 md:grid-cols-4">
          <Field label="Company"><Input value={f.company} onChange={(e) => setF({ ...f, company: e.target.value })} /></Field>
          <Field label="Position"><Input value={f.position} onChange={(e) => setF({ ...f, position: e.target.value })} /></Field>
          <Field label="Function (optional)"><Select value={f.job_function} onChange={(e) => setF({ ...f, job_function: e.target.value })} options={tax?.job_functions || []} placeholder="Auto-detect" /></Field>
          <Field label="Interview date"><Input type="date" value={f.interview_date} onChange={(e) => setF({ ...f, interview_date: e.target.value })} /></Field>
        </div>
        <div className="mt-3"><Field label="Job description text"><Textarea rows={8} value={f.raw_text} onChange={(e) => setF({ ...f, raw_text: e.target.value })} placeholder="Paste the full JD…" /></Field></div>
        <div className="mt-2 flex items-center gap-3 text-sm">
          <span className="text-muted">or upload PDF/DOCX:</span>
          <input type="file" accept=".pdf,.docx,.txt,.md" onChange={(e) => setFile(e.target.files?.[0] || null)} />
        </div>
        <ErrorBox error={err} />
        <Button variant="primary" className="mt-3" loading={busy} onClick={create}>Analyze & build preparation pack</Button>
      </Card>
      <Card title="Interview workspaces">
        {jds.loading && !jds.data ? <Loading /> : !jds.data?.length ? <Empty title="No job descriptions yet" /> : (
          <ul className="divide-y divide-border">
            {jds.data.map((j) => (
              <li key={j.id} className="flex items-center justify-between gap-3 py-2.5">
                <div>
                  <Link href={`/prep/${j.id}`} className="font-medium hover:text-accent">{j.company || "Company"} — {j.position || "Role"}</Link> <OriginBadge origin={j.data_origin} />
                  <div className="text-xs text-muted">{j.job_function} · {j.seniority} {j.interview_date && `· interview ${fmtDate(j.interview_date)}`}</div>
                </div>
                <div className="flex gap-2 text-sm">
                  {j.packs[0] && <Link className="text-accent" href={`/prep/pack/${j.packs[0].id}`}>Open latest pack</Link>}
                </div>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
}
