import { useRef, useState } from "react";
import { motion, useMotionValueEvent, useReducedMotion, useTransform, type MotionValue } from "motion/react";
import { cn } from "../../kit/cn";

import { held, Move, Passing, Pin, useOwn } from "./clock";
import { Head, Rise, useWide } from "./parts";
import { lightest } from "./pic";
import { stem, story, type At } from "./story";

const READS = ["Handwritten measurement books", "Lorry receipts", "Contractor bills", "Freight bills", "Price lists", "Supplier invoices", "Rate contracts", "Work orders", "Lab test reports", "Earlier bills"];
/** The kinds of paper it reads pass by with the scroll, after Motion Prompt #094. Where nothing may move, all of them stand there in rows. */
export function Tape() {
  const at = useRef<HTMLElement>(null), still = useReducedMotion(), p = useOwn(at, 1, 0), x = useTransform(p, (v) => `${(-3 - v * 31).toFixed(3)}%`);
  return <section ref={at} className="tape ticker" aria-label="Papers it reads"><motion.ul className={cn("bg-[var(--pine)] py-[18px] max-[900px]:py-3", still && "room !w-auto flex-wrap gap-y-1.5")} style={{ x: still ? 0 : x }}>{(still ? [0] : [0, 1]).flatMap((n) => READS.map((w) => <li key={`${n}${w}`} aria-hidden={n === 1} className="shrink-0 pr-14 text-[20px] font-medium tracking-[-0.02em]">{w}</li>))}</motion.ul></section>;
}

const PAPERS = [
  { name: "The bill", of: ["running_bill"], text: "What the contractor asks to be paid, line by line." },
  { name: "The measurement book", of: ["measurement_book"], text: "What the engineer measured on site, written by hand." },
  { name: "The agreement", of: ["agreement"], text: "The price that was agreed for each kind of work." },
  { name: "The reports", of: ["test_report", "other"], text: "What the laboratory found, and when the work was finished." },
];
const { wall } = story, sheet = lightest(stem(wall.image), devicePixelRatio > 1.4 ? 2400 : 1400), N = wall.pages.length, FIRST = 0.3, EACH = 0.24, SOFT = 0.04;
/** One page out of the picture that holds them all, whole, at the size of its place. */
const cut = ([l, t, w, h]: At) => ({ backgroundImage: `url(${sheet})`, backgroundSize: `${10000 / w}% ${10000 / h}%`, backgroundPosition: `${(100 * l) / (100 - w)}% ${(100 * t) / (100 - h)}%` });
/** How much one kind of paper is in the light: it comes, stays and goes with the scroll. The last one stays. */
const turn = (v: number, k: number) => held((v - FIRST - k * EACH + SOFT) / SOFT) * (k < PAPERS.length - 1 ? 1 - held((v - FIRST - (k + 1) * EACH + SOFT) / SOFT) : 1);
const usePart = (s: MotionValue<number>, k: number) => useTransform(s, (v) => turn(v, k));

/** Every page, whole. They are dealt out, then one kind after the other stands in the light. */
function Wall({ lit, step, from }: { lit?: MotionValue<number>[]; step: number; from: number }) {
  return <div role="img" aria-label={`All the pages behind one bill: ${PAPERS.map((p) => p.name.toLowerCase()).join(", ")}`} className="wall">{wall.pages.map((x, i) => { const r = (x.at[2] * wall.w) / (x.at[3] * wall.h), k = PAPERS.findIndex((p) => p.of.includes(x.kind)); return (
    <Move key={i} when={[from + i * step, from + i * step + 0.16]} y={110} turn={i % 2 ? 8 : -8} style={{ flexGrow: r, flexBasis: `calc(var(--tall) * ${r.toFixed(3)})`, aspectRatio: r.toFixed(3) }}><motion.i style={{ ...cut(x.at), ...(lit?.[k] ? { opacity: lit[k] } : {}) }} /></Move>); })}<span aria-hidden="true" className="rest" /></div>;
}
const Words = () => <><Head id="today-h" lines={["One bill, a pile", "of papers"]} className="!text-[clamp(41px,min(5.6vw,10svh),100px)]" /><Rise i={1}><p className="lead mt-[min(28px,3.4svh)] max-w-[23em] font-medium">Before anyone pays, somebody has to compare all the papers by hand, line after line. These are the papers of one school repair bill.</p></Rise></>;
const Kind = ({ p, on, now, go }: { p: (typeof PAPERS)[number]; on?: MotionValue<number>; now?: boolean; go?: () => void }) => {
  const body = <><motion.span aria-hidden="true" className="absolute inset-0 bg-[var(--sun)]" style={{ opacity: on ?? 0 }} /><span className="relative block text-[22px]/[1.25] font-semibold tracking-[-0.03em] max-[640px]:text-[19px]/[1.25]">{p.name}</span><span className="relative mt-0.5 block">{p.text}</span></>, look = "relative block w-full px-4 py-[clamp(8px,1.3svh,15px)] text-left";
  return <li>{go ? <button type="button" aria-pressed={now} onClick={go} className={look}>{body}</button> : <div className={look}>{body}</div>}</li>;
};

function Scene({ s, to }: { s: MotionValue<number>; to: (v: number) => void }) {
  const a = usePart(s, 0), b = usePart(s, 1), c = usePart(s, 2), d = usePart(s, 3), on = [a, b, c, d], all = useTransform(s, (v) => 1 - held((v - FIRST + SOFT) / SOFT)), lit = [useLit(a, all), useLit(b, all), useLit(c, all), useLit(d, all)], [n, setN] = useState(-1);
  useMotionValueEvent(s, "change", (v) => setN(v < FIRST ? -1 : Math.min(PAPERS.length - 1, Math.floor((v - FIRST) / EACH))));
  return <div className="room grid h-full grid-cols-12 items-center gap-x-6 pt-[8svh] pb-[6svh]"><div className="col-span-5 flex h-full flex-col justify-between gap-[3svh]"><div className="pt-[3svh] [@media(max-height:699px)]:pt-0"><Words /></div><ul className="-mx-4 grid [@media(max-height:699px)]:text-[16px]/[1.4]">{PAPERS.map((p, i) => <Kind key={p.name} p={p} on={on[i]} now={i === n} go={() => to(FIRST + (i + 0.5) * EACH)} />)}</ul></div>
    <div className="col-span-7"><Wall lit={lit} step={0.46 / N} from={-0.6} /></div></div>;
}
const useLit = (on: MotionValue<number>, all: MotionValue<number>) => useTransform(() => 0.4 + 0.6 * Math.max(on.get(), all.get()));

/** Every page behind one bill, and what each kind of paper is for. */
export function Today() {
  const wide = useWide(1001);
  if (wide) return <Pin screens={FIRST + PAPERS.length * EACH} label="today-h">{(s, to) => <Scene s={s} to={to} />}</Pin>;
  return <section aria-labelledby="today-h" className="room grid gap-12 py-[clamp(64px,9svh,120px)] max-[900px]:gap-7 max-[900px]:py-11"><div><Words /></div><Passing from={0.95} to={0.3}><Wall step={0.7 / N} from={0} /></Passing><ul className="-mx-4 grid gap-1 max-[640px]:grid-cols-2 max-[640px]:gap-x-0 max-[640px]:text-[16px]/[1.4]">{PAPERS.map((p) => <Kind key={p.name} p={p} />)}</ul></section>;
}
