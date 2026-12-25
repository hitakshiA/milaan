import { useEffect, useRef, useState } from "react";
import { api } from "../lib/api";
import { go, href } from "../lib/router";
import { useLoad } from "../lib/store";
import { Mark } from "../ui/Shell";
import "./welcome/scripts";
import "./welcome/page.css";
import { Catches } from "./welcome/Catches";
import { Close, Cost, Faq } from "./welcome/End";
import { Desk } from "./welcome/Desk";
import { Engine } from "./welcome/Engine";
import { Meet } from "./welcome/Meet";
import { Overbill } from "./welcome/Overbill";
import { jump, Roll } from "./welcome/parts";
import { Office, People } from "./welcome/People";
import { Tongues, Wanted } from "./welcome/Rooms";
import { Research } from "./welcome/Research";
import { Take } from "./welcome/Take";
import { Tape, Today } from "./welcome/Today";
import { Walk } from "./welcome/Walk";
import { Whole } from "./welcome/Whole";

const LINKS: [string, string][] = [["how", "How it works"], ["engine", "Inside"], ["models", "The models"], ["catches", "What it catches"], ["research", "Research"], ["who", "Who it is for"], ["cost", "Cost"]];
/** The name, the parts of the page and the way in. On a small screen the bar stays at the top of the window and the parts stand in a list under it. */
function Bar() {
  const [open, setOpen] = useState(false), bar = useRef<HTMLElement>(null), door = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (!open) return;
    const key = (e: KeyboardEvent) => { if (e.key === "Escape") { setOpen(false); door.current?.focus(); } }, off = (e: Event) => { if (!bar.current?.contains(e.target as Node)) setOpen(false); };
    addEventListener("keydown", key); addEventListener("pointerdown", off); addEventListener("focusin", off); return () => { removeEventListener("keydown", key); removeEventListener("pointerdown", off); removeEventListener("focusin", off); };
  }, [open]);
  return (
    <header ref={bar} className="room relative z-30 flex h-[76px] items-center justify-between gap-8 bg-[var(--paper)] max-[900px]:sticky max-[900px]:top-0 max-[900px]:h-16 max-[900px]:gap-3 max-[380px]:[&_.go]:!px-3"><a href={href("welcome")} aria-label="Milaan" className="flex items-center gap-3 text-[24px] font-semibold tracking-[-0.035em]"><Mark size={30} />Milaan</a>
      <nav aria-label="On this page" className="flex items-center gap-[clamp(18px,2.2vw,32px)] max-[900px]:gap-2"><span className="flex shrink-0 gap-[clamp(18px,2.2vw,32px)] whitespace-nowrap max-[1160px]:[&>*:nth-child(n+6)]:hidden max-[900px]:hidden">{LINKS.map(([id, w]) => <button key={id} type="button" onClick={() => jump(id)}><Roll>{w}</Roll></button>)}</span><button type="button" className="go sm" onClick={() => go()}>Try it</button>
        <span className="min-[901px]:hidden"><button ref={door} type="button" className="go sm plain" aria-expanded={open} aria-controls="parts-list" onClick={() => setOpen(!open)}>{open ? "Close" : "Menu"}</button></span>
        <ul id="parts-list" hidden={!open} className="room absolute inset-x-0 top-full max-h-[calc(100svh-64px)] overflow-y-auto border-b-2 border-[var(--night)] bg-[var(--paper)] pt-1 pb-4 min-[901px]:hidden">{LINKS.map(([id, w]) => <li key={id}><button type="button" className="block min-h-[52px] w-full text-left text-[20px] font-medium tracking-[-0.02em]" onClick={() => { setOpen(false); jump(id); }}>{w}</button></li>)}</ul></nav></header>
  );
}
/** The first page, for somebody who has never heard of a measurement book. Each field has the colour of an answer. It is always light: the colours carry the meaning. */
export function Welcome({ theme, to }: { theme: string; to?: string }) {
  const q = useLoad("quality", api.quality).data;
  useEffect(() => { const d = document.documentElement.dataset; d.theme = "light"; return () => { d.theme = theme; }; }, [theme]);
  // An address can name a part of the page. The fields above it take their final height first.
  useEffect(() => { if (!to) return; const f = () => document.getElementById(to)?.scrollIntoView({ behavior: "auto" }), a = requestAnimationFrame(f), b = setTimeout(f, 350); return () => { cancelAnimationFrame(a); clearTimeout(b); }; }, [to, !q]);
  return (
    <div className="lp">
      <Bar />
      <main id="main" tabIndex={-1} className="outline-none"><Meet /><Tape /><Today /><Walk /><Overbill /><Engine q={q} /><Take /><Catches /><Whole /><div className="relative"><Wanted /><Tongues /></div><Research q={q} /><People /><Office /><Desk /><Cost q={q} /><Faq /></main>
      <Close />
    </div>
  );
}
