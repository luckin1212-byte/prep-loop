"use client";
import Link from "next/link";
import { useState } from "react";
import { qs } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import { Badge, Input, Loading, PageHeader, Select } from "@/components/ui";

const USAGE: Record<string, [string, any]> = {
  personally_used: ["Personally used", "green"],
  learning_material: ["In my learning materials", "blue"],
  ai_general: ["General (AI-suggested)", "gray"],
};

export default function Frameworks() {
  const [cat, setCat] = useState("");
  const [usage, setUsage] = useState("");
  const [q, setQ] = useState("");
  const { data, loading } = useApi<any[]>(`/frameworks${qs({ category: cat, usage_type: usage, q })}`);
  const groups: Record<string, any[]> = {};
  (data || []).forEach((f) => (groups[f.category] ||= []).push(f));
  return (
    <div>
      <PageHeader title="Framework & Methodology Library" subtitle="Frameworks you've personally applied are distinguished from general ones — usage is only claimed when your materials support it." />
      <div className="mb-4 flex flex-wrap gap-2">
        <Input className="max-w-xs" placeholder="Search…" value={q} onChange={(e) => setQ(e.target.value)} />
        <Select className="max-w-xs" value={cat} onChange={(e) => setCat(e.target.value)} options={["Marketing", "Product", "Growth", "Sales", "Strategy & Analytics", "Behavioral"]} placeholder="All categories" />
        <Select className="max-w-xs" value={usage} onChange={(e) => setUsage(e.target.value)} options={Object.entries(USAGE).map(([v, [l]]) => ({ value: v, label: l }))} placeholder="Any usage" />
      </div>
      {loading && !data ? <Loading /> : Object.entries(groups).map(([g, fs]) => (
        <div key={g} className="mb-5">
          <h2 className="mb-2 text-sm font-semibold">{g}</h2>
          <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
            {fs.map((f) => (
              <Link key={f.id} href={`/frameworks/${f.id}`} className="rounded-xl border border-border bg-surface p-3.5 hover:border-[#c9c8c2]">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-medium">{f.name}</span>
                  <Badge color={USAGE[f.usage_type]?.[1]}>{USAGE[f.usage_type]?.[0]}</Badge>
                </div>
                <p className="mt-1 line-clamp-2 text-sm text-[#52514e]">{f.definition}</p>
              </Link>
            ))}
          </div>
        </div>
      ))}
    </div>
  );
}
