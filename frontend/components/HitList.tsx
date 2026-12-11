"use client";
import Link from "next/link";
import { EvidenceBadge, OriginBadge } from "./ui";

export function HitList({ hits, hrefFor }: { hits: any[]; hrefFor: (h: any) => string }) {
  if (!hits?.length) return <p className="text-sm text-muted">No matching records.</p>;
  return (
    <ul className="space-y-2 text-sm">
      {hits.map((h) => (
        <li key={h.entity_id}>
          <div className="flex flex-wrap items-center gap-1.5">
            <Link href={hrefFor(h)} className="font-medium hover:text-accent">{h.title}</Link>
            <EvidenceBadge label={h.evidence_label} /> <OriginBadge origin={h.data_origin} />
          </div>
          <div className="text-xs text-muted">{h.why}</div>
        </li>
      ))}
    </ul>
  );
}
