"use client";
import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";
import { api, qs } from "@/lib/api";
import { useApi, useEffectiveOrigin, useLang, useOrigin } from "@/lib/hooks";
import { VoiceInput } from "@/components/VoiceInput";
import { CompanyDot } from "@/components/CaseColors";
import { ErrorBox, Loading, Markdown } from "@/components/ui";

type Card = { question_id: string; text: string; group: string | null; category: string; times_asked: number; companies: string[];
  prepared: boolean; new: boolean; next_review: string | null; last_rating: string | null; reviews: number };

const SCOPES = [
  { key: "due", label: "Due today" },
  { key: "asked", label: "Asked in interviews" },
  { key: "all", label: "All" },
];
const RATINGS = [
  { key: "again", label: "Missed", hint: "again in 10 min", cls: "bg-red-50 text-red-700 border-red-200" },
  { key: "hard", label: "Shaky", hint: "tomorrow", cls: "bg-amber-50 text-amber-800 border-amber-200" },
  { key: "good", label: "Got it", hint: "in a few days", cls: "bg-green-50 text-green-700 border-green-200" },
  { key: "easy", label: "Easy", hint: "much later", cls: "bg-sky-50 text-sky-700 border-sky-200" },
];

/** Best reference answer for the back of the card, from what already exists — nothing generated here. */
function reference(c: any): { label: string; text: string } | null {
  if (c.recommended?.[0]?.text) return { label: "Recommended answer", text: c.recommended[0].text };
  const notes = c.past.flatMap((p: any) => p.review_notes);
  const opt = [...notes].reverse().find((n: any) => /optim|improv/i.test(n.label || ""));
  if (opt) return { label: opt.label, text: opt.text };
  if (c.practice.length) return { label: "Your last practice", text: c.practice[c.practice.length - 1].text };
  if (c.prep.length) return { label: c.prep[c.prep.length - 1].label || "Prep notes", text: c.prep[c.prep.length - 1].text };
  const past = [...c.past].reverse().find((p: any) => p.answer);
  if (past) return { label: `Your interview answer · ${past.company}`, text: past.answer };
  return null;
}

export default function Flashcards() {
  const { origin } = useOrigin();
  const { lang } = useLang();
  const [scope, setScope] = useState("due");
  const eff = useEffectiveOrigin();
  const deck = useApi<Card[]>(eff ? `/flashcards${qs({ origin: eff, lang, scope })}` : null);
  const [queue, setQueue] = useState<Card[]>([]);
  const [i, setI] = useState(0);
  const [flipped, setFlipped] = useState(false);
  const [draft, setDraft] = useState("");
  const [answerOpen, setAnswerOpen] = useState(false);
  const [voiceUsed, setVoiceUsed] = useState(false);
  const [done, setDone] = useState<Record<string, number>>({});
  const [shuffle, setShuffle] = useState(false);

  useEffect(() => {
    if (!deck.data) return;
    const d = [...deck.data];
    if (shuffle) d.sort(() => Math.random() - 0.5);
    setQueue(d); setI(0); setFlipped(false); setDraft(""); setDone({});
  }, [deck.data, shuffle]);

  const card = queue[i];
  const coach = useApi<any>(card && flipped ? `/questions/${card.question_id}/coach` : null);
  const ref = useMemo(() => (coach.data ? reference(coach.data) : null), [coach.data]);

  const flip = useCallback(() => {
    if (!card || flipped) return;
    setFlipped(true);
    if (draft.trim()) api.post(`/questions/${card.question_id}/practice`, { text: draft.trim(), voice: voiceUsed, evaluate: false }).catch(() => {});
  }, [card, flipped, draft, voiceUsed]);

  const rate = useCallback(async (r: string) => {
    if (!card) return;
    api.post(`/flashcards/${card.question_id}/rate`, { rating: r }).catch(() => {});
    setDone((d) => ({ ...d, [r]: (d[r] || 0) + 1 }));
    if (r === "again") setQueue((q) => { const n = [...q]; n.splice(Math.min(i + 4, n.length), 0, card); return n; });
    setI((x) => x + 1); setFlipped(false); setDraft(""); setAnswerOpen(false); setVoiceUsed(false);
    window.scrollTo({ top: 0 });
  }, [card, i]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement)?.tagName === "TEXTAREA") return;
      if (e.key === " " && !flipped) { e.preventDefault(); flip(); }
      if (flipped && ["1", "2", "3", "4"].includes(e.key)) rate(RATINGS[+e.key - 1].key);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [flipped, flip, rate]);

  const total = queue.length;
  const reviewed = Object.values(done).reduce((a, b) => a + b, 0);

  return (
    <div className="mx-auto max-w-2xl space-y-4">
      <div className="flex flex-wrap items-center gap-2">
        <h1 className="mr-auto text-xl font-semibold">Flashcards</h1>
        <div className="flex rounded-lg bg-[#f1f0ec] p-0.5 text-xs">
          {SCOPES.map((s) => (
            <button key={s.key} onClick={() => setScope(s.key)} className={`rounded-md px-2.5 py-1 ${scope === s.key ? "bg-surface font-semibold shadow-sm" : "text-muted"}`}>{s.label}</button>
          ))}
        </div>
        <label className="flex items-center gap-1 text-xs text-muted"><input type="checkbox" checked={shuffle} onChange={(e) => setShuffle(e.target.checked)} />Shuffle</label>
      </div>

      {deck.loading && !deck.data ? <Loading /> : deck.error ? <ErrorBox error={deck.error} /> : !card ? (
        <div className="rounded-2xl border border-border bg-surface p-8 text-center">
          <div className="text-4xl">🎉</div>
          <p className="mt-2 font-semibold">{total ? `Round complete: ${reviewed} cards` : scope === "due" ? "Nothing due today" : "No cards"}</p>
          {reviewed > 0 && <p className="mt-1 text-sm text-muted">{RATINGS.map((r) => `${r.label} ${done[r.key] || 0}`).join(" · ")}</p>}
          <div className="mt-4 flex justify-center gap-2">
            {scope === "due" && <button onClick={() => setScope("all")} className="rounded-lg border border-border px-3 py-1.5 text-sm">Review all cards</button>}
            <button onClick={() => deck.reload()} className="rounded-lg bg-accent px-3 py-1.5 text-sm text-white">Start over</button>
          </div>
        </div>
      ) : (
        <>
          <div className="flex items-center gap-2 text-xs text-muted">
            <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-[#e9e8e3]"><div className="h-full bg-accent transition-all" style={{ width: `${(i / total) * 100}%` }} /></div>
            {i + 1} / {total}
          </div>

          {/* front */}
          <div className="rounded-2xl border border-border bg-surface p-5 shadow-sm">
            <div className="mb-3 flex flex-wrap items-center gap-1.5 text-xs text-muted">
              {card.new ? <span className="rounded-full bg-blue-50 px-2 py-0.5 text-blue-700">New</span> : <span>Last: {RATINGS.find((r) => r.key === card.last_rating)?.label || card.last_rating}</span>}
              {card.times_asked > 0 ? <span>· asked {card.times_asked}×</span> : <span>· prep only</span>}
              {card.companies.slice(0, 4).map((c) => <span key={c} className="inline-flex items-center gap-1"><CompanyDot name={c} size={14} />{c}</span>)}
            </div>
            <p className="text-lg font-semibold leading-relaxed">{card.text}</p>
            {card.group && card.group !== card.text && <p className="mt-1 text-xs text-muted">Group: {card.group}</p>}

            {!flipped && (
              <div className="mt-4 space-y-3">
                {answerOpen ? (
                  <>
                    <VoiceInput onText={(t) => { setVoiceUsed(true); setDraft((d) => (d ? d + " " : "") + t.trim()); }} />
                    <textarea rows={4} value={draft} onChange={(e) => setDraft(e.target.value)} placeholder="Say or type your answer (saved as a practice attempt)…"
                      className="w-full rounded-lg border border-border bg-background p-2 text-sm outline-none focus:border-accent" />
                  </>
                ) : (
                  <button onClick={() => setAnswerOpen(true)} className="text-sm text-accent">🎙 Record or type my answer (optional)</button>
                )}
                <button onClick={flip} className="w-full rounded-xl bg-accent py-3 text-base font-semibold text-white">Flip to see answer <span className="hidden text-xs opacity-70 md:inline">(space)</span></button>
              </div>
            )}
          </div>

          {/* back */}
          {flipped && (
            <div className="space-y-3">
              {draft.trim() && (
                <div className="rounded-2xl border border-border bg-surface p-4">
                  <div className="mb-1 text-xs font-semibold text-muted">Your answer (saved as practice)</div>
                  <p className="whitespace-pre-wrap text-sm">{draft}</p>
                </div>
              )}
              <div className="rounded-2xl border border-green-200 bg-green-50/40 p-4">
                {coach.loading && !coach.data ? <Loading /> : ref ? (
                  <>
                    <div className="mb-1 text-xs font-semibold text-green-800">{ref.label}</div>
                    <div className="text-[15px] leading-relaxed"><Markdown text={ref.text} /></div>
                  </>
                ) : <p className="text-sm text-muted">No reference answer yet. Open the full page and write a practice answer.</p>}
              </div>
              {coach.data && <Extras c={coach.data} usedText={ref?.text} />}
              <Link href={`/questions/${card.question_id}`} className="block text-right text-xs text-accent">Full page (past answers, recommended answer) →</Link>

              <div className="sticky bottom-20 grid grid-cols-4 gap-2 md:bottom-4">
                {RATINGS.map((r, k) => (
                  <button key={r.key} onClick={() => rate(r.key)} className={`rounded-xl border py-2.5 text-sm font-semibold shadow-sm ${r.cls}`}>
                    {r.label}
                    <div className="text-[10px] font-normal opacity-70">{r.hint}<span className="hidden md:inline"> · {k + 1}</span></div>
                  </button>
                ))}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}

function Extras({ c, usedText }: { c: any; usedText?: string }) {
  const notes = c.past.flatMap((p: any) => p.review_notes.map((n: any) => ({ ...n, company: p.company }))).filter((n: any) => n.text !== usedText && n.type !== "ai_improved");
  const pastAns = c.past.filter((p: any) => p.answer && p.answer !== usedText);
  const fus = c.past.flatMap((p: any) => p.follow_ups);
  if (!notes.length && !pastAns.length && !fus.length) return null;
  return (
    <div className="space-y-2 text-sm">
      {notes.length > 0 && (
        <details className="rounded-xl border border-amber-200 bg-amber-50/60 p-3" open>
          <summary className="cursor-pointer text-xs font-semibold text-amber-800">Review notes ({notes.length})</summary>
          {notes.map((n: any, k: number) => <div key={k} className="mt-2"><div className="text-xs text-amber-800">{n.label}</div><Markdown text={n.text} /></div>)}
        </details>
      )}
      {pastAns.length > 0 && (
        <details className="rounded-xl border border-border bg-surface p-3">
          <summary className="cursor-pointer text-xs font-semibold text-muted">How you answered in interviews ({pastAns.length})</summary>
          {pastAns.map((p: any) => <div key={p.instance_id} className="mt-2"><div className="text-xs text-muted">{p.company} · {p.stage}</div><p className="whitespace-pre-wrap">{p.answer}</p></div>)}
        </details>
      )}
      {fus.length > 0 && (
        <details className="rounded-xl border border-border bg-surface p-3">
          <summary className="cursor-pointer text-xs font-semibold text-muted">Likely follow-ups ({fus.length})</summary>
          <ul className="mt-1 list-disc pl-5">{fus.map((f: any, k: number) => <li key={k}>{f.question}</li>)}</ul>
        </details>
      )}
    </div>
  );
}
