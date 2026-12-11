"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import { EvaluationView } from "@/components/Review";
import { VoiceInput } from "@/components/VoiceInput";
import { CompanyDot, companyColor, tint } from "@/components/CaseColors";
import { Badge, Button, Card, ErrorBox, Loading, Textarea, fmtDate } from "@/components/ui";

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
  const lang: "zh" | "en" = (question?.language || "").startsWith("en") ? "en" : "zh";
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
      if (r?.feedback) { setMsg("✓ 已保存，AI 点评和改进版答案在下面「练习记录」最上面一条。"); setTimeout(() => document.getElementById("practice-log")?.scrollIntoView({ behavior: "smooth" }), 100); }
      if (!ai.active) setMsg("已保存。没有配置 AI key，所以这次没有打分；可以点「生成推荐答案」把它和过往回答汇总在一起。");
    } catch (e: any) { setMsg(e.message); }
    setBusy(null);
  };
  const del = async (aid: string) => { if (confirm("删除这条？")) { await api.del(`/answers/${aid}`); reload(); } };

  return (
    <div className="space-y-5">
      <div>
        <Link href="/review" className="text-xs text-muted hover:text-accent">← 题目复盘</Link>
        <h1 className="mt-1 text-xl font-semibold leading-snug">{question?.text || data.variants[0]?.text}</h1>
        <div className="mt-1 flex flex-wrap gap-2 text-xs text-muted">
          <span>被问到 {data.past.length} 次</span>· <span>准备稿 {data.prep.length}</span>· <span>练习 {data.practice.length}</span>
          {data.variants.length > 1 && <span>· 同组 {data.variants.length} 种问法</span>}
          <span className={`ml-auto rounded-full px-2 py-0.5 ${ai.active ? "bg-amber-100 text-amber-800" : "bg-gray-100"}`}>
            {ai.active ? `AI 已开启：${ai.model}（点击生成时会把这题的材料发给外部 API）` : "AI 未开启 · 全部离线，不发送任何数据"}
          </span>
        </div>
        {data.variants.length > 1 && (
          <details className="mt-2 text-xs text-muted">
            <summary className="cursor-pointer">看同组的其他问法</summary>
            <ul className="mt-1 space-y-0.5">{data.variants.map((v: any) => <li key={v.id}><Link href={`/questions/${v.id}`} className={v.id === id ? "font-semibold text-foreground" : "hover:text-accent"}>{v.text}</Link></li>)}</ul>
          </details>
        )}
      </div>

      {/* ① 推荐答案 */}
      <Section n="★" title="推荐答案总结" hint="基于你的过往回答 + 复盘改进 + 准备稿 + 练习" color="#16a34a">
        {rec ? (
          <div className="space-y-3">
            <div className="flex flex-wrap items-center gap-2 text-xs text-muted">
              <Badge color={recEv.generator === "offline" ? "gray" : "green"}>{recEv.generator === "offline" ? "离线汇总（未改写）" : `AI 生成 · ${recEv.generator}`}</Badge>
              <span>{fmtDate(rec.created_at)}</span>
              {recEv.base_from && <span>· 底稿来自：{recEv.base_from}</span>}
              {data.recommended.length > 1 && <span>· 共 {data.recommended.length} 个版本，旧版本保留</span>}
            </div>
            <div className="rounded-xl border border-green-200 bg-white p-4 text-[15px] leading-relaxed whitespace-pre-wrap">{rec.text || "（没有可用的底稿）"}</div>
            <div className="grid gap-3 md:grid-cols-2">
              <List title="✅ 比过往回答好在哪" items={recEv.what_improved} tone="#16a34a" />
              <List title="👍 之前做对、要保留的" items={recEv.keep} tone="#0284c7" />
              <List title="⚠️ 要避免（来自复盘）" items={recEv.avoid} tone="#dc2626" />
              <List title="↳ 可能的追问" items={recEv.likely_follow_ups} tone="#7c3aed" />
              <List title="❓ 需要你补的真实信息" items={recEv.missing_facts} tone="#a16207" />
            </div>
            {recEv.generator === "offline" && (
              <p className="text-xs text-muted">离线模式只会挑出你已有的最佳版本、列出复盘里的改进点，不会改写或编造。设置 ANTHROPIC_API_KEY 后，这里会把所有回答融合成一个新的推荐答案（每次点击约几千 token）。</p>
            )}
          </div>
        ) : (
          <p className="text-sm text-muted">还没有推荐答案。点下面按钮，用这道题的所有材料生成一个。</p>
        )}
        <Button size="sm" variant="primary" className="mt-3" loading={busy === "rec"} onClick={recommend}>
          {rec ? "根据最新材料重新生成" : "生成推荐答案"}{ai.active ? "（调用 AI）" : "（离线）"}
        </Button>
        {rec && <button className="ml-3 text-xs text-muted hover:text-red-600" onClick={() => del(rec.id)}>删除这个版本</button>}
      </Section>

      {/* ② 新练习 */}
      <div id="practice" className="scroll-mt-20" />
      <Section n="✎" title="新练习一次" hint="说或写，保存后会加到下面的练习记录里" color="#2a78d6">
        {question?.text && <p className="mb-3 rounded-lg bg-white/70 px-3 py-2 text-[15px] font-medium leading-snug">Q：{question.text}</p>}
        <VoiceInput defaultLang={lang} onText={(t) => { setVoiceUsed(true); setDraft((d) => (d ? d + (lang === "zh" ? "" : " ") : "") + t.trim()); }} />
        <Textarea ref={boxRef} rows={6} className="mt-2" placeholder="点「语音回答」直接说，或者在这里打字…" value={draft} onChange={(e) => setDraft(e.target.value)} />
        <div className="mt-2 flex flex-wrap items-center gap-3">
          <Button size="sm" variant="primary" disabled={!draft.trim()} loading={busy === "prac"} onClick={savePractice}>
            {busy === "prac" && ai.active ? "AI 点评中（约半分钟）…" : `保存练习${ai.active ? " + AI 点评" : ""}`}
          </Button>
          {draft && <button className="text-xs text-muted" onClick={() => { setDraft(""); setVoiceUsed(false); }}>清空</button>}
          <span className="text-xs text-muted">{draft.length} 字</span>
        </div>
        {msg && <p className="mt-2 text-sm text-amber-700">{msg}</p>}
      </Section>

      {/* ③ 过往面试回答 + 改进 */}
      <Section n="1" title="过往面试里的回答 & 之后的改进" hint={`${data.past.length} 次 · ${reviewCount} 条复盘`} color="#7c3aed">
        {data.past.length === 0 ? <p className="text-sm text-muted">这道题还没在记录的面试里出现过（只在准备稿里）。</p> : (
          <div className="space-y-4">
            {data.past.map((p: any) => (
              <div key={p.instance_id} className="rounded-xl border bg-white p-4" style={{ borderLeft: `4px solid ${companyColor(p.company)}` }}>
                <div className="mb-2 flex flex-wrap items-center gap-2 text-sm">
                  <CompanyDot name={p.company} size={22} />
                  <Link href={`/interviews/${p.interview_id}`} className="font-semibold hover:text-accent">{p.company}</Link>
                  <span className="text-muted">{p.stage} {p.date && `· ${fmtDate(p.date)}`}</span>
                  {p.language && <Badge color={p.language === "en" ? "blue" : "gray"}>{p.language === "en" ? "English" : p.language === "zh" ? "中文" : "混合"}</Badge>}
                  {p.is_follow_up && <Badge color="blue">追问</Badge>}
                </div>
                <div className="text-sm text-muted">问：“{p.question}”</div>
                <div className="mt-2 text-xs font-semibold text-muted">我当时的回答{p.answer_label ? ` · ${p.answer_label}` : ""}</div>
                <p className="whitespace-pre-wrap text-sm">{p.answer || <span className="text-muted">（没有记录）</span>}</p>
                {p.review_notes.map((n: any, i: number) => (
                  <div key={i} className="mt-3 rounded-lg border-l-4 border-amber-400 bg-amber-50 p-3">
                    <div className="text-xs font-semibold text-amber-800">改进 · {n.label}</div>
                    <p className="whitespace-pre-wrap text-sm">{n.text}</p>
                  </div>
                ))}
                {p.follow_ups.length > 0 && (
                  <div className="mt-3 space-y-1 text-sm">
                    {p.follow_ups.map((f: any, i: number) => (
                      <div key={i}><span className="text-muted">↳ 追问：</span>{f.question}{f.answer && <div className="pl-5 text-muted">{f.answer}</div>}</div>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </Section>

      {/* ④ 练习记录 */}
      <div id="practice-log" className="scroll-mt-20" />
      <Section n="2" title="练习记录" hint="新的在上面" color="#0891b2">
        {data.practice.length === 0 ? <p className="text-sm text-muted">还没有练习。</p> : (
          <div className="space-y-3">
            {[...data.practice].reverse().map((a: any, i: number) => (
              <div key={a.id} className="rounded-xl border bg-white p-4">
                <div className="mb-1 flex items-center gap-2 text-xs text-muted">
                  <Badge color="blue">{a.label}</Badge> {fmtDate(a.created_at)}
                  {a.overall_score != null && <span>· {a.overall_score.toFixed(1)} / 5</span>}
                  <button className="ml-auto hover:text-red-600" onClick={() => del(a.id)}>删除</button>
                </div>
                <p className="whitespace-pre-wrap text-sm">{a.text}</p>
                {a.evaluation && <details className="mt-2" open={i === 0}><summary className="cursor-pointer text-xs text-accent">看 AI 点评</summary><EvaluationView ev={a.evaluation} /></details>}
              </div>
            ))}
          </div>
        )}
      </Section>

      {/* ⑤ 准备稿 */}
      <Section n="3" title="准备稿" hint={`${data.prep.length} 份 · 来自你的文档，不会被改动`} color="#a16207">
        {data.prep.length === 0 ? <p className="text-sm text-muted">没有准备稿。</p> : (
          <>
            <button className="text-sm text-accent" onClick={() => setOpenPrep(!openPrep)}>{openPrep ? "收起" : `展开 ${data.prep.length} 份准备稿`}</button>
            {openPrep && (
              <div className="mt-2 space-y-3">
                {data.prep.map((a: any) => (
                  <div key={a.id} className="rounded-xl border bg-white p-4">
                    <div className="mb-1 text-xs font-semibold text-muted">{a.label}{a.question_text && a.question_id !== id ? ` · 问法：${a.question_text}` : ""}</div>
                    <p className="whitespace-pre-wrap text-sm">{a.text}</p>
                  </div>
                ))}
              </div>
            )}
          </>
        )}
      </Section>

      {data.cases.length > 0 && (
        <Card title="这道题用到的 case">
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
