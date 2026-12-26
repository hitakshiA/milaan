import { useState, type ReactNode } from "react";
import { motion, useMotionValueEvent, useTransform, type MotionValue } from "motion/react";
import { cn } from "../../kit/cn";
import type { Quality } from "../../types";
import { ArrowUpRight } from "../../ui/icons";
import { Big, Damaged, Forms, Groups, Languages, Speed, Tests, Title, Top, Trade, Ways } from "./charts";
import { During, held, Passing, Pin, useClock } from "./clock";
import { Command } from "./End";
import { DROPPED, LEARNED, LIMITS, PAPERS } from "./facts";
import { Fold, useSmall, useWide } from "./parts";

interface Field { id: string; tab: string; look: string; title: string; sub?: string; more?: ReactNode; body: ReactNode; broad?: boolean; open?: boolean }
const Points = ({ of, large, className }: { of: [string, string][]; large?: boolean; className?: string }) => <dl className={cn("grid gap-x-[clamp(24px,3.4vw,60px)] gap-y-[clamp(22px,4.6svh,52px)] max-[900px]:!grid-cols-1 max-[900px]:gap-y-5", className)}>{of.map(([k, v]) => <div key={k}><dt className={cn("text-[clamp(21px,1.7vw,28px)]/[1.15] font-semibold tracking-[-0.035em]", large && "text-[clamp(21px,min(2vw,3.2svh),36px)]/[1.15]")}>{k}</dt><dd className={cn("mt-1.5 max-w-[32em]", large && "text-[clamp(17px,min(1.4vw,2.25svh),24px)]/[1.5]")}>{v}</dd></div>)}</dl>;
const Said = ({ of }: { of: [string, string][] }) => <dl className="mt-[4svh] grid grid-cols-2 gap-8 max-[900px]:grid-cols-1">{of.map(([k, v]) => <div key={k}><dt className="num text-[clamp(32px,3vw,50px)]/[1] font-semibold tracking-[-0.05em]">{k}</dt><dd className="mt-2">{v}</dd></div>)}</dl>;

/** A finding is said on the left and shown on the right. A `broad` one needs the whole width for its text. On a phone each is a row, and the ones marked `open` stand open. */
const fields = (q?: Quality): Field[] => [
  { id: "tests", tab: "Tests", look: "bg-white", title: "Six tests, easy to hard", sub: "“Accepted” means Milaan used a figure without asking a person. The bars count the figures in our answer key. We also checked every other accepted figure on those pages.", body: <Tests />, open: true },
  ...(q ? [{ id: "trade", tab: "Trade-off", look: "bg-[#ececec]", title: "Confidence does not equal accuracy", sub: `A model can be sure and still be wrong. Further to the right, more figures are accepted without a person; lower down, fewer of them are wrong. We measured this once on ${q.trade.papers} shop receipts the reader had never seen. With our rule, ${(q.trade.chosen.share * 100).toFixed(1)}% of the figures need no person, and ${q.trade.chosen.wrong} of those ${q.trade.chosen.accepted.toLocaleString("en-IN")} were wrong.`, body: <Trade t={q.trade} /> }] : []),
  { id: "groups", tab: "Big files", look: "bg-white", title: "Why proof matters more on large files", sub: "One wrong figure makes a whole file wrong. The chart shows how often every total in a group of shop receipts was right, if a person correctly answers what Milaan leaves open. It uses the 800 receipts on which we also set the threshold. On 200 receipts kept aside, groups of 20 were right 100 times in 100 with Milaan and 42 times without.", body: <Groups /> },
  ...(q ? [{ id: "damage", tab: "Bad paper", look: "bg-[#ececec]", title: "Damaged pages go to human review", sub: `We damaged 12 pages with ${q.damage_figures} known figures in seven ways. No wrong figure was accepted. When a page is badly blurred or far too small, Milaan accepts almost nothing and a person has to look.`, body: <Damaged of={q.damage} /> }] : []),
  { id: "patram", tab: "Patram", look: "bg-[var(--mint)]", title: "What we learned about Patram", body: <Points of={LEARNED} className="grid-cols-3" />, broad: true, open: true },
  { id: "ways", tab: "Its limits", look: "bg-white", title: "Three limits and how we handle them", sub: "Patram 1.5 has three limits noted by its makers. Here is how Milaan works around each one.", body: <Ways />, open: true },
  { id: "forms", tab: "Formats", look: "bg-[#ececec]", title: "Markdown output beats JSON for search", sub: "Patram can write out a page in different formats. We searched for the answers to 284 public questions, each with one right page among 210, and changed only the format. The numbers are percent.", body: <Forms /> },
  { id: "search", tab: "Search", look: "bg-white", title: "Meaning search beats word matching", sub: "The same 284 questions, now among 8,561 pages. Searching by meaning puts the right page first 13 points more often than matching words. Mixing the two is worse than meaning alone, until a second model reads the best pages again.", body: <><Big /><Said of={[["35 of 38", "questions with no answer in a bill file got a plain “not in this file”"], ["52 of 52", "totals and counts were right, because plain code adds up checked figures"]]} /></> },
  { id: "tongues", tab: "Languages", look: "bg-[#ececec]", title: "How the two search models compare by language", sub: "First column: Patram reads 20 clean printed pages in each language. Second: how often each search model puts the right English passage first, for 900 questions. Last: twelve questions asked in the running product. We used those to improve it, so they are practice and not a fair test.", body: <Languages /> },
  { id: "speed", tab: "Speed", look: "dark bg-[var(--pine)] text-white", title: "43 pages in under six minutes", sub: "We timed one file, mostly handwritten, from upload to result. It takes about 5,700 readings. The costs assume a card that never stops reading, at Amazon's prices in Virginia: $3.36 an hour for the 96 GB card (NVIDIA RTX PRO 6000) and $0.98 for the 24 GB card (NVIDIA L4).", body: <Speed /> },
  { id: "dropped", tab: "Dropped", look: "bg-[var(--sun)]", title: "Ideas we dropped", body: <Points of={DROPPED} large className="grid-cols-2" /> },
  { id: "limits", tab: "Limits", look: "bg-[var(--pink)]", title: "What it can't do yet", body: <Points of={LIMITS} large className="grid-cols-2" />, open: true },
  { id: "papers", tab: "Sources", look: "bg-white", title: "Research we built on", sub: "What each paper found, and what we do because of it. The command prints our own result tables on a laptop.", broad: true, more: <div className="grid w-[min(100%,310px)] gap-1.5"><a href="/milaan-paper.pdf" className="go justify-between gap-2.5">Read the paper, 2 pages<ArrowUpRight size={20} weight="bold" /></a><Command text="results/reproduce.sh" /></div>,
    body: <ul className="grid grid-cols-2 gap-1.5 max-[900px]:grid-cols-1">{PAPERS.map(([k, id, says, we]) => <li key={id} className="flex"><a href={`https://arxiv.org/abs/${id}`} className="group block w-full bg-[#efefef] px-5 py-[1.5svh] [@media(max-height:860px)]:py-1.5 [@media(max-height:719px)]:!py-1 text-[16px]/[1.35] transition-colors duration-300 hover:bg-[var(--mint)]"><b className="flex items-center gap-1.5 text-[18px] font-semibold tracking-[-0.025em]">{k}<ArrowUpRight size={16} weight="bold" className="shrink-0 transition-transform duration-300 group-hover:translate-x-0.5 group-hover:-translate-y-0.5" /></b><span className="[@media(min-width:1101px)_and_(max-width:1279px)_and_(min-height:700px)_and_(max-height:810px)]:hidden">{says} </span><span className="font-medium">{we}</span></a></li>)}</ul> },
];
const LINES = ["How we know", "it works"], LEAD = "Every change had to pass a test before we kept it. Here is what we measured, what we found with Patram, what we dropped and what still fails.";

/* Of every STEP of scrolling only the first stretch, GO, is movement; then the finding rests. It takes the place of the last one at once and slides the last bit from the right, less than the margin is wide, so no two are seen together and none is cut. */
const STEP = 0.36, GO = 0.05, Fill = () => { const scaleX = useClock()!; return <motion.i aria-hidden="true" className="absolute inset-0 origin-left bg-[var(--mint)]" style={{ scaleX }} />; };
function Finding({ s, i, now, of: f, go }: { s: MotionValue<number>; i: number; now: boolean; of: Field; go: () => void }) {
  const x = useTransform(s, (v) => `calc(var(--edge) * ${(i ? (1 - held((v - i * STEP) / GO)) ** 3 * 0.9 : 0).toFixed(4)})`);
  return <article className={cn("absolute inset-0 overflow-clip", f.look, !now && "pointer-events-none opacity-0")} onFocus={(e) => { if (e.target.matches(":focus-visible")) go(); }}>
    <motion.div className={cn("room grid content-start gap-x-[clamp(24px,4vw,72px)] gap-y-[4svh] [@media(max-height:760px)]:gap-y-4 pt-[clamp(40px,9svh,96px)] [@media(max-height:760px)]:pt-[5svh] pb-[3svh]", !f.broad && "grid-cols-[minmax(0,1fr)_minmax(0,2fr)]")} style={{ x }}>
      <div className={cn(f.more && "flex items-end justify-between gap-10")}><Title sub={f.sub}>{f.title}</Title>{f.more}</div><During s={s} from={i ? i * STEP : -0.42} to={i ? i * STEP + GO : -0.28}><div className="min-w-0">{f.body}</div></During></motion.div></article>;
}
function Strip({ s, to, of }: { s: MotionValue<number>; to: (v: number) => void; of: Field[] }) {
  const [n, setN] = useState(0), stop = (i: number) => i * STEP + 0.12;
  useMotionValueEvent(s, "change", (v) => setN(Math.max(0, Math.min(of.length - 1, Math.floor(v / STEP)))));
  return (
    <><div className="relative min-h-0 flex-1">{of.map((f, i) => <Finding key={f.id} s={s} i={i} now={i === n} of={f} go={() => to(stop(i))} />)}</div>
      <div className="dark room flex gap-1.5 bg-[var(--night)] py-3 text-white" role="group" aria-label="Go to a finding">{of.map((f, i) => <button key={f.id} type="button" aria-current={i === n ? "step" : undefined} onClick={() => to(stop(i))} className="group min-w-0 flex-1 text-left"><During s={s} from={i * STEP} to={i * STEP + GO}><span className="relative block h-1 bg-white/20"><Fill /></span></During><span className={cn("mt-1.5 block truncate text-[16px] max-[1200px]:text-[14px]", i === n ? "font-semibold" : "opacity-65 group-hover:opacity-100")}>{f.tab}</span></button>)}</div></>
  );
}
/** The research behind the product, on the first page: every field is one finding with its measurement. */
export function Research({ q }: { q?: Quality }) {
  const wide = useWide(1101, 700), small = useSmall(), of = fields(q);
  return <><div id="research" className="dark room grid grid-cols-12 items-end gap-x-6 gap-y-6 bg-[var(--pine)] pt-[clamp(64px,11svh,120px)] pb-[clamp(40px,7svh,80px)] text-white max-[900px]:gap-y-4 max-[900px]:py-11"><div className="col-span-7 max-[900px]:col-span-12"><Top id="research-h" lines={LINES} className="!text-[clamp(41px,min(5.6vw,10.5svh),104px)]" /></div><p className="lead col-span-5 font-medium max-[900px]:col-span-12">{LEAD}</p></div>
    {wide ? <Pin key={of.length} screens={of.length * STEP - 0.02} label="research-h" inner="flex flex-col">{(s, to) => <Strip s={s} to={to} of={of} />}</Pin>
      : <section aria-labelledby="research-h">{of.map((f) => small ? <div key={f.id} className={cn("room border-b border-current/20", f.look)}><Fold open={f.open} className="open:pb-9" head={<h3 className="text-[22px]/[1.15] font-semibold tracking-[-0.035em]">{f.title}</h3>}>{f.sub && <p className="mb-6">{f.sub}</p>}{f.more && <div className="mb-6">{f.more}</div>}<Passing from={0.95} to={0.8}>{f.body}</Passing></Fold></div> : <div key={f.id} className={cn("room grid grid-cols-1 gap-7 py-12", f.look)}><Title sub={f.sub}>{f.title}</Title>{f.more}<Passing from={0.92} to={0.75}>{f.body}</Passing></div>)}</section>}</>;
}
