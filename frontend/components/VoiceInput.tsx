"use client";
import { useEffect, useRef, useState } from "react";

/**
 * Dictation button using the browser's built-in speech recognition (Web Speech API).
 * Costs no AI tokens. In Chrome the audio is processed by Google's speech service; Safari uses Apple's.
 * Appends recognised text to the parent via onText(finalChunk).
 */
export function VoiceInput({ onText }: { onText: (t: string) => void }) {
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

  const start = () => {
    const SR = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    const r = new SR();
    r.lang = "en-US";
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
      setErr(e.error === "not-allowed" ? "Microphone permission denied — allow the microphone in your browser’s address bar" : `Speech recognition error: ${e.error}`);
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

  if (!supported) return <p className="text-xs text-muted">This browser does not support voice input. Open the app in Chrome or Safari.</p>;
  return (
    <div className="space-y-1">
      <div className="flex flex-wrap items-center gap-2">
        <button type="button" onClick={() => (on ? stop() : start())}
          className={`inline-flex items-center gap-2 rounded-full px-4 py-1.5 text-sm font-semibold text-white shadow-sm transition ${on ? "bg-red-600 animate-pulse" : "bg-accent hover:opacity-90"}`}>
          <span className={`h-2.5 w-2.5 rounded-full ${on ? "bg-white" : "bg-white/80"}`} />
          {on ? "Stop recording" : "🎙 Answer by voice"}
        </button>
        <span className="text-[11px] text-muted">Uses your browser’s built-in speech recognition · no AI tokens · Chrome sends the audio to Google’s speech service</span>
      </div>
      {interim && <p className="text-sm italic text-muted">…{interim}</p>}
      {err && <p className="text-xs text-red-600">{err}</p>}
    </div>
  );
}
