"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { ReactNode, useEffect, useState } from "react";
import { ChevronDown, ChevronRight, Home } from "lucide-react";
import {
  BarChart3, BookOpen, Briefcase, Dumbbell, Layers, FileUp, Gauge, Library, LineChart, MessagesSquare, Search, Settings, Sigma, Target, Workflow,
} from "lucide-react";
import { LANG_LABEL, Lang, LangContext, Origin, OriginContext } from "@/lib/hooks";
import { cx } from "./ui";

const CORE = [
  { href: "/interviews", label: "Interview records", hint: "Add & review past interviews", icon: MessagesSquare, n: 1 },
  { href: "/review", label: "Review by question", hint: "Every ask of a question, grouped", icon: BookOpen, n: 2 },
  { href: "/cases", label: "Case bank", hint: "Structured breakdown of your cases", icon: Briefcase, n: 3 },
  { href: "/cards", label: "Flashcards 刷题卡片", hint: "Question → answer out loud → flip → next", icon: Layers, n: 4 },
];

const MORE = [
  { href: "/questions", label: "Question list", icon: BookOpen },
  { href: "/practice", label: "Practice Studio", icon: Dumbbell },
  { href: "/prep", label: "JD preparation", icon: Target },
  { href: "/metrics", label: "Metrics library", icon: Sigma },
  { href: "/frameworks", label: "Framework library", icon: Workflow },
  { href: "/research", label: "Industry & research", icon: Library },
  { href: "/import", label: "Document import", icon: FileUp },
  { href: "/search", label: "Ask & graph", icon: BarChart3 },
  { href: "/dashboard", label: "Analytics dashboard", icon: Gauge },
  { href: "/progress", label: "Progress analytics", icon: LineChart },
  { href: "/settings", label: "Settings", icon: Settings },
];

export default function Shell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const [origin, setOriginState] = useState<Origin>("all");
  const [q, setQ] = useState("");
  const [lang, setLangState] = useState<Lang>("all");
  useEffect(() => {
    const l = localStorage.getItem("ci-lang") as Lang | null;
    if (l) setLangState(l);
  }, []);
  const setLang = (l: Lang) => {
    setLangState(l);
    localStorage.setItem("ci-lang", l);
  };
  const inMore = MORE.some((m) => pathname.startsWith(m.href));
  const [moreOpen, setMoreOpen] = useState(false);
  useEffect(() => {
    if (inMore) setMoreOpen(true);
  }, [inMore]);
  useEffect(() => {
    const saved = localStorage.getItem("ci-origin") as Origin | null;
    if (saved) setOriginState(saved);
  }, []);
  const setOrigin = (o: Origin) => {
    setOriginState(o);
    localStorage.setItem("ci-origin", o);
  };
  return (
    <OriginContext.Provider value={{ origin, setOrigin }}>
      <LangContext.Provider value={{ lang, setLang }}>
      <div className="flex min-h-screen">
        <aside className="sticky top-0 hidden h-screen w-60 shrink-0 flex-col border-r border-border bg-surface md:flex">
          <div className="px-4 pb-3 pt-4">
            <div className="text-[15px] font-semibold tracking-tight">Career Intelligence</div>
            <div className="text-xs text-muted">Personal knowledge & interview OS</div>
          </div>
          <div className="px-3 pb-2">
            <div className="grid grid-cols-3 gap-1 rounded-lg bg-[#f1f0ec] p-0.5">
              {(["zh", "en", "all"] as Lang[]).map((l) => (
                <button key={l} onClick={() => setLang(l)}
                  className={cx("rounded-md py-1.5 text-xs", lang === l ? "bg-surface font-semibold text-[#1c5cab] shadow-sm" : "text-muted")}>
                  {LANG_LABEL[l]}
                </button>
              ))}
            </div>
          </div>
          <nav className="flex-1 overflow-y-auto px-2">
            <NavLink href="/" active={pathname === "/"} icon={Home} label="Home" />
            <div className="mb-1 mt-3 px-2.5 text-[11px] font-medium uppercase tracking-wide text-muted">Core</div>
            <div className="space-y-0.5">
              {CORE.map(({ href, label, hint, icon, n }) => (
                <NavLink key={href} href={href} active={pathname.startsWith(href)} icon={icon} label={label} hint={hint} n={n} />
              ))}
            </div>
            <button
              onClick={() => setMoreOpen(!moreOpen)}
              className="mb-1 mt-5 flex w-full items-center gap-1 px-2.5 text-[11px] font-medium uppercase tracking-wide text-muted hover:text-[#3d3c39]"
            >
              {moreOpen ? <ChevronDown size={12} /> : <ChevronRight size={12} />} More tools
            </button>
            {moreOpen && (
              <div className="space-y-0.5 pb-3">
                {MORE.map(({ href, label, icon }) => (
                  <NavLink key={href} href={href} active={pathname.startsWith(href)} icon={icon} label={label} small />
                ))}
              </div>
            )}
          </nav>
          <div className="border-t border-border p-3">
            <div className="mb-1.5 text-[11px] font-medium uppercase tracking-wide text-muted">Data shown</div>
            <div className="grid grid-cols-3 gap-1 rounded-lg bg-[#f1f0ec] p-0.5">
              {(["all", "real", "demo"] as Origin[]).map((o) => (
                <button
                  key={o}
                  onClick={() => setOrigin(o)}
                  className={cx("rounded-md py-1 text-xs capitalize", origin === o ? "bg-surface font-medium shadow-sm" : "text-muted")}
                >
                  {o}
                </button>
              ))}
            </div>
            <p className="mt-1.5 text-[11px] leading-snug text-muted">
              Demo records are fictional and always tagged <b className="text-[#4a3bb0]">DEMO</b>.
            </p>
          </div>
        </aside>
        <div className="flex min-w-0 flex-1 flex-col">
          <header className="sticky top-0 z-10 flex h-14 items-center gap-3 border-b border-border bg-background/90 px-3 backdrop-blur md:px-6">
            <form
              className="relative w-full max-w-xl"
              onSubmit={(e) => {
                e.preventDefault();
                if (q.trim()) router.push(`/search?q=${encodeURIComponent(q.trim())}`);
              }}
            >
              <Search size={15} className="absolute left-3 top-2.5 text-muted" />
              <input
                value={q}
                onChange={(e) => setQ(e.target.value)}
                placeholder="Search interviews, questions and cases…"
                className="h-9 w-full rounded-lg border border-border bg-surface pl-9 pr-3 text-sm outline-none focus:border-accent"
              />
            </form>
            <div className="flex shrink-0 rounded-lg bg-[#f1f0ec] p-0.5 md:hidden">
              {(["zh", "en", "all"] as Lang[]).map((l) => (
                <button key={l} onClick={() => setLang(l)} className={cx("rounded-md px-2 py-1 text-xs", lang === l ? "bg-surface font-semibold text-[#1c5cab] shadow-sm" : "text-muted")}>
                  {l === "zh" ? "中" : l === "en" ? "EN" : "全"}
                </button>
              ))}
            </div>
            {origin !== "all" && (
              <span className={cx("hidden rounded-md px-2 py-1 text-xs font-medium md:inline", origin === "demo" ? "bg-[#efedfc] text-[#4a3bb0]" : "bg-[#e6f0fc] text-[#1c5cab]")}>
                Showing {origin} data only
              </span>
            )}
          </header>
          <main className="mx-auto w-full max-w-[1280px] flex-1 px-3 pb-24 pt-4 md:px-6 md:py-6">{children}</main>
        </div>
        {/* phone: bottom tabs for the core functions */}
        <nav className="fixed inset-x-0 bottom-0 z-20 grid grid-cols-5 border-t border-border bg-surface/95 pb-[env(safe-area-inset-bottom)] backdrop-blur md:hidden">
          {[{ href: "/", label: "Home", icon: Home }, ...CORE.map((c) => ({ ...c, label: ({ 1: "面试", 2: "题目", 3: "Case", 4: "刷卡" } as any)[c.n] }))].map(({ href, label, icon: Icon }) => {
            const active = href === "/" ? pathname === "/" : pathname.startsWith(href);
            return (
              <Link key={href} href={href} className={cx("flex flex-col items-center gap-0.5 py-2 text-[11px]", active ? "font-semibold text-accent" : "text-muted")}>
                <Icon size={20} />
                {label}
              </Link>
            );
          })}
        </nav>
      </div>
      </LangContext.Provider>
    </OriginContext.Provider>
  );
}

function NavLink({ href, active, icon: Icon, label, hint, n, small }: { href: string; active: boolean; icon: any; label: string; hint?: string; n?: number; small?: boolean }) {
  return (
    <Link
      href={href}
      className={cx(
        "flex items-start gap-2.5 rounded-lg px-2.5",
        small ? "py-1 text-[12.5px]" : "py-1.5 text-[13.5px]",
        active ? "bg-[#e6f0fc] font-medium text-[#1c5cab]" : small ? "text-muted hover:bg-[#f1f0ec] hover:text-[#3d3c39]" : "text-[#3d3c39] hover:bg-[#f1f0ec]",
      )}
    >
      {n ? (
        <span className={cx("mt-0.5 flex h-[18px] w-[18px] shrink-0 items-center justify-center rounded-full text-[11px] font-semibold", active ? "bg-[#1c5cab] text-white" : "bg-[#e9e8e3] text-[#52514e]")}>{n}</span>
      ) : (
        <Icon size={small ? 14 : 15} strokeWidth={1.8} className="mt-0.5 shrink-0" />
      )}
      <span className="min-w-0">
        {label}
        {hint && <span className="block text-[11px] font-normal leading-tight text-muted">{hint}</span>}
      </span>
    </Link>
  );
}
