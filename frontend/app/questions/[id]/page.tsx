"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import { EvaluationView } from "@/components/Review";
import { VoiceInput } from "@/components/VoiceInput";
import { CompanyDot, companyColor, tint } from "@/components/CaseColors";
import { Badge, Button, Card, ErrorBox, Loading, Markdown, Textarea, fmtDate } from "@/components/ui";

const Section = ({ n, title, hint, children, color }: { n: string; title: string; hint?: string; children: React.ReactNode; color: string }) => (
  <section className="rounded-2xl border p-4" style={{ borderColor: tint(color, 0.35), background: tint(color, 0.04) }}>
    <div className="mb-3 flex items-baseline gap-2">
      <span className="flex h-6 w-6 items-center justify-center rounded-full text-xs font-bold text-white" style={{ background: color }}>{n}</span>
      <h2 className="text-base font-semibold">{title}</h2>
      {hint && <span className="text-xs text-muted">{hint}</span>}
    </div>
    {children}
  </section>
);

const List = ({ title, items, tone }: { title: string; items?: string[]; tone: string }) =>
  items && items.length ? (
    <div>
      <div className="mb-1 text-xs font-semibold" style={{ color: tone }}>{title}</div>
      <ul className="list-disc space-y-1 pl-5 text-sm">{items.map((x, i) => <li key={i} className="whitespace-pre-wrap">{x}</li>)}</ul>
    </div>
  ) : null;

export default function QuestionDetail() {
  const { id } = useParams<{ id: string }>();
  const { data, error, loading, reload } = useApi<any>(`/questions/${id}/coach`);
  const q = useApi<any>(`/questions/${id}`);
  const [draft, setDraft] = useState("");
  const boxRef = useRef<HTMLTextAreaElement>(null);
  const jumped = useRef(false);
  const [voiceUsed, setVoiceUsed] = useState(false);
  const [busy, setBusy] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [openPrep, setOpenPrep] = useState(false);
  useEffect(() => {  // "Practice this question" links land straight on the answer box
    if (!data || jumped.current || !new URLSearchParams(window.location.search).has("practice")) return;
    jumped.current = true;
    setTimeout(() => { document.getElementById("practice")?.scrollIntoView({ behavior: "smooth" }); boxRef.current?.focus({ preventScroll: true }); }, 50);
  }, [data]);
  if (loading && !data) return <Loading />;
  if (error || !data) return <ErrorBox error={error} />;
  const question = q.data;
  const ai = data.ai;
  const rec = data.recommended[0];
  const recEv = rec?.evaluation || {};
  const lang = "en";
  const reviewCount = data.past.reduce((n: number, p: any) => n + p.review_notes.length, 0);

  const recommend = async () => {
    setBusy("rec"); setMsg(null);
    try { await api.post(`/questions/${id}/recommend`, { lang }); await reload(); } catch (e: any) { setMsg(e.message); }
    setBusy(null);
  };
  const savePractice = async () => {
    setBusy("prac"); setMsg(null);
    try {
      const r = await api.post(`/questions/${id}/practice`, { text: draft, voice: voiceUsed, lang });
      setDraft(""); setVoiceUsed(false);
      await reload();
      if (r?.feedback) { setMsg("✓ Saved. AI feedback and an improved answer are at the top of Practice history below."); setTimeout(() => document.getElementById("practice-log")?.scrollIntoView({ behavior: "smooth" }), 100); }
      if (!ai.active) setMsg("Saved. No AI key is configured, so it was not scored. Click “Build recommended answer” to combine it with your past answers.");
    } catch (e: any) { setMsg(e.message); }
    setBusy(null);
  };
  const del = async (aid: string) => { if (confirm("Delete this?")) { await api.del(`/answers/${aid}`); reload(); } };

  return (
    <div className="space-y-5">
      <div>
        <Link href="/review" className="text-xs text-muted hover:text-accent">← Question review</Link>
        <h1 className="mt-1 text-xl font-semibold leading-snug">{question?.text || data.variants[0]?.text}</h1>
        <div className="mt-1 flex flex-wrap gap-2 text-xs text-muted">
          <span>Asked {data.past.length}×</span>· <span>Prep notes {data.prep.length}</span>· <span>Practice {data.practice.length}</span>
          {data.variants.length > 1 && <span>· {data.variants.length} phrasings in this group</span>}
          <span className={`ml-auto rounded-full px-2 py-0.5 ${ai.active ? "bg-amber-100 text-amber-800" : "bg-gray-100"}`}>
            {ai.active ? `AI on: ${ai.model} (generating sends this question’s material to the API provider)` : "AI off · fully offline, nothing is sent anywhere"}
          </span>
        </div>
        {data.variants.length > 1 && (
          <details className="mt-2 text-xs text-muted">
            <summary className="cursor-pointer">Other phrasings in this group</summary>
            <ul className="mt-1 space-y-0.5">{data.variants.map((v: any) => <li key={v.id}><Link href={`/questions/${v.id}`} className={v.id === id ? "font-semibold text-foreground" : "hover:text-accent"}>{v.text}</Link></li>)}</ul>
          </details>
        )}
      </div>

      {/* ① Recommended answer */}
      <Section n="★" title="Recommended answer" hint="Built from your past answers, review notes, prep notes and practice" color="#16a34a">
        {rec ? (
          <div className="space-y-3">
            <div className="flex flex-wrap items-center gap-2 text-xs text-muted">
              <Badge color={recEv.generator === "offline" ? "gray" : "green"}>{recEv.generator === "offline" ? "Offline summary (not rewritten)" : `AI-generated · ${recEv.generator}`}</Badge>
              <span>{fmtDate(rec.created_at)}</span>
              {recEv.base_from && <span>· Based on: {recEv.base_from}</span>}
              {data.recommended.length > 1 && <span>· {data.recommended.length} versions, older ones kept</span>}
            </div>
            <div className="rounded-xl border border-green-200 bg-white p-4 text-[15px] leading-relaxed">{rec.text ? <Markdown text={rec.text} /> : "(no source answer available)"}</div>
            <div className="grid gap-3 md:grid-cols-2">
              <List title="✅ Better than your past answers because" items={recEv.what_improved} tone="#16a34a" />
              <List title="👍 What you did well — keep it" items={recEv.keep} tone="#0284c7" />
              <List title="⚠️ Avoid (from your reviews)" items={recEv.avoid} tone="#dc2626" />
              <List title="↳ Likely follow-ups" items={recEv.likely_follow_ups} tone="#7c3aed" />
              <List title="❓ Real facts you still need to add" items={recEv.missing_facts} tone="#a16207" />
            </div>
            {recEv.generator === "offline" && (
              <p className="text-xs text-muted">Offline mode only picks your best existing version and lists the improvements from your reviews; it never rewrites or invents anything. Set ANTHROPIC_API_KEY to have AI merge everything into a new recommended answer (a few thousand tokens per click).</p>
            )}
          </div>
        ) : (
          <p className="text-sm text-muted">No recommended answer yet. Click below to build one from everything you have for this question.</p>
        )}
        <Button size="sm" variant="primary" className="mt-3" loading={busy === "rec"} onClick={recommend}>
          {rec ? "Rebuild from latest material" : "Build recommended answer"}{ai.active ? " (uses AI)" : " (offline)"}
        </Button>
        {rec && <button className="ml-3 text-xs text-muted hover:text-red-600" onClick={() => del(rec.id)}>Delete this version</button>}
      </Section>

      {/* ② New practice */}
      <div id="practice" className="scroll-mt-20" />
      <Section n="✎" title="Practice now" hint="Speak or type; it is saved to Practice history below" color="#2a78d6">
        {question?.text && <p className="mb-3 rounded-lg bg-white/70 px-3 py-2 text-[15px] font-medium leading-snug">Q: {question.text}</p>}
        <VoiceInput onText={(t) => { setVoiceUsed(true); setDraft((d) => (d ? d + " " : "") + t.trim()); }} />
        <Textarea ref={boxRef} rows={6} className="mt-2" placeholder="Tap “Answer by voice” and speak, or type here…" value={draft} onChange={(e) => setDraft(e.target.value)} />
        <div className="mt-2 flex flex-wrap items-center gap-3">
          <Button size="sm" variant="primary" disabled={!draft.trim()} loading={busy === "prac"} onClick={savePractice}>
            {busy === "prac" && ai.active ? "Getting AI feedback (about 30s)…" : `Save practice${ai.active ? " + AI feedback" : ""}`}
          </Button>
          {draft && <button className="text-xs text-muted" onClick={() => { setDraft(""); setVoiceUsed(false); }}>Clear</button>}
          <span className="text-xs text-muted">{draft.trim() ? draft.trim().split(/\s+/).length : 0} words</span>
        </div>
        {msg && <p className="mt-2 text-sm text-amber-700">{msg}</p>}
      </Section>

      {/* ③ Past interview answers + improvements */}
      <Section n="1" title="Past interview answers & improvements" hint={`${data.past.length} times · ${reviewCount} review notes`} color="#7c3aed">
        {data.past.length === 0 ? <p className="text-sm text-muted">This question has not come up in a logged interview yet (prep notes only).</p> : (
          <div className="space-y-4">
            {data.past.map((p: any) => (
              <div key={p.instance_id} className="rounded-xl border bg-white p-4" style={{ borderLeft: `4px solid ${companyColor(p.company)}` }}>
                <div className="mb-2 flex flex-wrap items-center gap-2 text-sm">
                  <CompanyDot name={p.company} size={22} />
                  <Link href={`/interviews/${p.interview_id}`} className="font-semibold hover:text-accent">{p.company}</Link>
                  <span className="text-muted">{p.stage} {p.date && `· ${fmtDate(p.date)}`}</span>
                                    {p.is_follow_up && <Badge color="blue">Follow-up</Badge>}
                </div>
                <div className="text-sm text-muted">Q: “{p.question}”</div>
                <div className="mt-2 text-xs font-semibold text-muted">My answer then{p.answer_label ? ` · ${p.answer_label}` : ""}</div>
                <p className="whitespace-pre-wrap text-sm">{p.answer || <span className="text-muted">(not recorded)</span>}</p>
                {p.review_notes.map((n: any, i: number) => (
                  <div key={i} className="mt-3 rounded-lg border-l-4 border-amber-400 bg-amber-50 p-3">
                    <div className="text-xs font-semibold text-amber-800">Improvement · {n.label}</div>
                    <p className="whitespace-pre-wrap text-sm">{n.text}</p>
                  </div>
                ))}
                {p.follow_ups.length > 0 && (
                  <div className="mt-3 space-y-1 text-sm">
                    {p.follow_ups.map((f: any, i: number) => (
                      <div key={i}><span className="text-muted">↳ Follow-up: </span>{f.question}{f.answer && <div className="pl-5 text-muted">{f.answer}</div>}</div>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </Section>

      {/* ④ Practice history */}
      <div id="practice-log" className="scroll-mt-20" />
      <Section n="2" title="Practice history" hint="Newest first" color="#0891b2">
        {data.practice.length === 0 ? <p className="text-sm text-muted">No practice yet.</p> : (
          <div className="space-y-3">
            {[...data.practice].reverse().map((a: any, i: number) => (
              <div key={a.id} className="rounded-xl border bg-white p-4">
                <div className="mb-1 flex items-center gap-2 text-xs text-muted">
                  <Badge color="blue">{a.label}</Badge> {fmtDate(a.created_at)}
                  {a.overall_score != null && <span>· {a.overall_score.toFixed(1)} / 5</span>}
                  <button className="ml-auto hover:text-red-600" onClick={() => del(a.id)}>Delete</button>
                </div>
                <p className="whitespace-pre-wrap text-sm">{a.text}</p>
                {a.evaluation && <details className="mt-2" open={i === 0}><summary className="cursor-pointer text-xs text-accent">AI feedback</summary><EvaluationView ev={a.evaluation} /></details>}
              </div>
            ))}
          </div>
        )}
      </Section>

      {/* ⑤ Prep notes */}
      <Section n="3" title="Prep notes" hint={`${data.prep.length} · from your documents, never modified`} color="#a16207">
        {data.prep.length === 0 ? <p className="text-sm text-muted">No prep notes.</p> : (
          <>
            <button className="text-sm text-accent" onClick={() => setOpenPrep(!openPrep)}>{openPrep ? "Collapse" : `Show ${data.prep.length} prep notes`}</button>
            {openPrep && (
              <div className="mt-2 space-y-3">
                {data.prep.map((a: any) => (
                  <div key={a.id} className="rounded-xl border bg-white p-4">
                    <div className="mb-1 text-xs font-semibold text-muted">{a.label}{a.question_text && a.question_id !== id ? ` · phrasing: ${a.question_text}` : ""}</div>
                    <p className="whitespace-pre-wrap text-sm">{a.text}</p>
                  </div>
                ))}
              </div>
            )}
          </>
        )}
      </Section>

      {data.cases.length > 0 && (
        <Card title="Cases used for this question">
          <div className="flex flex-wrap gap-2">
            {data.cases.map((c: any) => (
              <Link key={c.id} href={`/cases/${c.id}`} className="inline-flex items-center gap-2 rounded-full border px-3 py-1 text-sm hover:bg-black/5" style={{ borderColor: tint(companyColor(c.company_name), 0.5) }}>
                <CompanyDot name={c.company_name} size={18} /> {c.title}
              </Link>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}
