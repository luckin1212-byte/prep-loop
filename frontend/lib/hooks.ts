"use client";
import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { api } from "./api";

export type Origin = "all" | "demo" | "real";

export const OriginContext = createContext<{ origin: Origin; setOrigin: (o: Origin) => void }>({
  origin: "all",
  setOrigin: () => {},
});

export function useOrigin() {
  return useContext(OriginContext);
}

/** Language filter for interviews/questions. The UI always uses "all"; the API also accepts "en" / "zh". */
export type Lang = "all" | "zh" | "en";
export const LangContext = createContext<{ lang: Lang; setLang: (l: Lang) => void }>({ lang: "all", setLang: () => {} });
export function useLang() {
  return useContext(LangContext);
}
export const LANG_LABEL: Record<Lang, string> = { all: "All", zh: "Chinese", en: "English" };

/** Fetch JSON from the API; re-runs when `path` changes. `path=null` skips. */
export function useApi<T = any>(path: string | null) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState<boolean>(!!path);
  const latest = useRef<string | null>(path);
  latest.current = path;
  const reload = useCallback(async () => {
    if (!path) return;
    setLoading(true);
    try {
      const res = await api.get<T>(path);
      if (latest.current !== path) return; // a newer request (e.g. language/origin switched) superseded this one
      setData(res);
      setError(null);
    } catch (e: any) {
      if (latest.current === path) setError(e.message || String(e));
    } finally {
      if (latest.current === path) setLoading(false);
    }
  }, [path]);
  useEffect(() => {
    reload();
  }, [reload]);
  return { data, error, loading, reload, setData };
}

/** For pages that need one data set: "all" means your real data once you have any, otherwise the demo data. */
export function useEffectiveOrigin(): "demo" | "real" | null {
  const { origin } = useOrigin();
  const real = useApi<any[]>(origin === "all" ? "/interviews?origin=real" : null);
  if (origin !== "all") return origin;
  if (!real.data) return null; // still checking
  return real.data.length ? "real" : "demo";
}

let taxonomyCache: any = null;
export function useTaxonomy() {
  const [t, setT] = useState<any>(taxonomyCache);
  useEffect(() => {
    if (!taxonomyCache) api.get("/taxonomy").then((x) => setT((taxonomyCache = x)));
  }, []);
  return t;
}

/** Read a URL query param on the client without a Suspense boundary. */
export function useQueryParam(name: string): string | null {
  const [v, setV] = useState<string | null>(null);
  useEffect(() => {
    setV(new URLSearchParams(window.location.search).get(name));
  }, [name]);
  return v;
}
