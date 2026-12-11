"use client";
import { useEffect, useRef, useState } from "react";

/**
 * Dictation button using the browser's built-in speech recognition (Web Speech API).
 * Costs no AI tokens. In Chrome the audio is processed by Google's speech service; Safari uses Apple's.
 * Appends recognised text to the parent via onText(finalChunk).
 */
export function VoiceInput({ onText, defaultLang = "zh" }: { onText: (t: string) => void; defaultLang?: "zh" | "en" }) {
  const [lang, setLang] = useState<"zh" | "en">(defaultLang);
  const [on, setOn] = useState(false);
  const [interim, setInterim] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const rec = useRef<any>(null);
  const want = useRef(false);
  const [supported, setSupported] = useState(true);

  useEffect(() => {
    setSupported(!!((window as any).SpeechRecognition || (window as any).webkitSpeechRecognition));
    return () => { want.current = false; rec.current?.stop(); };
  }, []);

  const start = (l = lang) => {
    const SR = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    const r = new SR();
    r.lang = l === "zh" ? "zh-CN" : "en-US";
    r.continuous = true;
    r.interimResults = true;
    r.onresult = (e: any) => {
      let tmp = "";
      for (let i = e.resultIndex; i < e.results.length; i++) {
        const t = e.results[i][0].transcript;
        if (e.results[i].isFinal) onText(t);
        else tmp += t;
      }
      setInterim(tmp);
    };
    r.onerror = (e: any) => {
      if (e.error === "no-speech" || e.error === "aborted") return;
      setErr(e.error === "not-allowed" ? "麦克风权限被拒绝 — 在浏览器地址栏允许麦克风" : `语音识别出错：${e.error}`);
      want.current = false;
      setOn(false);
    };
    r.onend = () => { setInterim(""); if (want.current) r.start(); else setOn(false); }; // browsers stop after silence; keep going until user stops
    rec.current = r;
    want.current = true;
    setErr(null);
    r.start();
    setOn(true);
  };
  const stop = () => { want.current = false; rec.current?.stop(); };
  const switchLang = (l: "zh" | "en") => {
    setLang(l);
    if (on) { want.current = false; rec.current?.stop(); setTimeout(() => start(l), 300); }
  };

  if (!supported) return <p className="text-xs text-muted">这个浏览器不支持语音输入，请用 Chrome 或 Safari 打开。</p>;
  return (
    <div className="space-y-1">
      <div className="flex flex-wrap items-center gap-2">
        <button type="button" onClick={() => (on ? stop() : start())}
          className={`inline-flex items-center gap-2 rounded-full px-4 py-1.5 text-sm font-semibold text-white shadow-sm transition ${on ? "bg-red-600 animate-pulse" : "bg-accent hover:opacity-90"}`}>
          <span className={`h-2.5 w-2.5 rounded-full ${on ? "bg-white" : "bg-white/80"}`} />
          {on ? "停止录音" : "🎙 语音回答"}
        </button>
        <div className="inline-flex overflow-hidden rounded-full border border-border text-xs">
          {(["zh", "en"] as const).map((l) => (
            <button key={l} type="button" onClick={() => switchLang(l)} className={`px-3 py-1 ${lang === l ? "bg-foreground text-white" : "text-muted"}`}>
              {l === "zh" ? "中文" : "English"}
            </button>
          ))}
        </div>
        <span className="text-[11px] text-muted">浏览器自带识别 · 不耗 AI token · Chrome 会把音频交给 Google 语音服务识别</span>
      </div>
      {interim && <p className="text-sm italic text-muted">…{interim}</p>}
      {err && <p className="text-xs text-red-600">{err}</p>}
    </div>
  );
}
