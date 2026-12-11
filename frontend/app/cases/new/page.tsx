"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { api } from "@/lib/api";
import { CaseForm } from "@/components/CaseForm";
import { Card, ErrorBox, PageHeader } from "@/components/ui";

export default function NewCase() {
  const router = useRouter();
  const [saving, setSaving] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  return (
    <div className="max-w-5xl">
      <PageHeader title="New case" subtitle="Saved as REAL data. Record only what you actually did; mark unverified figures as such." />
      <ErrorBox error={err} />
      <Card>
        <CaseForm
          saving={saving}
          onSave={async (c) => {
            setSaving(true);
            try {
              const r = await api.post("/cases", { ...c, data_origin: "real" });
              router.push(`/cases/${r.id}`);
            } catch (e: any) {
              setErr(e.message);
              setSaving(false);
            }
          }}
        />
      </Card>
    </div>
  );
}
