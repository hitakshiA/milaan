import { useState, type ReactNode } from "react";
import { motion, useMotionValueEvent, useTransform, type MotionValue } from "motion/react";
import { cn } from "../../kit/cn";
import type { Quality } from "../../types";
import { ArrowUpRight } from "../../ui/icons";
import { Big, Damaged, Forms, Groups, Languages, Speed, Tests, Title, Top, Trade, Ways } from "./charts";
import { During, held, Passing, Pin, useClock } from "./clock";
import { Command } from "./End";
import { DROPPED, LEARNED, LIMITS, PAPERS } from "./facts";
import { useWide } from "./parts";

interface Field { id: string; tab: string; look: string; title: string; sub?: string; more?: ReactNode; body: ReactNode; broad?: boolean }
const Points = ({ of, large, className }: { of: [string, string][]; large?: boolean; className?: string }) => <dl className={cn("grid gap-x-[clamp(24px,3.4vw,60px)] gap-y-[clamp(22px,4.6svh,52px)] max-[900px]:!grid-cols-1", className)}>{of.map(([k, v]) => <div key={k}><dt className={cn("text-[clamp(21px,1.7vw,28px)]/[1.15] font-semibold tracking-[-0.035em]", large && "text-[clamp(21px,min(2vw,3.2svh),36px)]/[1.15]")}>{k}</dt><dd className={cn("mt-1.5 max-w-[32em]", large && "text-[clamp(17px,min(1.4vw,2.25svh),24px)]/[1.5]")}>{v}</dd></div>)}</dl>;
const Said = ({ of }: { of: [string, string][] }) => <dl className="mt-[4svh] grid grid-cols-2 gap-8 max-[900px]:grid-cols-1">{of.map(([k, v]) => <div key={k}><dt className="num text-[clamp(32px,3vw,50px)]/[1] font-semibold tracking-[-0.05em]">{k}</dt><dd className="mt-2">{v}</dd></div>)}</dl>;

/** A finding is said on the left and shown on the right. A `broad` one needs the whole width for its text. */
const fields = (q?: Quality): Field[] => [
  { id: "tests", tab: "Tests", look: "bg-white", title: "Five tests, easy to hard", sub: "Accepted means no person checked it. Everything else goes to a person.", body: <Tests /> },
  ...(q ? [{ id: "trade", tab: "Trade-off", look: "bg-[#ececec]", title: "Confidence does not equal accuracy", sub: `Further right means less human work; lower means fewer errors, measured once on ${q.trade.papers} unseen shop receipts. With our rule, ${(q.trade.chosen.share * 100).toFixed(1)}% of figures need no review, and ${q.trade.chosen.wrong} of ${q.trade.chosen.accepted.toLocaleString("en-IN")} were wrong.`, body: <Trade t={q.trade} /> }] : []),
  { id: "groups", tab: "Big files", look: "bg-white", title: "Why proof matters more on large files", sub: "One wrong figure spoils a file. How often was every total in a group of receipts right, with a person answering what Milaan left open?", body: <Groups /> },
  ...(q ? [{ id: "damage", tab: "Bad paper", look: "bg-[#ececec]", title: "Damaged pages go to human review", sub: `We damaged 12 pages with ${q.damage_figures} known figures in seven ways. On badly damaged pages, Milaan stops auto-accepting and asks a person.`, body: <Damaged of={q.damage} /> }] : []),
  { id: "patram", tab: "Patram", look: "bg-[var(--mint)]", title: "What we learned about Patram", body: <Points of={LEARNED} className="grid-cols-3" />, broad: true },
  { id: "ways", tab: "Its limits", look: "bg-white", title: "Three limits and how we handle them", sub: "Patram 1.5 has three limits noted by its makers. Here is how Milaan works around each one.", body: <Ways /> },
  { id: "forms", tab: "Formats", look: "bg-[#ececec]", title: "Markdown output beats JSON for search", sub: "We ran 284 public questions, each with one right page among 210, using the same search on five Patram output formats. Scores show percent right.", body: <Forms /> },
  { id: "search", tab: "Search", look: "bg-white", title: "Meaning search beats word matching", sub: "Across 8,561 pages on the same 284 questions, meaning search beats keyword search by 13 points. Mixing both trails meaning alone until a second model re-reads the top pages.", body: <><Big /><Said of={[["36 of 38", "questions with no answer in a bill file got a plain “not in this file”"], ["52 of 52", "totals and counts were right, because plain code adds up checked figures"]]} /></> },
  { id: "tongues", tab: "Languages", look: "bg-[#ececec]", title: "How the two search models compare by language", sub: "Print: 20 clean pages a language. Passages: 900 questions a language over English papers. The twelve questions were used to improve the product, so they are practice.", body: <Languages /> },
  { id: "speed", tab: "Speed", look: "dark bg-[var(--pine)] text-white", title: "A thick file in under six minutes", sub: "A 43-page file, mostly handwritten, read from scratch in about 5,700 reads. Large card: NVIDIA RTX PRO 6000 at $3.36 an hour. Small card: NVIDIA L4 at $0.98 an hour.", body: <Speed /> },
  { id: "dropped", tab: "Dropped", look: "bg-[var(--sun)]", title: "Ideas we dropped", body: <Points of={DROPPED} large className="grid-cols-2" /> },
  { id: "limits", tab: "Limits", look: "bg-[var(--pink)]", title: "What it can't do yet", body: <Points of={LIMITS} large className="grid-cols-2" /> },
  { id: "papers", tab: "Sources", look: "bg-white", title: "Research we built on", sub: "What each paper found and how we applied it. You can reproduce the sample numbers on a laptop.", broad: true, more: <div className="grid w-[min(100%,310px)] gap-1.5"><a href="/milaan-paper.pdf" className="go justify-between gap-2.5">Read the paper, 2 pages<ArrowUpRight size={20} weight="bold" /></a><Command text="results/reproduce.sh" /></div>,
    body: <ul className="grid grid-cols-2 gap-1.5 max-[900px]:grid-cols-1">{PAPERS.map(([k, id, says, we]) => <li key={id} className="flex"><a href={`https://arxiv.org/abs/${id}`} className="group block w-full bg-[#efefef] px-5 py-[1.5svh] [@media(max-height:760px)]:py-1.5 text-[16px]/[1.35] transition-colors duration-300 hover:bg-[var(--mint)]"><b className="flex items-center gap-1.5 text-[18px] font-semibold tracking-[-0.025em]">{k}<ArrowUpRight size={16} weight="bold" className="shrink-0 transition-transform duration-300 group-hover:translate-x-0.5 group-hover:-translate-y-0.5" /></b><span className="max-[900px]:hidden [@media(max-height:810px)]:hidden">{says} </span><span className="font-medium">{we}</span></a></li>)}</ul> },
];
const LINES = ["How we know", "it works"], LEAD = "Every change had to pass a test before we kept it. Here is what we measured, what we found with Patram, what we dropped and what still fails.";

/* Of every STEP of scrolling only the first stretch, GO, is movement; then the finding rests. It takes the place of the last one at once and slides the last bit from the right, less than the margin is wide, so no two are seen together and none is cut. */
const STEP = 0.36, GO = 0.05, Fill = () => { const scaleX = useClock()!; return <motion.i aria-hidden="true" className="absolute inset-0 origin-left bg-[var(--mint)]" style={{ scaleX }} />; };
function Finding({ s, i, now, of: f, go }: { s: MotionValue<number>; i: number; now: boolean; of: Field; go: () => void }) {
  const x = useTransform(s, (v) => `calc(var(--edge) * ${(i ? (1 - held((v - i * STEP) / GO)) ** 3 * 0.9 : 0).toFixed(4)})`);
  return <article className={cn("absolute inset-0 overflow-clip", f.look, !now && "pointer-events-none opacity-0")} onFocus={(e) => { if (e.target.matches(":focus-visible")) go(); }}>
    <motion.div className={cn("room grid content-start gap-x-[clamp(24px,4vw,72px)] gap-y-[4svh] [@media(max-height:760px)]:gap-y-4 pt-[clamp(40px,9svh,96px)] pb-[3svh]", !f.broad && "grid-cols-[minmax(0,1fr)_minmax(0,2fr)]")} style={{ x }}>
      <div className={cn(f.more && "flex items-end justify-between gap-10")}><Title sub={f.sub}>{f.title}</Title>{f.more}</div><During s={s} from={i ? i * STEP : -0.42} to={i ? i * STEP + GO : -0.28}><div className="min-w-0">{f.body}</div></During></motion.div></article>;
}
function Strip({ s, to, of }: { s: MotionValue<number>; to: (v: number) => void; of: Field[] }) {
  const [n, setN] = useState(0), stop = (i: number) => i * STEP + 0.12;
  useMotionValueEvent(s, "change", (v) => setN(Math.max(0, Math.min(of.length - 1, Math.floor(v / STEP)))));
  return (
    <><div className="relative min-h-0 flex-1">{of.map((f, i) => <Finding key={f.id} s={s} i={i} now={i === n} of={f} go={() => to(stop(i))} />)}</div>
      <div className="dark room flex gap-1.5 bg-[var(--night)] py-3 text-white" role="group" aria-label="Go to a finding">{of.map((f, i) => <button key={f.id} type="button" aria-current={i === n ? "step" : undefined} onClick={() => to(stop(i))} className="group min-w-0 flex-1 text-left"><During s={s} from={i * STEP} to={i * STEP + GO}><span className="relative block h-1 bg-white/20"><Fill /></span></During><span className={cn("mt-1.5 block truncate text-[16px]", i === n ? "font-semibold" : "opacity-65 group-hover:opacity-100")}>{f.tab}</span></button>)}</div></>
  );
}
/** The research behind the product, on the first page: every field is one finding with its measurement. */
export function Research({ q }: { q?: Quality }) {
  const wide = useWide(1101, 700), of = fields(q);
  return <><div id="research" className="dark room grid grid-cols-12 items-end gap-x-6 gap-y-6 bg-[var(--pine)] pt-[clamp(64px,11svh,120px)] pb-[clamp(40px,7svh,80px)] text-white"><div className="col-span-7 max-[900px]:col-span-12"><Top id="research-h" lines={LINES} className="!text-[clamp(41px,min(5.6vw,10.5svh),104px)]" /></div><p className="lead col-span-5 font-medium max-[900px]:col-span-12">{LEAD}</p></div>
    {wide ? <Pin key={of.length} screens={of.length * STEP - 0.02} label="research-h" inner="flex flex-col">{(s, to) => <Strip s={s} to={to} of={of} />}</Pin>
      : <section aria-labelledby="research-h">{of.map((f) => <div key={f.id} className={cn("room grid grid-cols-1 gap-7 py-12", f.look)}><Title sub={f.sub}>{f.title}</Title>{f.more}<Passing from={0.92} to={0.75}>{f.body}</Passing></div>)}</section>}</>;
}
