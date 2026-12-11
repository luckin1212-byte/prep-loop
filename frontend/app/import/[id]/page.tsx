"use client";
import { useParams, useRouter } from "next/navigation";
import { useState } from "react";
import { api } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import { ReviewQueue } from "@/components/ReviewQueue";
import { Badge, Button, Card, ErrorBox, KV, Loading, OriginBadge, PageHeader, Tabs, fmtDate, fmtTs } from "@/components/ui";

export default function FileDetail() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const { data, error, loading, reload } = useApi<any>(`/import/files/${id}`);
  const [tab, setTab] = useState("review");
  if (loading && !data) return <Loading />;
  if (error || !data) return <ErrorBox error={error} />;
  return (
    <div className="space-y-5">
      <PageHeader
        title={data.filename}
        subtitle={<span className="flex items-center gap-2"><OriginBadge origin={data.data_origin} /> {data.category} · {(data.size_bytes / 1024).toFixed(0)} KB · {data.status} · added {fmtDate(data.created_at)}</span>}
        actions={
          <>
            <a href={api.url(`/import/files/${id}/original`)} className="inline-flex h-9 items-center rounded-lg border border-border bg-surface px-3.5 text-sm hover:bg-[#f1f0ec]">Open original (read-only)</a>
            <Button onClick={async () => { await api.post(`/import/files/${id}/reprocess`); setTimeout(reload, 1500); }}>Re-process</Button>
            <Button variant="danger" onClick={async () => { if (confirm("Delete this document, its chunks and pending candidates? Approved knowledge items are kept.")) { await api.del(`/import/files/${id}`); router.push("/import"); } }}>Delete</Button>
          </>
        }
      />
      {data.error && <ErrorBox error={data.error} />}
      <Card>
        <KV k="SHA-256" v={<code className="text-xs">{data.sha256}</code>} />
        <KV k="Stored at" v={<code className="text-xs">{data.stored_path}</code>} />
        <KV k="Company / project" v={[data.company, data.project].filter(Boolean).join(" / ")} />
        <KV k="Pages / slides" v={data.page_count} />
        {data.duplicate_of && <KV k="Duplicate" v={<Badge color="amber">Same content as an earlier upload</Badge>} />}
      </Card>
      <Tabs tabs={[{ key: "review", label: `Pending review (${data.candidates.filter((c: any) => c.status === "pending").length})` }, { key: "chunks", label: `Extracted text (${data.chunks.length} chunks)` }, { key: "all", label: "All candidates" }]} active={tab} onChange={setTab} />
      {tab === "review" && <ReviewQueue fileId={id} />}
      {tab === "chunks" && (
        <div className="space-y-2">
          {data.chunks.map((c: any) => (
            <Card key={c.id}>
              <div className="mb-1 flex flex-wrap gap-1.5 text-xs text-muted">
                #{c.chunk_index} {c.page && <Badge>page/slide {c.page}</Badge>} {c.section && <Badge>§ {c.section}</Badge>} {c.sheet && <Badge>sheet {c.sheet} {c.cell_range}</Badge>} {c.ts_start != null && <Badge>@{fmtTs(c.ts_start)}</Badge>}
              </div>
              <p className="whitespace-pre-wrap text-sm">{c.text}</p>
            </Card>
          ))}
        </div>
      )}
      {tab === "all" && (
        <Card pad={false}>
          <table className="w-full text-sm"><tbody>
            {data.candidates.map((c: any) => (
              <tr key={c.id} className="border-b border-border last:border-0">
                <td className="px-4 py-2"><Badge color="blue">{c.item_type}</Badge></td><td>{c.title}</td>
                <td><Badge color={c.status === "approved" ? "green" : c.status === "rejected" ? "red" : "gray"}>{c.status}</Badge></td>
              </tr>
            ))}
          </tbody></table>
        </Card>
      )}
    </div>
  );
}
