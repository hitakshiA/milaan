import { useEffect } from "react";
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
import { Roll } from "./welcome/parts";
import { Office, People } from "./welcome/People";
import { Tongues, Wanted } from "./welcome/Rooms";
import { Research } from "./welcome/Research";
import { Take } from "./welcome/Take";
import { Tape, Today } from "./welcome/Today";
import { Walk } from "./welcome/Walk";
import { Whole } from "./welcome/Whole";

const LINKS: [string, string][] = [["how", "How it works"], ["engine", "Inside"], ["models", "The models"], ["research", "Research"], ["catches", "What it catches"], ["who", "Who it is for"], ["cost", "Cost"]];
/** The first page, for somebody who has never heard of a measurement book. Each field has the colour of an answer. It is always light: the colours carry the meaning. */
export function Welcome({ theme, to }: { theme: string; to?: string }) {
  const q = useLoad("quality", api.quality).data, jump = (id: string) => document.getElementById(id)?.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
  useEffect(() => { const d = document.documentElement.dataset; d.theme = "light"; return () => { d.theme = theme; }; }, [theme]);
  // An address can name a part of the page. The fields above it take their final height first.
  useEffect(() => { if (!to) return; const f = () => document.getElementById(to)?.scrollIntoView({ behavior: "auto" }), a = requestAnimationFrame(f), b = setTimeout(f, 350); return () => { cancelAnimationFrame(a); clearTimeout(b); }; }, [to, !q]);
  return (
    <div className="lp">
      <header className="room absolute inset-x-0 top-0 z-30 flex h-[76px] items-center justify-between gap-8"><a href={href("welcome")} aria-label="Milaan" className="flex items-center gap-3 text-[24px] font-semibold tracking-[-0.035em]"><Mark size={30} />Milaan</a>
        <nav aria-label="On this page" className="flex items-center gap-[clamp(18px,2.2vw,32px)]"><span className="flex shrink-0 gap-[clamp(18px,2.2vw,32px)] whitespace-nowrap max-[1160px]:[&>*:nth-child(n+6)]:hidden max-[900px]:hidden">{LINKS.map(([id, w]) => <button key={id} type="button" onClick={() => jump(id)}><Roll>{w}</Roll></button>)}</span><button type="button" className="go sm" onClick={() => go()}>Try it</button></nav></header>
      <main id="main" tabIndex={-1} className="outline-none"><Meet /><Tape /><Today /><Walk /><Engine q={q} /><Take /><Catches /><Overbill /><Whole /><div className="relative"><Wanted /><Tongues /></div><Research q={q} /><People /><Office /><Desk /><Cost q={q} /><Faq /></main>
      <Close />
    </div>
  );
}
