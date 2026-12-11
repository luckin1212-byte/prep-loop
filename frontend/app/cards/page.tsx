"use client";
import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";
import { api, qs } from "@/lib/api";
import { LANG_LABEL, useApi, useLang, useOrigin } from "@/lib/hooks";
import { VoiceInput } from "@/components/VoiceInput";
import { CompanyDot } from "@/components/CaseColors";
import { ErrorBox, Loading } from "@/components/ui";

type Card = { question_id: string; text: string; group: string | null; category: string; times_asked: number; companies: string[];
  prepared: boolean; new: boolean; next_review: string | null; last_rating: string | null; reviews: number };

const SCOPES = [
  { key: "due", label: "今天该复习" },
  { key: "asked", label: "只看被问过的" },
  { key: "all", label: "全部" },
];
const RATINGS = [
  { key: "again", label: "没答上", hint: "10 分钟后再来", cls: "bg-red-50 text-red-700 border-red-200" },
  { key: "hard", label: "模糊", hint: "明天", cls: "bg-amber-50 text-amber-800 border-amber-200" },
  { key: "good", label: "答上了", hint: "几天后", cls: "bg-green-50 text-green-700 border-green-200" },
  { key: "easy", label: "很熟", hint: "更久以后", cls: "bg-sky-50 text-sky-700 border-sky-200" },
];

/** Best reference answer for the back of the card, from what already exists — nothing generated here. */
function reference(c: any): { label: string; text: string } | null {
  if (c.recommended?.[0]?.text) return { label: "推荐答案", text: c.recommended[0].text };
  const notes = c.past.flatMap((p: any) => p.review_notes);
  const opt = [...notes].reverse().find((n: any) => /优化|optim/i.test(n.label || ""));
  if (opt) return { label: opt.label, text: opt.text };
  if (c.practice.length) return { label: "你上次的练习", text: c.practice[c.practice.length - 1].text };
  if (c.prep.length) return { label: c.prep[c.prep.length - 1].label || "准备稿", text: c.prep[c.prep.length - 1].text };
  const past = [...c.past].reverse().find((p: any) => p.answer);
  if (past) return { label: `面试时的回答 · ${past.company}`, text: past.answer };
  return null;
}

export default function Flashcards() {
  const { origin } = useOrigin();
  const { lang } = useLang();
  const [scope, setScope] = useState("due");
  const deck = useApi<Card[]>(`/flashcards${qs({ origin: origin === "all" ? "real" : origin, lang, scope })}`);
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
        <h1 className="mr-auto text-xl font-semibold">刷题卡片 <span className="text-sm font-normal text-muted">· {LANG_LABEL[lang]}</span></h1>
        <div className="flex rounded-lg bg-[#f1f0ec] p-0.5 text-xs">
          {SCOPES.map((s) => (
            <button key={s.key} onClick={() => setScope(s.key)} className={`rounded-md px-2.5 py-1 ${scope === s.key ? "bg-surface font-semibold shadow-sm" : "text-muted"}`}>{s.label}</button>
          ))}
        </div>
        <label className="flex items-center gap-1 text-xs text-muted"><input type="checkbox" checked={shuffle} onChange={(e) => setShuffle(e.target.checked)} />打乱</label>
      </div>

      {deck.loading && !deck.data ? <Loading /> : deck.error ? <ErrorBox error={deck.error} /> : !card ? (
        <div className="rounded-2xl border border-border bg-surface p-8 text-center">
          <div className="text-4xl">🎉</div>
          <p className="mt-2 font-semibold">{total ? `这一轮刷完了：${reviewed} 张` : scope === "due" ? "今天没有要复习的卡片" : "没有卡片"}</p>
          {reviewed > 0 && <p className="mt-1 text-sm text-muted">{RATINGS.map((r) => `${r.label} ${done[r.key] || 0}`).join(" · ")}</p>}
          <div className="mt-4 flex justify-center gap-2">
            {scope === "due" && <button onClick={() => setScope("all")} className="rounded-lg border border-border px-3 py-1.5 text-sm">刷全部卡片</button>}
            <button onClick={() => deck.reload()} className="rounded-lg bg-accent px-3 py-1.5 text-sm text-white">重新开始</button>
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
              {card.new ? <span className="rounded-full bg-blue-50 px-2 py-0.5 text-blue-700">新卡</span> : <span>上次：{RATINGS.find((r) => r.key === card.last_rating)?.label || card.last_rating}</span>}
              {card.times_asked > 0 ? <span>· 被问过 {card.times_asked} 次</span> : <span>· 准备题</span>}
              {card.companies.slice(0, 4).map((c) => <span key={c} className="inline-flex items-center gap-1"><CompanyDot name={c} size={14} />{c}</span>)}
            </div>
            <p className="text-lg font-semibold leading-relaxed">{card.text}</p>
            {card.group && card.group !== card.text && <p className="mt-1 text-xs text-muted">题组：{card.group}</p>}

            {!flipped && (
              <div className="mt-4 space-y-3">
                {answerOpen ? (
                  <>
                    <VoiceInput defaultLang={lang === "en" ? "en" : "zh"} onText={(t) => { setVoiceUsed(true); setDraft((d) => (d ? d + " " : "") + t.trim()); }} />
                    <textarea rows={4} value={draft} onChange={(e) => setDraft(e.target.value)} placeholder="说或写你的回答（会存成一次练习）…"
                      className="w-full rounded-lg border border-border bg-background p-2 text-sm outline-none focus:border-accent" />
                  </>
                ) : (
                  <button onClick={() => setAnswerOpen(true)} className="text-sm text-accent">🎙 录下 / 写下我的回答（可选）</button>
                )}
                <button onClick={flip} className="w-full rounded-xl bg-accent py-3 text-base font-semibold text-white">翻卡看答案 <span className="hidden text-xs opacity-70 md:inline">（空格）</span></button>
              </div>
            )}
          </div>

          {/* back */}
          {flipped && (
            <div className="space-y-3">
              {draft.trim() && (
                <div className="rounded-2xl border border-border bg-surface p-4">
                  <div className="mb-1 text-xs font-semibold text-muted">你刚才的回答（已存为练习）</div>
                  <p className="whitespace-pre-wrap text-sm">{draft}</p>
                </div>
              )}
              <div className="rounded-2xl border border-green-200 bg-green-50/40 p-4">
                {coach.loading && !coach.data ? <Loading /> : ref ? (
                  <>
                    <div className="mb-1 text-xs font-semibold text-green-800">{ref.label}</div>
                    <p className="whitespace-pre-wrap text-[15px] leading-relaxed">{ref.text}</p>
                  </>
                ) : <p className="text-sm text-muted">这题还没有任何参考答案。去完整页面写一个练习回答吧。</p>}
              </div>
              {coach.data && <Extras c={coach.data} usedText={ref?.text} />}
              <Link href={`/questions/${card.question_id}`} className="block text-right text-xs text-accent">完整页面（过往回答、推荐答案）→</Link>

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
  const notes = c.past.flatMap((p: any) => p.review_notes.map((n: any) => ({ ...n, company: p.company }))).filter((n: any) => n.text !== usedText);
  const pastAns = c.past.filter((p: any) => p.answer && p.answer !== usedText);
  const fus = c.past.flatMap((p: any) => p.follow_ups);
  if (!notes.length && !pastAns.length && !fus.length) return null;
  return (
    <div className="space-y-2 text-sm">
      {notes.length > 0 && (
        <details className="rounded-xl border border-amber-200 bg-amber-50/60 p-3" open>
          <summary className="cursor-pointer text-xs font-semibold text-amber-800">复盘要点（{notes.length}）</summary>
          {notes.map((n: any, k: number) => <div key={k} className="mt-2"><div className="text-xs text-amber-800">{n.label}</div><p className="whitespace-pre-wrap">{n.text}</p></div>)}
        </details>
      )}
      {pastAns.length > 0 && (
        <details className="rounded-xl border border-border bg-surface p-3">
          <summary className="cursor-pointer text-xs font-semibold text-muted">面试时你是怎么答的（{pastAns.length}）</summary>
          {pastAns.map((p: any) => <div key={p.instance_id} className="mt-2"><div className="text-xs text-muted">{p.company} · {p.stage}</div><p className="whitespace-pre-wrap">{p.answer}</p></div>)}
        </details>
      )}
      {fus.length > 0 && (
        <details className="rounded-xl border border-border bg-surface p-3">
          <summary className="cursor-pointer text-xs font-semibold text-muted">可能的追问（{fus.length}）</summary>
          <ul className="mt-1 list-disc pl-5">{fus.map((f: any, k: number) => <li key={k}>{f.question}</li>)}</ul>
        </details>
      )}
    </div>
  );
}
