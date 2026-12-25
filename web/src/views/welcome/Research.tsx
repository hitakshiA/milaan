import { useState, type ReactNode } from "react";
import { motion, useMotionValueEvent, useTransform, type MotionValue } from "motion/react";
import { cn } from "../../kit/cn";
import type { Quality } from "../../types";
import { ArrowUpRight } from "../../ui/icons";
import { Big, Damaged, Forms, Groups, Languages, Speed, Tests, Title, Trade, Ways } from "./charts";
import { During, held, Move, Passing, Pin, useClock } from "./clock";
import { Command } from "./End";
import { DROPPED, LEARNED, LIMITS, PAPERS } from "./facts";
import { Head, useWide } from "./parts";

interface Field { id: string; tab?: string; wide: number; look: string; body: ReactNode }
const Points = ({ of, className }: { of: [string, string][]; className?: string }) => <dl className={cn("grid gap-x-[clamp(24px,3.4vw,60px)] gap-y-[3.6svh] max-[900px]:!grid-cols-1", className)}>{of.map(([k, v], i) => <Move key={k} when={[0.08 + i * 0.07, 0.34 + i * 0.07]} y={26}><dt className="text-[clamp(21px,1.7vw,28px)]/[1.15] font-semibold tracking-[-0.035em]">{k}</dt><dd className="mt-1.5 max-w-[32em]">{v}</dd></Move>)}</dl>;
const Said = ({ of }: { of: [string, string][] }) => <dl className="mt-[3svh] grid grid-cols-2 gap-8 max-[900px]:grid-cols-1">{of.map(([k, v], i) => <Move key={k} when={[0.5 + i * 0.1, 0.72 + i * 0.1]} y={20}><dt className="num text-[clamp(32px,3vw,50px)]/[1] font-semibold tracking-[-0.05em]">{k}</dt><dd className="mt-2">{v}</dd></Move>)}</dl>;

const fields = (q?: Quality): Field[] => [
  { id: "tests", tab: "Tests", wide: 80, look: "bg-white", body: <><Title sub="Accepted means no person checked it. Everything else goes to a person.">Five tests, easy to hard</Title><Tests /></> },
  ...(q ? [{ id: "trade", tab: "Trade-off", wide: 82, look: "bg-[#ececec]", body: <><Title sub={`Further right means less human work; lower means fewer errors, measured once on ${q.trade.papers} unseen shop receipts. With our rule, ${(q.trade.chosen.share * 100).toFixed(1)}% of figures need no review, and ${q.trade.chosen.wrong} of ${q.trade.chosen.accepted.toLocaleString("en-IN")} were wrong.`}>Confidence does not equal accuracy</Title><Trade t={q.trade} /></> }] : []),
  { id: "groups", tab: "Big files", wide: 62, look: "bg-white", body: <><Title sub="One wrong figure spoils a file. How often was every total in a group of receipts right, with a person answering what Milaan left open?">Why proof matters more on large files</Title><Groups /></> },
  ...(q ? [{ id: "damage", tab: "Bad paper", wide: 78, look: "bg-[#ececec]", body: <><Title sub={`We damaged 12 pages with ${q.damage_figures} known figures in seven ways. On badly damaged pages, Milaan stops auto-accepting and asks a person.`}>Damaged pages go to human review</Title><Damaged of={q.damage} /></> }] : []),
  { id: "patram", tab: "Patram", wide: 96, look: "bg-[var(--mint)]", body: <><Title>What we learned about Patram</Title><Points of={LEARNED} className="grid-cols-3" /></> },
  { id: "ways", tab: "Its limits", wide: 82, look: "bg-white", body: <><Title sub="Patram 1.5 has three limits noted by its makers. Here is how Milaan works around each one.">Three limits and how we handle them</Title><Ways /></> },
  { id: "forms", tab: "Formats", wide: 76, look: "bg-[#ececec]", body: <><Title sub="We ran 284 public questions, each with one right page among 210, using the same search on five Patram output formats. Scores show percent right.">Markdown output beats JSON for search</Title><Forms /></> },
  { id: "search", tab: "Search", wide: 72, look: "bg-white", body: <><Title sub="Across 8,561 pages on the same 284 questions, meaning search beats keyword search by 13 points. Mixing both trails meaning alone until a second model re-reads the top pages.">Meaning search beats word matching</Title><Big /><Said of={[["36 of 38", "questions with no answer in a bill file got a plain “not in this file”"], ["52 of 52", "totals and counts were right, because plain code adds up checked figures"]]} /></> },
  { id: "tongues", tab: "Languages", wide: 86, look: "bg-[#ececec]", body: <><Title>How the two search models compare by language</Title><Languages /><p className="small mt-[1.6svh] max-w-[62em]">Print: 20 clean pages a language. Passages: 900 questions a language over English papers. The twelve questions were used to improve the product, so they are practice.</p></> },
  { id: "speed", tab: "Speed", wide: 62, look: "dark bg-[var(--pine)] text-white", body: <><Title sub="A 43-page file, mostly handwritten, read from scratch in about 5,700 reads. Large card: NVIDIA RTX PRO 6000 at $3.36 an hour. Small card: NVIDIA L4 at $0.98 an hour.">A thick file in under six minutes</Title><Speed /></> },
  { id: "dropped", tab: "Dropped", wide: 50, look: "bg-[var(--sun)]", body: <><Title>Ideas we dropped</Title><Points of={DROPPED} /></> },
  { id: "limits", tab: "Limits", wide: 74, look: "bg-[var(--pink)]", body: <><Title>What it can&apos;t do yet</Title><Points of={LIMITS} className="grid-cols-2" /></> },
  { id: "papers", tab: "Sources", wide: 94, look: "bg-white", body: <><div className="mb-[3.4svh] flex flex-wrap items-end justify-between gap-6 [&>*]:!mb-0"><Title sub="What each paper found and how we applied it. You can reproduce the sample numbers on a laptop.">Research we built on</Title><div className="grid w-[min(100%,310px)] gap-1.5"><a href="/milaan-paper.pdf" className="go justify-between gap-2.5">Read the paper, 2 pages<ArrowUpRight size={20} weight="bold" /></a><Command text="results/reproduce.sh" /></div></div>
    <ul className="grid grid-cols-2 gap-1.5 max-[900px]:grid-cols-1">{PAPERS.map(([k, id, says, we], i) => <li key={id} className="flex"><Move when={[0.05 + i * 0.03, 0.25 + i * 0.03]} y={18} className="flex w-full"><a href={`https://arxiv.org/abs/${id}`} className="group block w-full bg-[#efefef] px-5 py-[1.5svh] text-[16px]/[1.35] transition-colors duration-300 hover:bg-[var(--mint)]"><b className="flex items-center gap-1.5 text-[18px] font-semibold tracking-[-0.025em]">{k}<ArrowUpRight size={16} weight="bold" className="shrink-0 transition-transform duration-300 group-hover:translate-x-0.5 group-hover:-translate-y-0.5" /></b><span className="max-[900px]:hidden [@media(max-height:810px)]:hidden">{says} </span><span className="font-medium">{we}</span></a></Move></li>)}</ul></> },
];
const LINES = ["How we know", "it works"], LEAD = "Every change had to pass a test before we kept it. Here is what we measured, what we found with Patram, what we dropped and what still fails.";

const PACE = 132, FIRST = 48, WAIT = 0.3, Fill = () => { const scaleX = useClock()!; return <motion.i aria-hidden="true" className="absolute inset-0 origin-left bg-[var(--mint)]" style={{ scaleX }} />; };
/** One long sheet goes by sideways as the page is scrolled. Every field starts to draw when it comes in and is done when it stands in front of the reader. `PACE` is how much of the window's width one screen of scrolling moves. */
function Strip({ s, to, of }: { s: MotionValue<number>; to: (v: number) => void; of: (Field & { left: number })[] }) {
  const total = FIRST + of.reduce((a, f) => a + f.wide, 0), end = (total - 100) / PACE, x = useTransform(s, (v) => `${(-held((v - WAIT) / end) * (total - 100)).toFixed(3)}vw`), stop = (f: Field & { left: number }) => WAIT + Math.min(end, Math.max(0, f.left - Math.max(0, (100 - f.wide) / 2)) / PACE), stops = of.map(stop), [n, setN] = useState(0);
  useMotionValueEvent(s, "change", (v) => { let k = 0; stops.forEach((p, i) => { if (v >= p - 0.25) k = i; }); setN(k); });
  return (
    <><motion.div className="flex min-h-0 flex-1" style={{ x, width: `${total}vw` }}>
      <header className="dark room flex shrink-0 flex-col justify-between bg-[var(--pine)] pt-[11svh] pb-[8svh] text-white" style={{ width: `${FIRST}vw` }}><During s={s} from={-0.75} to={-0.1}><Head id="research-h" lines={LINES} when={[0, 0.8]} className="!text-[clamp(41px,min(5.6vw,10.5svh),104px)]" /></During><p className="lead max-w-[23em] font-medium">{LEAD}</p></header>
      {of.map((f, i) => <article key={f.id} className={cn("flex shrink-0 flex-col justify-center px-[clamp(28px,3.6vw,64px)] py-[4svh]", f.look)} style={{ width: `${f.wide}vw` }} onFocus={(e) => { if (e.target.matches(":focus-visible")) to(stops[i]!); }}><During s={s} from={i ? WAIT + (f.left - 92) / PACE : -0.2} to={Math.max(WAIT + (f.left - 92) / PACE + 0.35, stops[i]! + 0.02)}>{f.body}</During></article>)}</motion.div>
      <div className="dark room flex gap-1.5 bg-[var(--night)] py-3 text-white" role="group" aria-label="Go to a finding">{of.map((f, i) => { const a = i ? stops[i - 1]! : WAIT / 2, b = Math.max(stops[i]!, a + 0.01); return <button key={f.id} type="button" aria-current={i === n ? "step" : undefined} onClick={() => to(stops[i]! + 0.03)} className="group min-w-0 flex-1 text-left"><During s={s} from={a} to={b}><span className="relative block h-1 bg-white/20"><Fill /></span></During><span className={cn("mt-1.5 block truncate text-[16px]", i === n ? "font-semibold" : "opacity-65 group-hover:opacity-100")}>{f.tab}</span></button>; })}</div></>
  );
}
/** The research behind the product, on the first page: every field is one finding with its measurement. */
export function Research({ q }: { q?: Quality }) {
  const wide = useWide(1101, 700); let left = FIRST; const of = fields(q).map((f) => { const g = { ...f, left }; left += f.wide; return g; });
  if (wide) return <Pin key={of.length} screens={(left - 100) / PACE + WAIT + 0.15} id="research" label="research-h" inner="flex flex-col">{(s, to) => <Strip s={s} to={to} of={of} />}</Pin>;
  return <section id="research" aria-labelledby="research-h"><div className="dark room bg-[var(--pine)] py-16 text-white"><Head id="research-h" lines={LINES} /><p className="lead mt-6 font-medium">{LEAD}</p></div>{of.map((f) => <div key={f.id} className={cn("room py-14", f.look)}><Passing from={0.92} to={0.25}>{f.body}</Passing></div>)}</section>;
}
