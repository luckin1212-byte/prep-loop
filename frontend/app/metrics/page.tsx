"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api, qs } from "@/lib/api";
import { useApi, useOrigin } from "@/lib/hooks";
import { Badge, Button, Card, Empty, Input, Loading, OriginBadge, PageHeader, Select, Tabs, VerificationBadge } from "@/components/ui";

const KT: Record<string, [string, any]> = {
  general_definition: ["General definition", "gray"],
  personal: ["My project metric", "green"],
  benchmark: ["External benchmark", "violet"],
  ai_estimate: ["AI estimate", "amber"],
};
const MEMO: Record<string, [string, any]> = {
  must_memorize: ["Must memorize", "red"],
  useful: ["Useful to know", "blue"],
  historical: ["Historical / outdated", "gray"],
  requires_verification: ["Requires verification", "amber"],
};

export default function Metrics() {
  const { origin } = useOrigin();
  const [tab, setTab] = useState("metrics");
  const [cat, setCat] = useState("");
  const [q, setQ] = useState("");
  const [memo, setMemo] = useState("");
  useEffect(() => {
    if (new URLSearchParams(window.location.search).get("tab") === "numbers") setTab("numbers");
  }, []);
  // general definitions are shared reference data → always show them, filter only personal records by origin
  const metrics = useApi<any[]>(`/metrics${qs({ category: cat, q })}`);
  const numbers = useApi<any[]>(tab === "numbers" ? `/key-numbers${qs({ origin, memo_status: memo })}` : null);
  return (
    <div>
      <PageHeader title="Metrics Library" subtitle="Definitions, formulas and interpretation — kept separate from your own project numbers." />
      <Tabs tabs={[{ key: "metrics", label: "Metric definitions" }, { key: "numbers", label: "Numbers I need to remember" }]} active={tab} onChange={setTab} />
      {tab === "metrics" && (
        <>
          <div className="mb-4 flex gap-2">
            <Input className="max-w-xs" placeholder="Search metrics…" value={q} onChange={(e) => setQ(e.target.value)} />
            <Select className="max-w-xs" value={cat} onChange={(e) => setCat(e.target.value)} options={["Marketing", "Growth", "Product", "Marketplace", "Sales"]} placeholder="All categories" />
          </div>
          {metrics.loading && !metrics.data ? <Loading /> : (
            <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
              {(metrics.data || []).map((m) => (
                <Link key={m.id} href={`/metrics/${m.id}`} className="rounded-xl border border-border bg-surface p-3.5 hover:border-[#c9c8c2]">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-medium">{m.abbreviation ? `${m.abbreviation} — ` : ""}{m.name}</span>
                    <Badge color={KT[m.knowledge_type]?.[1]}>{KT[m.knowledge_type]?.[0]}</Badge>
                  </div>
                  <div className="mt-1 text-xs text-muted">{m.category}</div>
                  <p className="mt-1.5 line-clamp-2 text-sm text-[#52514e]">{m.definition}</p>
                  {m.formula && <code className="mt-2 block rounded bg-[#f4f3ef] px-2 py-1 text-xs">{m.formula}</code>}
                </Link>
              ))}
            </div>
          )}
        </>
      )}
      {tab === "numbers" && (
        <>
          <div className="mb-4 flex gap-2">
            <Select className="max-w-xs" value={memo} onChange={(e) => setMemo(e.target.value)} options={Object.entries(MEMO).map(([v, [l]]) => ({ value: v, label: l }))} placeholder="All statuses" />
            <Button size="md" onClick={() => window.location.assign("/practice?mode=metrics_recall")}>Drill metrics recall</Button>
          </div>
          {numbers.loading && !numbers.data ? <Loading /> : !numbers.data?.length ? <Empty title="No key numbers yet">Approve numbers from imported documents in Knowledge Import.</Empty> : (
            <Card pad={false}>
              <table className="w-full text-sm">
                <thead className="text-left text-xs text-muted">
                  <tr className="border-b border-border">
                    <th className="px-4 py-2 font-medium">Number</th><th className="px-2 font-medium">Value</th><th className="px-2 font-medium">Period / geo</th>
                    <th className="px-2 font-medium">Source</th><th className="px-2 font-medium">Status</th><th className="px-2 font-medium">Memorized</th>
                  </tr>
                </thead>
                <tbody>
                  {numbers.data.map((n) => (
                    <tr key={n.id} className="border-b border-border last:border-0">
                      <td className="px-4 py-2.5">{n.label} <OriginBadge origin={n.data_origin} />
                        {n.case_id && <div><Link href={`/cases/${n.case_id}`} className="text-xs text-accent">View case</Link></div>}</td>
                      <td className="px-2 font-semibold tabular-nums">{n.value}</td>
                      <td className="px-2 text-xs">{n.period}<div className="text-muted">{n.geography}</div></td>
                      <td className="max-w-[220px] px-2 text-xs text-muted">{n.source}</td>
                      <td className="px-2"><div className="flex flex-col gap-1"><Badge color={MEMO[n.memo_status]?.[1]}>{MEMO[n.memo_status]?.[0]}</Badge><VerificationBadge status={n.verification_status} /></div></td>
                      <td className="px-2">
                        <input type="checkbox" checked={!!n.memorized} onChange={async () => { await api.post(`/key-numbers/${n.id}/memorized`, {}); numbers.reload(); }} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </Card>
          )}
        </>
      )}
    </div>
  );
}
