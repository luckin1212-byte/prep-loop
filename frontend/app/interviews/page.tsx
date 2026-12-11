"use client";
import Link from "next/link";
import { useState } from "react";
import { useApi, useLang, useOrigin, useTaxonomy } from "@/lib/hooks";
import { qs } from "@/lib/api";
import { Badge, Card, Empty, ErrorBox, Input, LinkButton, Loading, OriginBadge, PageHeader, Score, Select, fmtDate } from "@/components/ui";

export default function Interviews() {
  const { origin } = useOrigin();
  const { lang } = useLang();
  const tax = useTaxonomy();
  const [fn, setFn] = useState("");
  const [company, setCompany] = useState("");
  const { data, error, loading } = useApi<any[]>(`/interviews${qs({ origin, job_function: fn, company, lang })}`);
  return (
    <div>
      <PageHeader
        title="Interview records"
        subtitle="Every past interview: transcript, the questions you were asked, your answers and their review."
        actions={<LinkButton href="/interviews/new" variant="primary">+ Add interview</LinkButton>}
      />
      <div className="mb-4 flex gap-2">
        <Input placeholder="Filter by company…" value={company} onChange={(e) => setCompany(e.target.value)} className="max-w-xs" />
        <Select value={fn} onChange={(e) => setFn(e.target.value)} options={tax?.job_functions || []} placeholder="All functions" className="max-w-xs" />
      </div>
      <ErrorBox error={error} />
      {loading && !data ? (
        <Loading />
      ) : !data?.length ? (
        <Empty title="No interviews yet">Create one from an audio recording, a transcript, or manual Q&A entry.</Empty>
      ) : (
        <Card pad={false}>
          <table className="w-full text-sm">
            <thead className="text-left text-xs text-muted">
              <tr className="border-b border-border">
                <th className="px-4 py-2 font-medium">Company / position</th>
                <th className="px-2 py-2 font-medium">Function</th>
                <th className="px-2 py-2 font-medium">Stage</th>
                <th className="px-2 py-2 font-medium">Date</th>
                <th className="px-2 py-2 font-medium">Questions</th>
                <th className="px-2 py-2 font-medium">Avg answer score</th>
                <th className="px-2 py-2 font-medium">Status</th>
              </tr>
            </thead>
            <tbody>
              {data.map((iv) => (
                <tr key={iv.id} className="border-b border-border last:border-0 hover:bg-[#f9f9f7]">
                  <td className="px-4 py-2.5">
                    <Link href={`/interviews/${iv.id}`} className="font-medium hover:text-accent">
                      {iv.company_name}
                    </Link>{" "}
                    <Badge color={iv.language === "zh" ? "amber" : "blue"}>{iv.language === "zh" ? "中文" : iv.language === "mixed" ? "中英" : "EN"}</Badge> <OriginBadge origin={iv.data_origin} />
                    {iv.notes?.includes("[auto-import 待确认]") && <Badge color="amber">Granola 自动导入 · 待确认</Badge>}
                    <div className="text-xs text-muted">{iv.position}</div>
                  </td>
                  <td className="px-2">{iv.job_function}</td>
                  <td className="px-2">{iv.stage}</td>
                  <td className="px-2 whitespace-nowrap">{fmtDate(iv.interview_date)}</td>
                  <td className="px-2 tabular-nums">{iv.question_count}</td>
                  <td className="px-2"><Score value={iv.avg_score} /></td>
                  <td className="px-2"><Badge color={iv.status === "reviewed" ? "green" : iv.status === "draft" ? "gray" : "blue"}>{iv.status}</Badge></td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
}
