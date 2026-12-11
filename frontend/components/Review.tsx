"use client";
import Link from "next/link";
import { DimensionBars } from "./charts";
import { Badge, GeneratorNote, Markdown, Score } from "./ui";

/** Full structured evaluation (README §4.4/4.5, §12.3). */
export function EvaluationView({ ev, compareScores }: { ev: any; compareScores?: Record<string, number> | null }) {
  if (!ev) return null;
  const a = ev.assessment || {};
  return (
    <div className="space-y-4 text-sm">
      <div className="flex flex-wrap items-center gap-3">
        <span className="text-lg font-semibold tabular-nums">{Number(ev.overall_score).toFixed(2)}<span className="text-sm text-muted">/5</span></span>
        {ev.performance && <Badge color={ev.performance === "strong" || ev.performance === "good" ? "green" : ev.performance === "weak" ? "red" : "amber"}>{ev.performance.replace("_", " ")}</Badge>}
        <GeneratorNote generator={ev.generator} />
      </div>
      <div className="grid gap-5 md:grid-cols-2">
        <div>
          <h4 className="mb-2 text-xs font-semibold uppercase tracking-wide text-muted">Dimension scores</h4>
          <DimensionBars scores={ev.scores} compare={compareScores} />
          {ev.score_explanation && <p className="mt-2 text-xs text-muted">{ev.score_explanation}</p>}
        </div>
        <div className="space-y-1.5">
          <h4 className="mb-1 text-xs font-semibold uppercase tracking-wide text-muted">Overall assessment</h4>
          <p><b>Really testing:</b> {a.testing}</p>
          <p><b>Addressed the underlying question:</b> {a.addressed_underlying}</p>
          <p><b>Convincing:</b> {a.convincing} · <b>Evidence sufficient:</b> {a.evidence_sufficient ? "Yes" : "No"}</p>
          <p><b>Likely impression:</b> {a.impression}</p>
        </div>
      </div>
      <div className="grid gap-5 md:grid-cols-2">
        <List title="Strengths" items={ev.strengths} tone="good" />
        <List title="Weaknesses" items={ev.weaknesses} tone="bad" />
      </div>
      {ev.suggestions?.length > 0 && (
        <div>
          <h4 className="mb-1 text-xs font-semibold uppercase tracking-wide text-muted">Improvement suggestions</h4>
          <ul className="space-y-1">
            {ev.suggestions.map((s: any, i: number) => (
              <li key={i}>• <b>{s.change}</b> <span className="text-muted">— {s.why}</span></li>
            ))}
          </ul>
        </div>
      )}
      {ev.missing_information?.length > 0 && <List title="Missing information" items={ev.missing_information} />}
      {ev.reasoning_process && (
        <div>
          <h4 className="mb-1 text-xs font-semibold uppercase tracking-wide text-muted">Better thinking process</h4>
          <p className="text-[#3d3c39]">{ev.reasoning_process}</p>
        </div>
      )}
      {ev.improved_answer && (
        <div className="rounded-lg border border-[#cde2fb] bg-[#f5f9fe] p-3">
          <h4 className="mb-1 flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-[#1c5cab]">
            Improved answer <Badge color="amber">AI-generated suggestion</Badge>
          </h4>
          <Markdown text={ev.improved_answer} />
          <p className="mt-1 text-[11px] text-muted">Built only from your answer and verified records; [placeholders] mark facts you still need to verify.</p>
        </div>
      )}
      {ev.follow_up_questions?.length > 0 && <List title="Potential follow-up questions" items={ev.follow_up_questions} />}
      {ev.evidence_used?.length > 0 && (
        <div className="text-xs text-muted">
          Evidence consulted:{" "}
          {ev.evidence_used.map((e: any) => (
            <Link key={e.entity_id} href={e.entity_type === "case" ? `/cases/${e.entity_id}` : "/cases"} className="mr-2 text-accent">
              {e.title}
            </Link>
          ))}
        </div>
      )}
      {ev.comparison && <ComparisonView c={ev.comparison} />}
      {ev.next_exercise && (
        <div className="rounded-lg bg-[#f1f0ec] p-3">
          <b>Recommended next exercise:</b> {ev.next_exercise.why}{" "}
          <Link className="text-accent" href={`/practice?mode=${ev.next_exercise.mode}`}>Start →</Link>
        </div>
      )}
    </div>
  );
}

function ComparisonView({ c }: { c: any }) {
  const color = c.trend === "improved" ? "green" : c.trend === "regressed" ? "red" : "gray";
  return (
    <div className="rounded-lg border border-border p-3">
      <h4 className="mb-1 text-xs font-semibold uppercase tracking-wide text-muted">Compared with {c.source}</h4>
      <div className="flex items-center gap-3">
        <span>Previous <Score value={c.previous_score} /></span>
        <span>→ Current <Score value={c.current_score} /></span>
        <Badge color={color}>{c.trend} {c.delta > 0 ? "+" : ""}{c.delta}</Badge>
      </div>
      {c.remaining_weaknesses?.length > 0 && <p className="mt-1 text-xs text-muted">Still weak: {c.remaining_weaknesses.join(", ")}</p>}
    </div>
  );
}

function List({ title, items, tone }: { title: string; items?: string[]; tone?: "good" | "bad" }) {
  if (!items?.length) return null;
  return (
    <div>
      <h4 className="mb-1 text-xs font-semibold uppercase tracking-wide text-muted">{title}</h4>
      <ul className="space-y-0.5">
        {items.map((x, i) => (
          <li key={i} className="flex gap-1.5">
            <span className={tone === "good" ? "text-[#086d08]" : tone === "bad" ? "text-[#a12b2b]" : "text-muted"}>{tone === "good" ? "✓" : tone === "bad" ? "✗" : "•"}</span>
            {x}
          </li>
        ))}
      </ul>
    </div>
  );
}
