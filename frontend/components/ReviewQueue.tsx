"use client";
import Link from "next/link";
import { useState } from "react";
import { api, qs } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import { Badge, Button, Card, Empty, ErrorBox, Loading, OriginBadge, Select, Textarea } from "./ui";

export function ReviewQueue({ origin, fileId }: { origin?: string; fileId?: string }) {
  const [type, setType] = useState("");
  const { data, loading, reload } = useApi<any[]>(fileId ? null : `/import/candidates${qs({ origin, item_type: type })}`);
  const fileData = useApi<any>(fileId ? `/import/files/${fileId}` : null);
  const items = fileId ? (fileData.data?.candidates || []).filter((c: any) => c.status === "pending") : data;
  const cases = useApi<any[]>("/cases");
  const refresh = () => (fileId ? fileData.reload() : reload());
  return (
    <div>
      {!fileId && <div className="mb-3 w-56"><Select value={type} onChange={(e) => setType(e.target.value)} options={["case", "number", "metric", "framework", "question", "research_fact"]} placeholder="All item types" /></div>}
      {(loading || fileData.loading) && !items ? <Loading /> : !items?.length ? <Empty title="Nothing waiting for review" /> : (
        <div className="space-y-2">{items.map((c: any) => <Candidate key={c.id} c={c} cases={cases.data || []} onChanged={refresh} />)}</div>
      )}
    </div>
  );
}

function Candidate({ c, cases, onChanged }: { c: any; cases: any[]; onChanged: () => void }) {
  const [caseId, setCaseId] = useState("");
  const [ver, setVer] = useState(c.item_type === "number" ? "requires_verification" : "verified");
  const [payload, setPayload] = useState<string>(JSON.stringify(c.payload, null, 1));
  const [edit, setEdit] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const prov = c.provenance || {};
  const provStr = [prov.page && `page ${prov.page}`, prov.section && `§ ${prov.section}`, prov.sheet && `sheet ${prov.sheet} ${prov.cell_range || ""}`, prov.ts_start != null && `@${prov.ts_start}s`].filter(Boolean).join(" · ");
  async function approve(extra: any = {}) {
    setBusy(true);
    try {
      let p = {};
      if (edit) p = JSON.parse(payload);
      await api.post(`/import/candidates/${c.id}/approve`, { verification_status: ver, case_id: caseId || undefined, payload: p, ...extra });
      onChanged();
    } catch (e: any) {
      setErr(e.message);
      setBusy(false);
    }
  }
  return (
    <Card>
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-1.5 text-xs">
            <Badge color="blue">{c.item_type}</Badge>
            <span className="text-muted">confidence {(c.confidence * 100).toFixed(0)}% · {c.extractor}</span>
            <OriginBadge origin={c.data_origin} />
          </div>
          <div className="mt-1 font-medium">{c.title}</div>
          <div className="text-xs text-muted">Source: <Link className="text-accent" href={`/import/${c.source_file_id}`}>{c.source_filename || "document"}</Link> {provStr && `· ${provStr}`}</div>
          {c.payload?.context && <p className="mt-1 line-clamp-3 text-xs text-[#52514e]">“{c.payload.context}”</p>}
          {c.conflict_note && <p className="mt-1 rounded bg-[#fffaf0] px-2 py-1 text-xs text-[#8a5a00]">⚠ {c.conflict_note}</p>}
        </div>
      </div>
      {edit && <Textarea rows={8} className="mt-2 font-mono text-xs" value={payload} onChange={(e) => setPayload(e.target.value)} />}
      <div className="mt-3 flex flex-wrap items-center gap-2">
        <Select className="w-48" value={ver} onChange={(e) => setVer(e.target.value)} options={[{ value: "verified", label: "Confirm as verified" }, { value: "requires_verification", label: "Keep: requires verification" }, { value: "unverified", label: "Unverified" }]} />
        {["number", "metric", "framework"].includes(c.item_type) && (
          <Select className="w-64" value={caseId} onChange={(e) => setCaseId(e.target.value)} options={cases.map((x) => ({ value: x.id, label: x.title }))} placeholder="Link to case (optional)" />
        )}
        <Button size="sm" variant="primary" loading={busy} onClick={() => approve()}>Approve</Button>
        {c.item_type === "framework" && caseId && <Button size="sm" onClick={() => approve({ personally_used: true })}>Approve + I used this framework</Button>}
        <Button size="sm" onClick={() => setEdit(!edit)}>{edit ? "Hide editor" : "Edit"}</Button>
        <Button size="sm" variant="danger" onClick={async () => { await api.post(`/import/candidates/${c.id}/reject`); onChanged(); }}>Reject</Button>
      </div>
      <ErrorBox error={err} />
    </Card>
  );
}
