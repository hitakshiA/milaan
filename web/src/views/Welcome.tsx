import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { api } from "../lib/api";
import { href } from "../lib/router";
import { useLoad } from "../lib/store";
import { cn } from "../kit/cn";
import { Mark } from "../ui/Shell";
import { startTour } from "../ui/Tour";
import "./welcome/page.css";
import "../assets/letters/letters.css";
import { useAhead } from "./welcome/pic";
import { Catches } from "./welcome/Catches";
import { Close, Cost, Faq } from "./welcome/End";
import { Desk } from "./welcome/Desk";
import { Engine } from "./welcome/Engine";
import { Example } from "./welcome/Example";
import { Fit } from "./welcome/Fit";
import { Meet } from "./welcome/Meet";
import { Audit, Ours } from "./welcome/Ours";
import { Overbill } from "./welcome/Overbill";
import { jump, Roll } from "./welcome/parts";
import { Office } from "./welcome/Office";
import { Tongues, Wanted } from "./welcome/Rooms";
import { Research } from "./welcome/Research";
import { Take } from "./welcome/Take";
import { Tape, Today } from "./welcome/Today";
import { Walk } from "./welcome/Walk";
import { Ways } from "./welcome/Ways";
import { Whole } from "./welcome/Whole";

const LINKS: [string, string][] = [["how", "How it works"], ["example", "Example"], ["who", "Who it is for"], ["engine", "Inside"], ["models", "Our models"], ["catches", "What it catches"], ["research", "Research"], ["cost", "Cost"]];
/** The name, the parts of the page and the way in. On a small screen the bar stays at the top of the window and the parts stand in a list under it. */
function Bar() {
  const [open, setOpen] = useState(false), bar = useRef<HTMLElement>(null), door = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (!open) return;
    const key = (e: KeyboardEvent) => { if (e.key === "Escape") { setOpen(false); door.current?.focus(); } }, off = (e: Event) => { if (!bar.current?.contains(e.target as Node)) setOpen(false); };
    addEventListener("keydown", key); addEventListener("pointerdown", off); addEventListener("focusin", off); return () => { removeEventListener("keydown", key); removeEventListener("pointerdown", off); removeEventListener("focusin", off); };
  }, [open]);
  return (
    <header ref={bar} className="room relative z-30 flex h-[76px] items-center justify-between gap-8 bg-[var(--paper)] max-[900px]:sticky max-[900px]:top-0 max-[900px]:h-16 max-[900px]:gap-3 max-[380px]:[&_.go]:!px-3"><a href={href("welcome")} aria-label="Milaan" onClick={() => { setOpen(false); scrollTo({ top: 0, behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" }); }} className="flex items-center gap-3 text-[24px] font-semibold tracking-[-0.035em]"><Mark size={30} />Milaan</a>
      <nav aria-label="On this page" className="flex items-center gap-[clamp(18px,2.2vw,32px)] max-[900px]:gap-2"><span className="flex shrink-0 gap-[clamp(18px,2.2vw,32px)] whitespace-nowrap max-[1160px]:[&>*:nth-child(n+6)]:hidden max-[900px]:hidden">{LINKS.map(([id, w]) => <button key={id} type="button" onClick={() => jump(id)}><Roll>{w}</Roll></button>)}</span><button type="button" className="go sm" onClick={startTour}><span className="max-[480px]:hidden">Enter the&nbsp;</span><span className="max-[480px]:capitalize">demo</span></button>
        <span className="min-[901px]:hidden"><button ref={door} type="button" className="go sm plain" aria-expanded={open} aria-controls="parts-list" onClick={() => setOpen(!open)}>{open ? "Close" : "Menu"}</button></span>
        <ul id="parts-list" hidden={!open} className="room absolute inset-x-0 top-full max-h-[calc(100svh-64px)] overflow-y-auto border-b-2 border-[var(--night)] bg-[var(--paper)] pt-1 pb-4 min-[901px]:hidden">{LINKS.map(([id, w]) => <li key={id}><button type="button" className="block min-h-[52px] w-full text-left text-[20px] font-medium tracking-[-0.02em]" onClick={() => { setOpen(false); jump(id); }}>{w}</button></li>)}</ul></nav></header>
  );
}
/** Whoever reloads the page or comes back from the app finds the place they left. The browser looks for it before the page is built, so the place is kept with the entry in the history. It counts until somebody scrolls on. */
function usePlace(ready: boolean) {
  const at = useRef(Number(history.state?.y) || 0);
  useEffect(() => {
    let t = 0; const keep = () => { clearTimeout(t); t = window.setTimeout(() => history.replaceState({ ...history.state, y: Math.round(scrollY) }, ""), 150); }, free = () => { at.current = 0; }, own = ["wheel", "touchmove", "pointerdown", "keydown"];
    addEventListener("scroll", keep, { passive: true }); own.forEach((k) => addEventListener(k, free, { passive: true })); return () => { clearTimeout(t); removeEventListener("scroll", keep); own.forEach((k) => removeEventListener(k, free)); };
  }, []);
  useLayoutEffect(() => { const y = at.current, f = () => { if (at.current) scrollTo(0, y); }; if (!y) return; f(); const t = setTimeout(() => { f(); if (ready) at.current = 0; }, 350); return () => clearTimeout(t); }, [ready]);
  return at;
}
/** The first page, for somebody who has never heard of a measurement book. Each field has the colour of an answer. It is always light: the colours carry the meaning. */
export function Welcome({ theme, to }: { theme: string; to?: string }) {
  const q = useLoad("quality", api.quality).data, place = usePlace(!!q), at = useRef<HTMLDivElement>(null), stands = useAhead(at);
  useEffect(() => { const d = document.documentElement.dataset; d.theme = "light"; return () => { d.theme = theme; }; }, [theme]);
  // An address can name a part of the page. The fields above it take their final height first.
  useEffect(() => { if (!to || place.current) return; const f = () => document.getElementById(to)?.scrollIntoView({ behavior: "auto" }), a = requestAnimationFrame(f), b = setTimeout(f, 350); return () => { cancelAnimationFrame(a); clearTimeout(b); }; }, [to, !q, place]);
  return (
    <div ref={at} className={cn("lp", stands && "stands")}>
      <Bar />
      <main id="main" tabIndex={-1} className="outline-none"><Meet /><Tape /><Ours /><Today /><Audit /><Walk /><Overbill /><Example /><Fit /><Engine q={q} /><Take /><Catches /><Whole /><div className="relative"><Wanted /><Tongues /></div><Research q={q} /><Office /><Desk /><Cost q={q} /><Faq /></main>
      <Close />
      <Ways />
    </div>
  );
}
