"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import { EvaluationView } from "@/components/Review";
import { VoiceInput } from "@/components/VoiceInput";
import { Badge, Button, Card, ErrorBox, KV, Loading, Markdown, OriginBadge, PageHeader, Textarea, cx } from "@/components/ui";

const STAGES = ["testing", "underlying_problem", "key_information", "structure", "assumptions", "evidence", "alternatives", "conclusion"];
const STAGE_LABEL: Record<string, string> = {
  testing: "What's tested", underlying_problem: "Underlying problem", key_information: "Key info", structure: "Structure",
  assumptions: "Assumptions", evidence: "Evidence", alternatives: "Alternatives", conclusion: "Conclusion",
};

export default function Session() {
  const { id } = useParams<{ id: string }>();
  const { data, error, loading, setData } = useApi<any>(`/practice/sessions/${id}`);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const endRef = useRef<HTMLDivElement>(null);
  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [data?.turns?.length]);

  async function send(action: string) {
    setBusy(action);
    setErr(null);
    try {
      const r = await api.post(`/practice/sessions/${id}/turn`, { action, content: text });
      setData(r.session);
      if (action !== "example" && action !== "next") setText("");
    } catch (e: any) {
      setErr(e.message);
    } finally {
      setBusy(null);
    }
  }

  if (loading && !data) return <Loading />;
  if (error || !data) return <ErrorBox error={error} />;
  const turns: any[] = data.turns;
  const cfg = data.config;
  const item = cfg.queue[cfg.idx];
  const last = turns[turns.length - 1];
  const inSocratic = data.socratic && cfg.stage < STAGES.length && !turns.some((t, i) => t.kind === "answer" && i > lastQuestionIdx(turns)) && ["question", "cross_role", "framework"].includes(item.kind);
  const awaitingFollowUp = last?.kind === "follow_up";
  const answered = turns.slice(lastQuestionIdx(turns)).some((t) => t.kind === "feedback" || t.kind === "recall_feedback");
  const recall = item.kind === "case_recall" || item.kind === "metric_recall";

  return (
    <div className="mx-auto max-w-4xl">
      <PageHeader
        title={data.title}
        subtitle={<span className="flex items-center gap-2"><OriginBadge origin={data.data_origin} /> {data.socratic ? "Socratic mode" : "Direct mode"} · item {cfg.idx + 1} of {cfg.queue.length} {item.is_variation && <Badge color="violet">variation</Badge>}</span>}
        actions={<Link href="/practice" className="text-sm text-accent">← Practice Studio</Link>}
      />
      {data.socratic && ["question", "cross_role", "framework"].includes(item.kind) && (
        <div className="mb-4 flex flex-wrap gap-1">
          {STAGES.map((s, i) => (
            <span key={s} className={cx("rounded-full px-2 py-0.5 text-[11px]", i < cfg.stage ? "bg-[#e7f6e7] text-[#086d08]" : i === cfg.stage && inSocratic ? "bg-[#e6f0fc] font-medium text-[#1c5cab]" : "bg-[#efeee9] text-muted")}>
              {i + 1}. {STAGE_LABEL[s]}
            </span>
          ))}
        </div>
      )}
      <div className="space-y-3">
        {turns.map((t, i) => <Turn key={i} t={t} />)}
        <div ref={endRef} />
      </div>
      {data.status !== "completed" && (
        <Card className="sticky bottom-4 mt-5 shadow-lg">
          <VoiceInput key={turns.length} defaultLang={/[\u4e00-\u9fff]/.test(JSON.stringify(turns.slice(-1))) ? "zh" : "en"}
            onText={(t) => setText((d) => (d ? d + (/[\u4e00-\u9fff]/.test(t) ? "" : " ") : "") + t.trim())} />
          <Textarea
            className="mt-2"
            rows={inSocratic ? 3 : 7}
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder={inSocratic ? "Think out loud — answer the guiding question…" : awaitingFollowUp ? "Answer the follow-up…" : recall ? "Recall from memory…" : "Give your full interview answer…"}
          />
          <ErrorBox error={err} />
          <div className="mt-2 flex flex-wrap items-center gap-2">
            {inSocratic && <Button variant="primary" loading={busy === "think"} disabled={!text.trim()} onClick={() => send("think")}>Next thinking step</Button>}
            {awaitingFollowUp ? (
              <Button variant="primary" loading={busy === "follow_up_answer"} disabled={!text.trim()} onClick={() => send("follow_up_answer")}>Answer follow-up</Button>
            ) : (
              !answered && <Button variant={inSocratic ? "secondary" : "primary"} loading={busy === "answer"} disabled={!text.trim()} onClick={() => send("answer")}>{inSocratic ? "Skip to full answer" : "Submit answer"}</Button>
            )}
            {!data.socratic && !recall && !answered && <Button variant="ghost" loading={busy === "example"} onClick={() => send("example")}>Show example answer</Button>}
            {(answered || awaitingFollowUp) && <Button loading={busy === "next"} onClick={() => send("next")}>{cfg.idx + 1 < cfg.queue.length ? "Next question →" : "Finish session"}</Button>}
            <span className="ml-auto text-[11px] text-muted">Every attempt is saved and compared to your previous one.</span>
          </div>
        </Card>
      )}
    </div>
  );
}

function lastQuestionIdx(turns: any[]) {
  for (let i = turns.length - 1; i >= 0; i--) if (turns[i].kind === "question") return i;
  return 0;
}

function Turn({ t }: { t: any }) {
  if (t.role === "user")
    return (
      <div className="flex justify-end">
        <div className="max-w-[85%] whitespace-pre-wrap rounded-2xl rounded-br-sm bg-[#e6f0fc] px-4 py-2.5 text-sm">
          {t.kind === "thinking" && <div className="mb-0.5 text-[10px] font-medium uppercase text-[#1c5cab]">Thinking · {STAGE_LABEL[t.stage]}</div>}
          {t.content}
        </div>
      </div>
    );
  if (t.kind === "feedback")
    return (
      <Card title="Feedback">
        <EvaluationView
          ev={t.result}
          compareScores={t.result?.comparison ? Object.fromEntries(Object.entries(t.result.scores as Record<string, number>).map(([k, v]) => [k, v - (t.result.comparison.dimension_delta?.[k] || 0)])) : null}
        />
      </Card>
    );
  if (t.kind === "recall_feedback") {
    const r = t.result;
    return (
      <Card title={`Recall accuracy: ${r.score}%`}>
        <p className="mb-2 text-sm">{r.feedback}</p>
        <div className="grid gap-1 text-sm">
          {Object.entries(r.per_field || {}).map(([k, v]: any) => (
            <div key={k} className="flex items-center gap-2"><span className={v.recalled ? "text-[#086d08]" : "text-[#a12b2b]"}>{v.recalled ? "✓" : "✗"}</span> {k.replace(/_/g, " ")} {v.note && <span className="text-xs text-muted">— {v.note}</span>}</div>
          ))}
        </div>
        <details className="mt-3 text-sm">
          <summary className="cursor-pointer text-accent">Show stored reference</summary>
          {Object.entries(t.reference || {}).map(([k, v]: any) => <KV key={k} k={k.replace(/_/g, " ")} v={v} />)}
        </details>
      </Card>
    );
  }
  return (
    <div className="max-w-[90%]">
      <div className={cx("rounded-2xl rounded-bl-sm border px-4 py-2.5 text-sm",
        t.kind === "question" ? "border-[#cde2fb] bg-surface font-medium" : t.kind === "example" ? "border-[#f5d48a] bg-[#fffaf0]" : "border-border bg-surface")}>
        {t.kind === "question" && <div className="mb-0.5 text-[10px] font-medium uppercase text-muted">Question</div>}
        {t.kind === "follow_up" && <div className="mb-0.5 text-[10px] font-medium uppercase text-[#a12b2b]">Follow-up (level {t.depth})</div>}
        {t.kind === "socratic" && <div className="mb-0.5 text-[10px] font-medium uppercase text-[#1c5cab]">Coach · {STAGE_LABEL[t.stage]}</div>}
        <Markdown text={t.content} />
        {t.hint && <div className="mt-1 text-xs text-muted">💡 {t.hint}</div>}
        {t.kind === "follow_up_feedback" && t.result && <div className="mt-1 text-xs text-muted">Scores: {Object.entries(t.result.scores).map(([k, v]) => `${k} ${v}`).join(" · ")}</div>}
      </div>
    </div>
  );
}
