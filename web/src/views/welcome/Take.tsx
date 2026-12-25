import { useState, type ReactNode } from "react";
import { motion, useMotionValueEvent, useTransform, type MotionValue } from "motion/react";
import data from "../../assets/story/models.json";
import weather from "../../assets/story/weather.webp";
import { cn } from "../../kit/cn";
import { ArrowUpRight } from "../../ui/icons";
import { Runs, Tuned } from "./charts";
import { During, Grow, held, Move, out, Passing, Pin, useClock } from "./clock";
import { Command } from "./End";
import { OTHERS } from "./facts";
import { Head, useWide } from "./parts";
import { picture, type At } from "./story";

export const HUB = "https://huggingface.co/hitakshiA/";
const { rows, at } = data.weather as { at: At; rows: string[][] }, found = data.found as unknown as { kind: keyof typeof KIND; at: At }[];
const KIND = { size: ["Numbers and sizes", "#1c5bd8"], made: ["Quantities", "#0f7a50"], money: ["Money", "#b8480a"], tick: ["Pen ticks", "#d6301a"] } as const;

/** Are the models open to everybody yet? While they are not, no door is shown that would not open. */
export const OPEN: boolean = true;
/** The model card is where everything about a model stands; the line under it fetches the files. */
const Doors = ({ name, more }: { name: string; more: ReactNode }) => !OPEN ? <div className="flex flex-col gap-2"><p className="font-semibold">On Hugging Face, not open to everybody yet.</p><p className="small">{more}</p></div> : (
  <div className="flex flex-col gap-2.5"><a href={HUB + name} className="go w-fit gap-2.5">Model card on Hugging Face<ArrowUpRight size={20} weight="bold" /></a><Command text={`hf download hitakshiA/${name}`} /><p className="small">{more}</p></div>
);

/* The reader: the marked rows are typed one after the other while the page is scrolled. */
const T0 = 0.22, STEP = 0.085;
function Row({ cells, i }: { cells: string[]; i: number }) {
  const c = useClock()!, go = useTransform(c, (v) => held((v - T0 - i * STEP) / (STEP * 1.5))), opacity = useTransform(go, (v) => held(v * 2)), x = useTransform(go, (v) => (1 - out(v)) * -28);
  return <motion.tr style={{ opacity, x }}>{cells.map((v, k) => <td key={k} className={cn("py-[0.5svh] pr-[1vw] last:pr-0 max-[900px]:py-1 max-[900px]:pr-3", k === 0 && "font-semibold")}>{v}</td>)}</motion.tr>;
}
function Typed() {
  const c = useClock()!, top = useTransform(c, (v) => `${at[1] + (at[3] / rows.length) * Math.min(rows.length - 1, Math.max(0, (v - T0) / STEP))}%`), opacity = useTransform(c, (v) => held((v - 0.12) / 0.06));
  return (
    <div className="relative flex h-full items-center max-[900px]:block"><Move when={[0, 0.2]} y={60} className="relative h-full shrink-0 max-[900px]:h-auto max-[900px]:w-[78%]"><img src={weather} width={1100} height={1589} alt="A full 1904 handwritten weather log page" className="block h-full w-auto max-[900px]:h-auto max-[900px]:w-full" loading="lazy" />
      <motion.span aria-hidden="true" className="absolute outline-3 outline-offset-2 outline-[var(--night)]" style={{ left: `${at[0]}%`, top: `${at[1]}%`, width: `${at[2]}%`, height: `${at[3]}%`, opacity }} />
      <motion.span aria-hidden="true" className="absolute bg-[var(--sun)] mix-blend-multiply" style={{ left: `${at[0]}%`, width: `${at[2]}%`, height: `${at[3] / rows.length}%`, top, opacity }} /></Move>
      <div data-ui className="relative -ml-[15%] shrink-0 self-center bg-[var(--night)] p-[clamp(18px,1.9vw,32px)] text-white max-[900px]:-mt-24 max-[900px]:ml-auto max-[900px]:w-fit"><table className="num text-[clamp(17px,min(1.55vw,3svh),29px)]/[1.2] font-medium tracking-[-0.02em]"><caption className="sr-only">What the model typed for seven rows of the page</caption><tbody>{rows.map((r, i) => <Row key={i} cells={r} i={i} />)}</tbody></table></div></div>
  );
}
/* The finder: what it found by itself on a page of the school's measurement book. */
function Boxes() {
  const c = useClock()!, edge = useTransform(c, (v) => held((v - 0.12) / 0.66)), clipPath = useTransform(edge, (v) => `inset(0 ${((1 - v) * 100).toFixed(2)}% 0 0)`), left = useTransform(edge, (v) => `${(v * 100).toFixed(2)}%`), opacity = useTransform(edge, (v) => (v > 0.002 && v < 0.998 ? 1 : 0));
  return (
    <div className="grid gap-5"><Move when={[0, 0.2]} y={60} className="relative"><img src={picture("page_21f1_16.webp")} width={1600} height={1016} alt="A full measurement book page with boxes drawn around each figure the model found." className="block h-auto w-full" loading="lazy" />
      <motion.svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true" className="absolute inset-0 size-full" style={{ clipPath }}>{found.map(({ kind, at: [x, y, w, h] }, i) => <rect key={i} x={x - 0.15} y={y - 0.25} width={w + 0.3} height={h + 0.5} fill={KIND[kind][1]} fillOpacity={0.14} stroke={KIND[kind][1]} strokeWidth={2.5} vectorEffect="non-scaling-stroke" />)}</motion.svg>
      <motion.i aria-hidden="true" className="absolute inset-y-0 w-[3px] bg-[var(--night)]" style={{ left, opacity }} /></Move>
      <ul className="flex flex-wrap gap-x-7 gap-y-2 font-medium">{Object.entries(KIND).map(([k, [w, c]]) => <li key={k} className="flex items-center gap-2.5"><i className="size-4" style={{ background: c }} />{w}</li>)}</ul></div>
  );
}

const Points = ({ of }: { of: [string, string][] }) => <dl className="grid gap-[3.4svh]">{of.map(([k, v], i) => <Move key={k} when={[0.05 + i * 0.13, 0.3 + i * 0.13]} y={26}><dt className="text-[clamp(23px,2.2vw,36px)]/[1.1] font-semibold tracking-[-0.04em]">{k}</dt><dd className="mt-2 max-w-[36em]">{v}</dd></Move>)}</dl>;
const LIMITS: [string, string][] = [
  ["It is overconfident", "In the open test, 38 of 575 numbers were wrong, and it flagged only one as unreadable."],
  ["Some 7s still turn into 1s", "Long numbers with no sum beside them are read a little worse than before."],
  ["Plain Hindi and Marathi text", "It lost about one point in a hundred. For running text, the original model is better."],
  ["Heavy blur and tiny images", "Both make it fail. Straighten and crop the page into three to ten rows first."],
];

/* What the finder tells apart, in the words of a building office. */
const KINDS: [string, string, string[]][] = [["#0d0d0d", "The page", ["Table", "Row"]], [KIND.size[1], "Sizes", ["How many", "Length", "Width", "Depth", "Pipe number"]], [KIND.made[1], "Results", ["Quantity", "Total", "Brought forward"]], [KIND.money[1], "Money", ["Rate", "Amount"]], [KIND.tick[1], "The checker's pen", ["Tick", "Crossed out", "Stamp", "Signature"]]];
const Kinds = () => (
  <div className="flex flex-col gap-[4.4svh]"><ul className="grid gap-[1.9svh]">{KINDS.map(([c, k, of], i) => <li key={k} className="grid grid-cols-[9.5em_1fr] items-baseline gap-x-6 max-[900px]:grid-cols-1 max-[900px]:gap-y-1.5"><span className="font-medium">{k}</span><span className="flex flex-wrap gap-1.5">{of.map((w, j) => <Move key={w} when={[0.05 + i * 0.07 + j * 0.03, 0.2 + i * 0.07 + j * 0.03]} y={14}><span className="block px-4 py-[1.1svh] text-[clamp(18px,1.6vw,26px)]/[1.2] font-semibold tracking-[-0.03em] text-white" style={{ background: c }}>{w}</span></Move>)}</span></li>)}</ul>
    <div className="grid gap-[1.6svh]">{([["Handwritten figures boxed on two real book pages", 52, 57], ["Boxes it drew that hold one figure", 52, 83]] as const).map(([k, a, b], i) => <div key={k}><p className="mb-1.5 flex justify-between gap-6 font-medium"><span>{k}</span><span className="num font-semibold">{a} of {b}</span></p><span className="relative block h-[clamp(20px,3.4svh,32px)] bg-black/8"><Grow when={[0.5 + i * 0.1, 0.85 + i * 0.1]} className="absolute inset-y-0 left-0 bg-[var(--night)]" style={{ width: `${(a / b) * 100}%` }} /></span></div>)}</div></div>
);

interface Panel { tab: string; say: string; body: ReactNode; full?: boolean }
interface Model { id: string; lines: string[]; one: string[]; name: string; more: ReactNode; panels: Panel[] }
const READER: Model = {
  id: "reader-h", lines: ["Milaan", "Reader 7B"], one: ["Milaan", "Reader 7B"], name: "Milaan-Reader-7B", more: <>{OPEN && <>Also <a className="underline underline-offset-3" href={`${HUB}Milaan-Reader-7B-FP8`}>in 8 bits</a>, <a className="underline underline-offset-3" href={`${HUB}Milaan-Reader-7B-W4A16`}>in 4 bits</a> and as <a className="underline underline-offset-3" href={`${HUB}Milaan-Reader-7B-LoRA`}>a LoRA of 341 MB</a>. </>}Tuned from Patram 1.5 7B by BharatGen. Apache 2.0.</>,
  panels: [
    { tab: "At work", say: "Give it a handwritten table and it types it out. This page was kept out of training.", body: <Typed />, full: true },
    { tab: "Results", say: "Out of 100 handwritten numbers in old weather books, the original read 70 right and ours reads 93. Three scores dropped slightly and are shown too.", body: <Tuned /> },
    { tab: "Training", say: "We did four training runs, each fixing errors from the last. The final one took an hour on one graphics card, with no real bills.", body: <Runs /> },
    { tab: "Limits", say: "One reading never approves money in Milaan. A sum, another paper or a person must confirm it for these reasons.", body: <Points of={LIMITS} /> },
  ],
};
const FINDER: Model = {
  id: "finder-h", lines: ["Milaan", "Finder"], one: ["Milaan Finder"], name: "Milaan-Finder", more: <>Tuned from RF-DETR Small by Roboflow. 135 MB. Apache 2.0.</>,
  panels: [
    { tab: "At work", say: "It draws a box around each figure so it can be read alone. Here it missed two and boxed five non-figures, so Milaan also checks for ink and reads each full row.", body: <Boxes /> },
    { tab: "What it knows", say: "It detects sixteen types of marks and was trained on 4,000 pages we drew ourselves. It mistakes some words for figures and misses many ticks, so it never runs alone.", body: <Kinds /> },
  ],
};

const PAGE = 0.84, TITLE = "!text-[clamp(41px,min(5.4vw,10.5svh),96px)]";
const Fill = () => { const scaleX = useClock()!; return <motion.i aria-hidden="true" className="absolute inset-0 origin-left bg-[var(--night)]" style={{ scaleX }} />; };
/** A model has a page of its own: its name and its doors stay, what there is to know about it goes by. */
function Page({ of: m, s, start, to }: { of: Model; s: MotionValue<number>; start: number; to: (v: number) => void }) {
  const [n, setN] = useState(0), last = m.panels.length - 1, p = m.panels[n]!, a = start + n * PAGE; useMotionValueEvent(s, "change", (v) => setN(Math.max(0, Math.min(last, Math.floor((v - start) / PAGE)))));
  const opacity = useTransform(s, (v) => (n ? held((v - a) / 0.07) : 1) * (n < last ? 1 - held((v - a - PAGE + 0.07) / 0.07) : 1)), y = useTransform(s, (v) => (n ? (1 - held((v - a) / 0.14)) ** 3 * 50 : 0));
  return (
    <div className="room grid h-full grid-cols-12 items-center gap-x-[clamp(24px,4vw,72px)] pt-[6svh] pb-[5svh]"><div className="col-span-5 flex flex-col gap-[3.2svh]"><During s={s} from={start - 0.45} to={start + 0.3}><Head id={m.id} lines={m.lines} when={[0, 0.5]} className={TITLE} /></During>
        <div className="grid">{m.panels.map((x, i) => <p key={x.tab} aria-hidden={i !== n || undefined} className={cn("lead col-start-1 row-start-1 max-w-[25em] font-medium", i !== n && "invisible")}>{i === n ? <motion.span className="block" style={{ opacity }}>{x.say}</motion.span> : x.say}</p>)}</div>
        <div className="flex gap-2" role="group" aria-label={`About ${m.lines.join(" ")}`}>{m.panels.map((x, i) => <button key={x.tab} type="button" aria-current={i === n ? "step" : undefined} onClick={() => to(start + (i + 0.72) * PAGE)} className="group flex-1 text-left"><During s={s} from={start + i * PAGE} to={start + (i + 1) * PAGE}><span className="relative block h-1.5 bg-black/14"><Fill /></span></During><span className={cn("mt-2 block text-[17px] whitespace-nowrap", i === n ? "font-semibold" : "opacity-70 group-hover:opacity-100")}>{x.tab}</span></button>)}</div><Doors name={m.name} more={m.more} /></div>
      <div className="col-span-7 min-w-0"><During key={n} s={s} from={n ? a + 0.02 : start - 0.45} to={a + PAGE * 0.8}><motion.div className={cn(p.full && "h-[80svh]")} style={{ opacity, y }}>{p.body}</motion.div></During></div></div>
  );
}
const RISE = 0.45, SECOND = READER.panels.length * PAGE + RISE, END = SECOND + FINDER.panels.length * PAGE;
function Both({ s, to }: { s: MotionValue<number>; to: (v: number) => void }) {
  const [two, setTwo] = useState(false), y = useTransform(s, (v) => `${((1 - held((v - SECOND + RISE) / RISE)) * 100).toFixed(2)}%`); useMotionValueEvent(s, "change", (v) => setTwo(v > SECOND - RISE / 2));
  return <><div className="h-full" inert={two}><Page of={READER} s={s} start={0} to={to} /></div><motion.div className="absolute inset-0 bg-[var(--sun)]" style={{ y }} inert={!two}><Page of={FINDER} s={s} start={SECOND} to={to} /></motion.div></>;
}
const Flat = ({ of: m, className }: { of: Model; className: string }) => (
  <section aria-labelledby={m.id} className={cn("room flex flex-col gap-14 py-16 text-[var(--night)]", className)}><Head id={m.id} lines={m.one} />{m.panels.map((p) => <div key={p.tab}><h3 className="text-[28px]/[1.1] font-semibold tracking-[-0.04em]">{p.tab}</h3><p className="mt-3 mb-7">{p.say}</p><Passing from={0.92} to={0.12}>{p.body}</Passing></div>)}<Doors name={m.name} more={m.more} /></section>
);
/** The two models we tuned, each on a page of its own, for anybody to take. The second slides over the first. */
export function Take() {
  const wide = useWide(1001, 700);
  return <>{wide ? <Pin screens={END} id="models" label="reader-h" className="bg-[var(--mint)] text-[var(--night)]">{(s, to) => <Both s={s} to={to} />}</Pin> : <div id="models"><Flat of={READER} className="bg-[var(--mint)]" /><Flat of={FINDER} className="bg-[var(--sun)]" /></div>}
    <section aria-labelledby="others-h" className="room grid grid-cols-12 items-end gap-x-6 gap-y-8 bg-white py-[clamp(48px,9svh,96px)]"><h3 id="others-h" className="col-span-5 text-[clamp(26px,2.5vw,40px)]/[1.08] font-semibold tracking-[-0.04em] max-[900px]:col-span-12">Three more open models find the page that answers a question</h3>
      <ul className="col-span-7 grid gap-1.5 max-[900px]:col-span-12">{OTHERS.map(([k, by, hub]) => <li key={hub}><a href={`https://huggingface.co/${hub}`} className="group flex items-center justify-between gap-5 bg-[#efefef] px-6 py-4 transition-colors duration-300 hover:bg-[var(--mint)]"><span><b className="text-[20px] font-semibold tracking-[-0.03em]">{k}</b> by {by}</span><ArrowUpRight size={20} weight="bold" className="shrink-0 transition-transform duration-300 group-hover:translate-x-0.5 group-hover:-translate-y-0.5" /></a></li>)}</ul></section></>;
}
