import { useState, type ReactNode } from "react";
import { motion, useMotionValueEvent, useTransform, type MotionValue } from "motion/react";
import data from "../../assets/story/models.json";
import { cn } from "../../kit/cn";
import { ArrowRight, ArrowUpRight } from "../../ui/icons";
import { Full, Runs, Top, Tuned } from "./charts";
import { During, Grow, held, Move, out, Passing, Pin, useClock } from "./clock";
import { Command } from "./End";
import { OTHERS } from "./facts";
import { Fold, useSmall, useWide } from "./parts";
import { Pic } from "./pic";
import { type At } from "./story";

export const HUB = "https://huggingface.co/hitakshiA/";
const { rows, at } = data.weather as { at: At; rows: string[][] }, found = data.found as unknown as { kind: keyof typeof KIND; at: At }[];
const KIND = { size: ["Numbers and sizes", "#1c5bd8"], made: ["Quantities", "#0f7a50"], money: ["Money", "#b8480a"], tick: ["Pen ticks", "#d6301a"] } as const;

/** Are the models open to everybody yet? While they are not, no door is shown that would not open. */
export const OPEN: boolean = true;
/** The model card is where everything about a model stands; the line under it fetches the files. */
const Doors = ({ name, more }: { name: string; more: ReactNode }) => !OPEN ? <div className="flex flex-col gap-2"><p className="font-semibold">On Hugging Face, not open to everybody yet.</p><p className="small">{more}</p></div> : (
  <div className="flex flex-col gap-2.5"><a href={HUB + name} className="go w-fit gap-2.5 max-[350px]:!px-3.5 max-[350px]:!text-[16px]">Model card on Hugging Face<ArrowUpRight size={20} weight="bold" /></a><Command text={`hf download hitakshiA/${name}`} /><p className="small">{more}</p></div>
);

/* The reader: the marked rows are typed one after the other while the page is scrolled. */
const T0 = 0.3, STEP = 0.1;
function Row({ cells, i }: { cells: string[]; i: number }) {
  const c = useClock()!, go = useTransform(c, (v) => held((v - T0 - i * STEP) / STEP)), opacity = useTransform(go, (v) => (v > 0 ? 1 : 0)), x = useTransform(go, (v) => (1 - out(v)) * -14);
  return <motion.tr style={{ opacity, x }}>{cells.map((v, k) => <td key={k} className={cn("py-[0.5svh] pr-[1vw] last:pr-0 max-[900px]:py-1 max-[900px]:pr-3", k === 0 && "font-semibold")}>{v}</td>)}</motion.tr>;
}
function Typed() {
  const c = useClock()!, top = useTransform(c, (v) => `${at[1] + (at[3] / rows.length) * Math.min(rows.length - 1, Math.max(0, (v - T0) / STEP))}%`), opacity = useTransform(c, (v) => (v > T0 - 0.05 ? 1 : 0));
  return (
    <div className="relative flex h-full items-center max-[900px]:block"><Move when={[0, 0.3]} y={60} fade={false} className="relative h-full shrink-0 max-[900px]:h-auto max-[900px]:w-[78%] max-[640px]:w-[64%]"><Pic name="weather" sizes="(max-width: 900px) 78vw, 32vw" alt="A full 1904 handwritten weather log page" className="block h-full w-auto max-[900px]:h-auto max-[900px]:w-full" />
      <motion.span aria-hidden="true" className="absolute outline-3 outline-offset-2 outline-[var(--night)]" style={{ left: `${at[0]}%`, top: `${at[1]}%`, width: `${at[2]}%`, height: `${at[3]}%`, opacity }} />
      <motion.span aria-hidden="true" className="absolute bg-[var(--sun)] mix-blend-multiply" style={{ left: `${at[0]}%`, width: `${at[2]}%`, height: `${at[3] / rows.length}%`, top, opacity }} /></Move>
      <div data-ui className="relative -ml-[15%] shrink-0 self-center bg-[var(--night)] p-[clamp(18px,1.9vw,32px)] text-white max-[900px]:-mt-24 max-[900px]:ml-auto max-[900px]:w-fit"><table className="num text-[clamp(17px,min(1.55vw,3svh),29px)]/[1.2] font-medium tracking-[-0.02em]"><caption className="sr-only">What the model typed for seven rows of the page</caption><tbody>{rows.map((r, i) => <Row key={i} cells={r} i={i} />)}</tbody></table></div></div>
  );
}
/* The finder: what it found by itself on a page of the school's measurement book. */
function Boxes() {
  const c = useClock()!, edge = useTransform(c, (v) => held((v - 0.1) / 0.9)), clipPath = useTransform(edge, (v) => `inset(0 ${((1 - v) * 100).toFixed(2)}% 0 0)`), left = useTransform(edge, (v) => `${(v * 100).toFixed(2)}%`), opacity = useTransform(edge, (v) => (v > 0.002 && v < 0.998 ? 1 : 0));
  return (
    <div className="grid gap-5"><div className="relative"><Pic name="page_21f1_16" sizes="(max-width: 900px) 92vw, 55vw" alt="A full measurement book page with boxes drawn around each figure the model found." className="block h-auto w-full" />
      <motion.svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true" className="absolute inset-0 size-full" style={{ clipPath }}>{found.map(({ kind, at: [x, y, w, h] }, i) => <rect key={i} x={x - 0.15} y={y - 0.25} width={w + 0.3} height={h + 0.5} fill={KIND[kind][1]} fillOpacity={0.14} stroke={KIND[kind][1]} strokeWidth={2.5} vectorEffect="non-scaling-stroke" />)}</motion.svg>
      <motion.i aria-hidden="true" className="absolute inset-y-0 w-[3px] bg-[var(--night)]" style={{ left, opacity }} /></div>
      <ul className="flex flex-wrap gap-x-7 gap-y-2 font-medium">{Object.entries(KIND).map(([k, [w, c]]) => <li key={k} className="flex items-center gap-2.5"><i className="size-4" style={{ background: c }} />{w}</li>)}</ul></div>
  );
}

const Points = ({ of }: { of: [string, string][] }) => <dl className="grid gap-[3.4svh]">{of.map(([k, v]) => <div key={k}><dt className="text-[clamp(23px,2.2vw,36px)]/[1.1] font-semibold tracking-[-0.04em]">{k}</dt><dd className="mt-2 max-w-[36em]">{v}</dd></div>)}</dl>;
const LIMITS: [string, string][] = [
  ["It is overconfident", "In the test on old weather books, 38 of 575 numbers were wrong, and it marked only one of them as unreadable."],
  ["Some 7s still turn into 1s", "Long numbers with no sum beside them are read a little worse than before."],
  ["Plain Hindi and Marathi text", "It lost about one point in a hundred. For running text, the original model is better."],
  ["Heavy blur and tiny images", "Both make it fail. Straighten and crop the page into three to ten rows first."],
];

/* What the finder tells apart, in the words of a building office. */
const KINDS: [string, string, string[]][] = [["#0d0d0d", "The page", ["Table", "Row"]], [KIND.size[1], "Sizes", ["How many", "Length", "Width", "Depth", "Pipe number"]], [KIND.made[1], "Results", ["Quantity", "Total", "Brought forward"]], [KIND.money[1], "Money", ["Rate", "Amount"]], [KIND.tick[1], "The checker's pen", ["Tick", "Crossed out", "Stamp", "Signature"]]];
const Kinds = () => (
  <div className="flex flex-col gap-[4.4svh]"><ul className="grid gap-[1.9svh]">{KINDS.map(([c, k, of]) => <li key={k} className="grid grid-cols-[9.5em_1fr] items-baseline gap-x-6 max-[900px]:grid-cols-[6em_1fr] max-[900px]:gap-x-3"><span className="font-medium">{k}</span><span className="flex flex-wrap gap-1.5">{of.map((w) => <span key={w} className="block px-4 py-[1.1svh] text-[clamp(18px,1.6vw,26px)]/[1.2] max-[640px]:px-2.5 max-[640px]:text-[16px]/[1.2] font-semibold tracking-[-0.03em] text-white" style={{ background: c }}>{w}</span>)}</span></li>)}</ul>
    <div className="grid gap-[1.6svh]">{([["Handwritten figures boxed on two real book pages", 52, 57], ["Boxes it drew that hold one figure", 52, 83]] as const).map(([k, a, b]) => <div key={k}><p className="mb-1.5 flex justify-between gap-6 font-medium"><span>{k}</span><Full className="num font-semibold">{a} of {b}</Full></p><span className="relative block h-[clamp(20px,3.4svh,32px)] bg-black/8"><Grow when={[0, 1]} className="absolute inset-y-0 left-0 bg-[var(--night)]" style={{ width: `${(a / b) * 100}%` }} /></span></div>)}</div></div>
);

/** `fold`: on a phone it is a row that opens. */
interface Panel { tab: string; say: string; body: ReactNode; full?: boolean; draws?: number; fold?: boolean }
/** `from`: the open model it was, `ours`: what our fine-tuning made of it. */
interface Model { id: string; lines: string[]; from: string; ours: string; name: string; more: ReactNode; panels: Panel[] }
const READER: Model = {
  id: "reader-h", lines: ["We fine-tuned", "Patram 1.5"], from: "Patram 1.5 by BharatGen", ours: "Milaan Reader 7B", name: "Milaan-Reader-7B", more: <>{OPEN && <>Also <a className="underline underline-offset-3" href={`${HUB}Milaan-Reader-7B-FP8`}>in 8 bits</a>, <a className="underline underline-offset-3" href={`${HUB}Milaan-Reader-7B-W4A16`}>in 4 bits</a> and as <a className="underline underline-offset-3" href={`${HUB}Milaan-Reader-7B-LoRA`}>a LoRA of 341 MB</a>. </>}Apache 2.0, like the original.</>,
  panels: [
    { tab: "At work", say: "We trained BharatGen's open model further on handwritten numbers and tables. Here it types out a page that was kept out of training.", body: <Typed />, full: true, draws: 0.22 },
    { tab: "Results", say: "Out of 100 handwritten numbers in old weather books, the original read 70 right and our fine-tuned one reads 93. Four other scores dropped by up to two points and are shown too.", body: <Tuned /> },
    { tab: "Training", say: "We trained it four times, and planned each run from the mistakes of the one before. The last run took an hour on one graphics card. No real bills were used.", body: <Runs />, fold: true },
    { tab: "Limits", say: "These are its weaknesses, and the reason why one reading never approves money in Milaan. A sum, another paper or a person has to confirm it.", body: <Points of={LIMITS} />, fold: true },
  ],
};
const FINDER: Model = {
  id: "finder-h", lines: ["We fine-tuned", "a finder"], from: "RF-DETR by Roboflow", ours: "Milaan Finder", name: "Milaan-Finder", more: <>Fine-tuned from RF-DETR Small. 135 MB. Apache 2.0.</>,
  panels: [
    { tab: "At work", say: "We fine-tuned it to draw a box around each figure, so the figure can be read alone. On this page it missed two and boxed five things that are not figures, so Milaan also checks for ink and reads each full row.", body: <Boxes />, draws: 0.2 },
    { tab: "What it knows", say: "It detects sixteen types of marks and was trained on 4,000 pages we drew ourselves. It mistakes some words for figures and misses many ticks.", body: <Kinds />, fold: true },
  ],
};

/* Of every PAGE of scrolling only the first stretch, `draws`, is movement; then the panel rests. A panel takes the place of the last one at once, so that no two are seen together. */
/** From the open model to ours, in one line under the heading. */
const Born = ({ of: m }: { of: Model }) => <p className="flex flex-wrap items-center gap-x-3 gap-y-1 text-[clamp(19px,1.5vw,27px)]/[1.15] font-semibold tracking-[-0.035em]"><span>{m.from}</span><ArrowRight size={24} weight="bold" className="shrink-0" aria-label="became" /><span className="bg-[var(--night)] px-2.5 py-1 text-white">{m.ours}</span></p>;
const PAGE = 0.44, COMES = -0.5, TITLE = "!text-[clamp(41px,min(5.4vw,10.5svh),96px)]";
const Fill = () => { const scaleX = useClock()!; return <motion.i aria-hidden="true" className="absolute inset-0 origin-left bg-[var(--night)]" style={{ scaleX }} />; };
/** A model has a page of its own: its name and its doors stay, what there is to know about it goes by. */
function Page({ of: m, s, start, to, from }: { of: Model; s: MotionValue<number>; start: number; to: (v: number) => void; from: number }) {
  const [n, setN] = useState(0), last = m.panels.length - 1, p = m.panels[n]!, a = start + n * PAGE; useMotionValueEvent(s, "change", (v) => setN(Math.max(0, Math.min(last, Math.floor((v - start) / PAGE)))));
  const y = useTransform(s, (v) => (n ? (1 - held((v - a) / 0.1)) ** 3 * 40 : 0));
  return (
    <div className="room grid h-full grid-cols-12 items-center gap-x-[clamp(24px,4vw,72px)] pt-[6svh] pb-[5svh]"><div className="col-span-5 flex flex-col gap-[3.2svh]"><Top id={m.id} lines={m.lines} className={TITLE} /><Born of={m} />
        <div className="grid">{m.panels.map((x, i) => <p key={x.tab} aria-hidden={i !== n || undefined} className={cn("lead col-start-1 row-start-1 max-w-[25em] font-medium", i !== n && "invisible")}>{x.say}</p>)}</div>
        <div className="flex gap-2" role="group" aria-label={`About ${m.ours}`}>{m.panels.map((x, i) => <button key={x.tab} type="button" aria-current={i === n ? "step" : undefined} onClick={() => to(start + (i + 0.6) * PAGE)} className="group flex-1 text-left"><During s={s} from={start + i * PAGE} to={start + (i + 1) * PAGE}><span className="relative block h-1.5 bg-black/14"><Fill /></span></During><span className={cn("mt-2 block text-[17px] whitespace-nowrap", i === n ? "font-semibold" : "opacity-70 group-hover:opacity-100")}>{x.tab}</span></button>)}</div><Doors name={m.name} more={m.more} /></div>
      <div className="col-span-7 min-w-0"><During key={n} s={s} from={n ? a : from} to={a + (p.draws ?? 0.12)}><motion.div className={cn(p.full && "h-[min(80svh,50vw)]")} style={{ y }}>{p.body}</motion.div></During></div></div>
  );
}
const RISE = 0.2, SECOND = READER.panels.length * PAGE + RISE, END = SECOND + FINDER.panels.length * PAGE;
function Both({ s, to }: { s: MotionValue<number>; to: (v: number) => void }) {
  const [two, setTwo] = useState(false), y = useTransform(s, (v) => `${((1 - held((v - SECOND + RISE) / RISE)) * 100).toFixed(2)}%`); useMotionValueEvent(s, "change", (v) => setTwo(v > SECOND - RISE / 2));
  return <><div className="h-full" inert={two}><Page of={READER} s={s} start={0} from={COMES} to={to} /></div><motion.div className="absolute inset-0 bg-[var(--sun)]" style={{ y }} inert={!two}><Page of={FINDER} s={s} start={SECOND} from={SECOND - RISE} to={to} /></motion.div></>;
}
function Flat({ of: m, className }: { of: Model; className: string }) {
  const small = useSmall(), head = (p: Panel) => <h3 className="text-[28px]/[1.1] font-semibold tracking-[-0.04em] max-[900px]:text-[25px]/[1.1]">{p.tab}</h3>, rest = (p: Panel) => <><p className="mt-3 mb-7 max-[900px]:mt-2 max-[900px]:mb-5">{p.say}</p><Passing from={0.88} to={p.draws ? 0.3 : 0.7} className={cn(p.full && "min-[901px]:h-[min(80svh,50vw)]")}>{p.body}</Passing></>;
  return <section aria-labelledby={m.id} className={cn("room flex flex-col gap-14 py-16 text-[var(--night)] max-[900px]:gap-9 max-[900px]:py-11", className)}><div className="grid gap-5"><Top id={m.id} lines={m.lines} /><Born of={m} /></div>{m.panels.filter((p) => !small || !p.fold).map((p) => <div key={p.tab}>{head(p)}{rest(p)}</div>)}
    {small && <div className="border-b border-black/25">{m.panels.filter((p) => p.fold).map((p) => <Fold key={p.tab} head={head(p)} className="border-t border-black/25 open:pb-7">{rest(p)}</Fold>)}</div>}<Doors name={m.name} more={m.more} /></section>;
}
/** The two models we fine-tuned, each on a page of its own, for anybody to take. The second slides over the first. */
export function Take() {
  const wide = useWide(1001, 700);
  return <>{wide ? <Pin screens={END} id="models" label="reader-h" className="bg-[var(--mint)] text-[var(--night)]">{(s, to) => <Both s={s} to={to} />}</Pin> : <div id="models"><Flat of={READER} className="bg-[var(--mint)]" /><Flat of={FINDER} className="bg-[var(--sun)]" /></div>}
    <section aria-labelledby="others-h" className="room grid grid-cols-12 items-end gap-x-6 gap-y-8 bg-white py-[clamp(48px,9svh,96px)] max-[900px]:gap-y-5 max-[900px]:py-10"><h3 id="others-h" className="col-span-5 text-[clamp(26px,2.5vw,40px)]/[1.08] font-semibold tracking-[-0.04em] max-[900px]:col-span-12">Three more open models find the page that answers a question</h3>
      <ul className="col-span-7 grid gap-1.5 max-[900px]:col-span-12">{OTHERS.map(([k, by, hub]) => <li key={hub}><a href={`https://huggingface.co/${hub}`} className="group flex items-center justify-between gap-5 bg-[#efefef] px-6 py-4 max-[900px]:px-4 max-[900px]:py-3 transition-colors duration-300 hover:bg-[var(--mint)]"><span><b className="text-[20px] font-semibold tracking-[-0.03em]">{k}</b> by {by}</span><ArrowUpRight size={20} weight="bold" className="shrink-0 transition-transform duration-300 group-hover:translate-x-0.5 group-hover:-translate-y-0.5" /></a></li>)}</ul></section></>;
}
