"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api, qs } from "@/lib/api";
import { useApi, useOrigin, useTaxonomy } from "@/lib/hooks";
import { ReviewQueue } from "@/components/ReviewQueue";
import { Badge, Button, Card, Empty, ErrorBox, Field, Input, Loading, OriginBadge, PageHeader, Select, Tabs, Textarea, fmtDate } from "@/components/ui";

const ST: Record<string, any> = { uploaded: "gray", processing: "blue", extracted: "blue", needs_review: "amber", approved: "green", failed: "red" };

export default function ImportPage() {
  const { origin } = useOrigin();
  const tax = useTaxonomy();
  const [tab, setTab] = useState("upload");
  const [cat, setCat] = useState("Project Experiences");
  const [company, setCompany] = useState("");
  const [project, setProject] = useState("");
  const [files, setFiles] = useState<FileList | null>(null);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<any[] | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const list = useApi<any[]>(`/import/files${qs({ origin })}`);
  const jobs = useApi<any[]>("/jobs");
  const integrations = useApi<any[]>("/import/integrations");

  // poll while jobs are running
  useEffect(() => {
    if (!jobs.data?.some((j) => j.status === "queued" || j.status === "running")) return;
    const t = setTimeout(() => { jobs.reload(); list.reload(); }, 1500);
    return () => clearTimeout(t);
  }, [jobs.data]); // eslint-disable-line react-hooks/exhaustive-deps

  async function upload() {
    if (!files?.length) return;
    setBusy(true);
    setErr(null);
    try {
      const fd = new FormData();
      Array.from(files).forEach((f) => fd.append("files", f));
      fd.append("category", cat);
      if (company) fd.append("company", company);
      if (project) fd.append("project", project);
      fd.append("data_origin", origin === "demo" ? "demo" : "real");
      setResult(await api.form("/import/upload", fd));
      jobs.reload();
      list.reload();
    } catch (e: any) {
      setErr(e.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <PageHeader title="Knowledge Import" subtitle="Bulk-import your historical materials. Originals are stored read-only; every extracted item keeps its source location and needs your review." />
      <Tabs tabs={[{ key: "upload", label: "Upload" }, { key: "files", label: `Documents (${list.data?.length ?? "…"})` }, { key: "review", label: "Review queue" }, { key: "jobs", label: "Jobs" }]} active={tab} onChange={setTab} />
      {tab === "upload" && (
        <div className="grid gap-5 lg:grid-cols-3">
          <Card title="Upload files" className="lg:col-span-2">
            <div className="grid gap-3 md:grid-cols-3">
              <Field label="Category"><Select value={cat} onChange={(e) => setCat(e.target.value)} options={tax?.import_categories || []} /></Field>
              <Field label="Company (optional)"><Input value={company} onChange={(e) => setCompany(e.target.value)} /></Field>
              <Field label="Project (optional)"><Input value={project} onChange={(e) => setProject(e.target.value)} /></Field>
            </div>
            <div className="mt-4 rounded-xl border-2 border-dashed border-border p-6 text-center">
              <input type="file" multiple onChange={(e) => setFiles(e.target.files)} accept=".pdf,.docx,.pptx,.xlsx,.csv,.txt,.md,.html,.mp3,.wav,.m4a,.mp4,.doc,.ppt,.xls" />
              <p className="mt-2 text-xs text-muted">PDF, DOCX, PPTX, XLSX, CSV, TXT, Markdown, HTML, MP3/WAV/M4A/MP4. Legacy .doc/.ppt/.xls: re-save as the x-format.</p>
            </div>
            <Button variant="primary" className="mt-3" loading={busy} disabled={!files?.length} onClick={upload}>Upload & process</Button>
            <ErrorBox error={err} />
            {result && (
              <ul className="mt-3 space-y-1 text-sm">
                {result.map((r, i) => (
                  <li key={i}>{r.error ? <span className="text-[#a12b2b]">✗ {r.filename}: {r.error}</span> : <>✓ <Link className="text-accent" href={`/import/${r.source_file.id}`}>{r.source_file.filename}</Link> — job {r.job.status}{r.duplicate_of && <Badge color="amber">duplicate of an existing file</Badge>}</>}</li>
                ))}
              </ul>
            )}
            <p className="mt-3 text-xs text-muted">
              Extraction uses the configured AI provider when one is set (content is then sent to that external API — see Settings); otherwise an offline extractor runs locally.
              Avoid uploading confidential company material you're not authorized to process.
            </p>
          </Card>
          <Card title="Other sources">
            {(integrations.data || []).map((i) => (
              <div key={i.id} className="mb-3 text-sm">
                <div className="font-medium">{i.name} <Badge color={i.status === "manual" ? "blue" : "gray"}>{i.status.replace("_", " ")}</Badge></div>
                <p className="text-xs text-muted">{i.note}</p>
              </div>
            ))}
            <PasteNote onDone={() => { list.reload(); jobs.reload(); }} cat={cat} />
          </Card>
        </div>
      )}
      {tab === "files" && (list.loading && !list.data ? <Loading /> : !list.data?.length ? <Empty title="No documents imported yet" /> : (
        <Card pad={false}>
          <table className="w-full text-sm">
            <thead className="text-left text-xs text-muted"><tr className="border-b border-border"><th className="px-4 py-2 font-medium">File</th><th className="font-medium">Category</th><th className="font-medium">Chunks</th><th className="font-medium">Pending review</th><th className="font-medium">Status</th><th className="font-medium">Added</th></tr></thead>
            <tbody>
              {list.data.map((f) => (
                <tr key={f.id} className="border-b border-border last:border-0">
                  <td className="px-4 py-2"><Link className="hover:text-accent" href={`/import/${f.id}`}>{f.filename}</Link> <OriginBadge origin={f.data_origin} /> {f.duplicate_of && <Badge color="amber">duplicate</Badge>}</td>
                  <td className="text-xs">{f.category}</td>
                  <td className="tabular-nums">{f.chunks}</td>
                  <td className="tabular-nums">{f.pending}</td>
                  <td><Badge color={ST[f.status]}>{f.status.replace("_", " ")}</Badge></td>
                  <td className="text-xs text-muted">{fmtDate(f.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      ))}
      {tab === "review" && <ReviewQueue origin={origin} />}
      {tab === "jobs" && (
        <Card pad={false}>
          <table className="w-full text-sm">
            <tbody>
              {(jobs.data || []).map((j) => (
                <tr key={j.id} className="border-b border-border last:border-0">
                  <td className="px-4 py-2">{j.job_type}</td>
                  <td><Badge color={j.status === "done" ? "green" : j.status === "failed" ? "red" : "blue"}>{j.status}</Badge></td>
                  <td className="text-xs">{j.message} {j.error && <span className="text-[#a12b2b]">{j.error}</span>}</td>
                  <td className="text-xs">{j.external_ai && <Badge color="amber">external AI</Badge>}</td>
                  <td className="text-xs text-muted">{fmtDate(j.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
}

function PasteNote({ onDone, cat }: { onDone: () => void; cat: string }) {
  const [t, setT] = useState("");
  const [title, setTitle] = useState("");
  return (
    <div className="mt-4 border-t border-border pt-3">
      <div className="mb-1 text-sm font-medium">Paste a note (e.g. from Apple Notes)</div>
      <Input placeholder="Title" value={title} onChange={(e) => setTitle(e.target.value)} className="mb-2" />
      <Textarea rows={4} value={t} onChange={(e) => setT(e.target.value)} />
      <Button size="sm" className="mt-2" disabled={!t.trim()} onClick={async () => {
        const fd = new FormData();
        fd.append("files", new File([t], `${(title || "note").replace(/[^\w -]/g, "")}.md`, { type: "text/markdown" }));
        fd.append("category", cat);
        fd.append("data_origin", "real");
        await api.form("/import/upload", fd);
        setT(""); setTitle(""); onDone();
      }}>Import note</Button>
    </div>
  );
}
