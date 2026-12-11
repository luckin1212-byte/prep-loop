"use client";
import { useState } from "react";
import { api } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import { Badge, Button, Card, ErrorBox, Field, Input, KV, Loading, PageHeader, Select, fmtDate } from "@/components/ui";

export default function Settings() {
  const s = useApi<any>("/settings");
  const stats = useApi<any>("/data/stats");
  const log = useApi<any[]>("/ai-log");
  const [msg, setMsg] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [confirmText, setConfirmText] = useState("");
  async function act(label: string, fn: () => Promise<any>) {
    setBusy(label);
    setMsg(null);
    try {
      const r = await fn();
      setMsg(`${label}: done ${r ? "— " + JSON.stringify(r).slice(0, 300) : ""}`);
      s.reload(); stats.reload(); log.reload();
    } catch (e: any) {
      setMsg(`${label} failed: ${e.message}`);
    } finally {
      setBusy(null);
    }
  }
  if (s.loading && !s.data) return <Loading />;
  if (s.error) return <ErrorBox error={s.error} />;
  const d = s.data;
  const totals = Object.values(stats.data || {}).reduce((acc: any, v: any) => ({ demo: acc.demo + (v.demo || 0), real: acc.real + (v.real || 0) }), { demo: 0, real: 0 }) as any;
  return (
    <div className="space-y-5">
      <PageHeader title="Settings" subtitle="AI providers, privacy, demo data and backups." />
      {msg && <div className="rounded-lg bg-[#f1f0ec] px-3 py-2 text-sm">{msg}</div>}
      <div className="grid gap-5 lg:grid-cols-2">
        <Card title="AI providers">
          <div className="grid gap-3 md:grid-cols-3">
            <Field label="LLM provider"><Select value={d.ai_provider} onChange={(e) => act("Switch LLM", () => api.patch("/settings", { ai_provider: e.target.value }))} options={["anthropic", "openai", "local"]} /></Field>
            <Field label="Embeddings"><Select value={d.embedding_provider.startsWith("local") ? "local" : "openai"} onChange={(e) => act("Switch embeddings", () => api.patch("/settings", { embedding_provider: e.target.value }))} options={["local", "openai"]} /></Field>
            <Field label="Transcription"><Select value={d.transcription_provider} onChange={(e) => act("Switch transcription", () => api.patch("/settings", { transcription_provider: e.target.value }))} options={["openai", "faster_whisper", "none"]} /></Field>
          </div>
          <div className="mt-3">
            <KV k="Active LLM" v={<>{d.llm_active} · {d.llm_model} {d.llm_external ? <Badge color="amber">external API</Badge> : <Badge color="green">offline</Badge>}</>} />
            <KV k="Embedding model" v={<>{d.embedding_provider} {d.embedding_external ? <Badge color="amber">external API</Badge> : <Badge color="green">offline</Badge>}</>} />
            <KV k="Anthropic key" v={d.anthropic_key_set ? <Badge color="green">set via env</Badge> : <Badge>not set</Badge>} />
            <KV k="OpenAI key" v={d.openai_key_set ? <Badge color="green">set via env</Badge> : <Badge>not set</Badge>} />
          </div>
          <p className="mt-2 text-xs text-muted">API keys are read only from environment variables (<code>.env</code>), never entered or stored through this UI. Without a key the app uses the offline heuristic coach. Provider switches here last until the backend restarts; set <code>AI_PROVIDER</code> in <code>.env</code> to persist. Changing the embedding provider requires “Rebuild search index”.</p>
        </Card>
        <Card title="What leaves this machine">
          <table className="w-full text-sm">
            <tbody>
              {d.external_operations.map((o: any) => (
                <tr key={o.operation} className="border-b border-border last:border-0">
                  <td className="py-2 pr-2">{o.operation}</td>
                  <td>{o.external ? <Badge color="amber">sent to {o.provider}</Badge> : <Badge color="green">local only</Badge>}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="mt-2 text-xs text-muted">AI calls logged: {d.ai_calls.total} ({d.ai_calls.external} external). Original files are never sent anywhere except for audio transcription with an external provider.</p>
        </Card>
      </div>
      <div className="grid gap-5 lg:grid-cols-2">
        <Card title="Demo data">
          <p className="text-sm">Demo records: <b>{totals.demo}</b> · Real records: <b>{totals.real}</b></p>
          <p className="mt-1 text-xs text-muted">Demo data is fictional and stored with <code>data_origin = demo</code>. Reset and delete never touch real records. General metric/framework definitions are reference knowledge (not personal) and are kept.</p>
          <div className="mt-3 flex gap-2">
            <Button loading={busy === "Reset demo data"} onClick={() => act("Reset demo data", () => api.post("/demo/reset"))}>Reset demo data</Button>
            <Button variant="danger" loading={busy === "Delete demo data"} onClick={() => confirm("Delete all demo records? Real data is unaffected.") && act("Delete demo data", () => api.post("/demo/delete"))}>Delete demo data</Button>
          </div>
        </Card>
        <Card title="Backup, export & maintenance">
          <div className="flex flex-wrap gap-2">
            <a className="inline-flex h-9 items-center rounded-lg border border-border bg-surface px-3.5 text-sm hover:bg-[#f1f0ec]" href={api.url("/export?origin=real")}>Export real data (ZIP)</a>
            <a className="inline-flex h-9 items-center rounded-lg border border-border bg-surface px-3.5 text-sm hover:bg-[#f1f0ec]" href={api.url("/export?origin=all")}>Export everything</a>
            <Button loading={busy === "Backup"} onClick={() => act("Backup", () => api.post("/backup"))}>Back up database</Button>
            <Button loading={busy === "Rebuild index"} onClick={() => act("Rebuild index", () => api.post("/reindex"))}>Rebuild search index</Button>
          </div>
          <div className="mt-4 border-t border-border pt-3">
            <Field label='Delete ALL real data — type "DELETE MY DATA"'>
              <div className="flex gap-2">
                <Input value={confirmText} onChange={(e) => setConfirmText(e.target.value)} />
                <Button variant="danger" disabled={confirmText !== "DELETE MY DATA"} onClick={() => act("Delete real data", () => api.post("/data/delete-real", { confirm: confirmText }))}>Delete</Button>
              </div>
            </Field>
          </div>
          <KV k="Database" v={<code className="text-xs">{d.database_url}</code>} />
          <KV k="Uploads" v={<code className="text-xs">{d.upload_dir}</code>} />
        </Card>
      </div>
      <Card title="AI call audit log (latest 200)">
        {!log.data?.length ? <p className="text-sm text-muted">No AI calls yet — everything so far ran offline.</p> : (
          <table className="w-full text-xs">
            <tbody>
              {log.data.map((l) => (
                <tr key={l.id} className="border-b border-border last:border-0">
                  <td className="py-1">{fmtDate(l.created_at)}</td><td>{l.task}</td><td>{l.provider}</td><td>{l.model}</td>
                  <td>{l.external ? <Badge color="amber">external</Badge> : <Badge color="green">local</Badge>}</td><td className="tabular-nums">{l.chars_sent} chars</td>
                  <td>{l.ok ? "ok" : <span className="text-[#a12b2b]">{l.error}</span>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
    </div>
  );
}
