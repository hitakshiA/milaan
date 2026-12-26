import { useRef, type ReactNode } from "react";
import { motion, useTransform, type MotionValue } from "motion/react";
import { cn } from "../../kit/cn";
import { amount } from "../../lib/format";
import { During, held, Move, Passing, Pin, useGo, Wipe, type Stretch } from "./clock";
import { fig, Head, Paper, Ring, Rise, Tick, useWide } from "./parts";
import { called, rupees, story, unit } from "./story";

const { book, bill, agreement, line } = story.agree, U = unit(line.unit), total = fig(book, "total");
const ROOMS = [
  { say: ["Drop in", "the papers"], text: "Upload phone photos, scans or PDFs in any order. Milaan straightens and sorts them for you.", field: "bg-[var(--pine)] text-white dark" },
  { say: ["It reads the", "handwriting"], text: "It finds the numbers on the page and reads them, whether they are printed or written by hand.", field: "bg-[var(--paper)]" },
  { say: ["It checks", "the sums"], text: "The sizes must multiply to the quantities beside them, and the quantities must add up to the total. If a number doesn't fit, Milaan reads it again.", field: "bg-[var(--sun)]" },
  { say: ["You get", "an answer"], text: "Every line of the bill is backed by the papers, on hold, or needs a person. You see the amount and the reason.", field: "bg-[var(--mint)]" },
];
/** The rows of the item, put together from the places of their numbers: how many, how long, how high, and what that makes. */
const rows = book.figures.filter((f) => f.key === "quantity").map((q) => { const y = q.at[1] + q.at[3] / 2; return { q, of: book.figures.filter((f) => ["number", "length", "breadth", "depth"].includes(f.key) && Math.abs(f.at[1] + f.at[3] / 2 - y) < 2.4 && f.at[0] < q.at[0]).sort((a, b) => a.at[0] - b.at[0]) }; });
const inWords = (r: (typeof rows)[number]) => r.of.map((f) => (f.key === "number" ? `${f.text} windows` : `${f.text} m`)).join(" × ");

/* Each part has a clock from 0 to 1. */
function Pile() {
  const wide = useWide();      // beside the words the papers drop, under them they come up, so they never lie on the words
  return (
  <div className="relative h-full">{[
    { of: agreement, name: "price list", tag: "Agreed prices", at: "left-0 top-0 w-[62%]", turn: -3, w: [0, 0.76] as Stretch }, { of: bill, name: "contractor's bill", tag: "Bill", at: "right-0 top-[21%] w-[60%]", turn: 2.5, w: [0.1, 0.88] as Stretch }, { of: book, name: "measurement book", tag: "Measurement book", at: "left-[7%] bottom-0 w-[62%]", turn: -1.5, w: [0.2, 1] as Stretch }].map(({ of, name, tag, at, turn, w }) => (
    <Move key={name} when={w} y={wide ? "-16svh" : 48} turn={turn * 3} fade={false} className={cn("absolute", at)}><div style={{ rotate: `${turn}deg` }}><Paper of={of} name={name} alt={`A whole page of the ${name}`} /><span className="chip absolute -top-[17px] left-4 bg-[var(--sun)]">{tag}</span></div></Move>))}</div>);
}
/* The rings go along the rows; what a row says is written under the page when its last figure is ringed. */
const marks = [...rows.flatMap((r) => [...r.of, r.q]), total];
const Read = () => (
  <div className="flex h-full flex-col justify-center gap-6"><Paper of={book} name="measurement book" alt={`The page with the windows: ${rows.map((r) => `${inWords(r)} is ${r.q.text}`).join(", ")}, together ${total.text} ${U}`}>{marks.map((f, i) => <Ring key={i} at={f.at} by={0.1} when={[0.04 + i * 0.09, 0.14 + i * 0.09]} />)}</Paper>
    <ul className="grid gap-1.5 text-[clamp(18px,1.5vw,23px)]/[1.25] font-semibold tracking-[-0.025em]">{rows.map((r, i) => <li key={r.q.text}><Move when={[0.36 + i * 0.36, 0.48 + i * 0.36]} y={0} x={-24} className="num flex flex-wrap justify-between gap-x-6"><span>{inWords(r)}</span><span>{r.q.text} {U}</span></Move></li>)}</ul></div>
);
/** One window at its true size. Its panes turn green when the sum they belong to is proved. */
function Pane({ w, h, proved }: { w: number; h: number; proved: Stretch }) {
  const at = useRef<HTMLDivElement>(null), go = useGo(at, { when: proved }), fill = useTransform(go, [0, 1], ["#ffdf85", "#8fdcab"]), c = Math.max(1, Math.round(w / 0.6)), r = Math.max(1, Math.round(h / 0.6)), W = w * 100, H = h * 100, b = 7, pw = (W - b * (c + 1)) / c, ph = (H - b * (r + 1)) / r;
  return <div ref={at}><svg viewBox={`0 0 ${W} ${H}`} style={{ width: `calc(var(--m) * ${w})`, height: `calc(var(--m) * ${h})` }} aria-hidden="true"><path d={`M0 0H${W}V${H}H0z`} fill="#0d0d0d" />{Array.from({ length: c * r }, (_, k) => <motion.rect key={k} x={b + (k % c) * (pw + b)} y={b + Math.floor(k / c) * (ph + b)} width={pw} height={ph} style={{ fill }} />)}</svg></div>;
}
/* The words of a card stand from the start. What the scroll adds is the proof: green panes, ticks, rings and the colour of the foot, which runs in behind its words. */
const FOOT = "relative -mx-8 -mb-8 px-8 max-[900px]:-mx-5 max-[900px]:-mb-5 max-[900px]:px-5";
const Sums = () => (
  <div className="flex h-full flex-col justify-between gap-[2svh] max-[900px]:gap-7"><p className="text-[clamp(20px,1.6vw,25px)]/[1.2] font-semibold tracking-[-0.03em]">{called(line)}</p>
    {rows.map((r, i) => { const n = Number(r.of[0]!.text), [w, h] = r.of.slice(1).map((f) => Number(f.text)) as [number, number], t = 0.05 + i * 0.36, each = 0.26 / n; return (
      <div key={r.q.text}><div className="panes" style={{ gridTemplateColumns: `repeat(${n > 7 ? Math.ceil(n / 2) : n}, auto)` }}>{Array.from({ length: n }, (_, k) => <Pane key={k} w={w} h={h} proved={[t + k * each, t + (k + 1) * each]} />)}</div>
        <p className="mt-[1.3svh] flex items-center gap-x-4 text-[clamp(17px,1.5vw,23px)]/[1.2] font-semibold tracking-[-0.03em] max-[900px]:flex-wrap"><span className="num max-[900px]:w-full">{inWords(r)}</span><span className="num ml-auto whitespace-nowrap max-[900px]:ml-0">{r.q.text} {U}</span><Tick when={[t + 0.26, t + 0.32]} size={26} className="text-[var(--go)]" /></p></div>); })}
    <div className={cn(FOOT, "bg-[#ececec] py-[2.4svh] max-[900px]:py-5")}><Wipe from="left" when={[0.75, 0.87]} className="absolute inset-0 bg-[var(--mint)]" /><div className="relative flex items-center justify-between gap-4 max-[520px]:gap-3"><div><p>Total</p><p className="num flex items-center gap-4 text-[clamp(28px,3.1vw,50px)]/[1.1] font-semibold tracking-[-0.045em] whitespace-nowrap">{total.text} {U}</p><p className="mt-1 flex items-center gap-2.5">The engineer wrote {total.text} too<Tick when={[0.94, 1]} size={22} className="text-[var(--go)]" /></p></div>
      <Paper of={book} name="measurement book" alt={`The page of the measurement book with ${total.text} written as the total`} className="w-[clamp(110px,min(23svh,14.4vw),230px)] shrink-0 max-[520px]:w-[42%]"><Ring at={total.at} by={0.5} when={[0.87, 0.94]} /></Paper></div></div></div>
);
const SAME = [
  { of: book, at: total.at, by: 0.6, name: "measurement book", k: "Measured on site", v: `${total.text} ${U}` },
  { of: bill, at: fig(bill, "qty_this_bill").at, by: 3, name: "contractor's bill", k: "On the bill", v: `${line.claimed_qty} ${U}` },
  { of: agreement, at: fig(agreement, "rate").at, by: 2.4, name: "price list", k: `Agreed price per ${U}`, v: `Rs ${amount(line.agreed_rate)}` },
];
/** The amount stays where it is. What stands beside it changes in one step, when the colour has passed it. */
function Result() {
  const at = useRef<HTMLDivElement>(null), q = useGo(at, { when: [0.82, 0.98] }), asked = useTransform(q, (v) => (v < 0.6 ? "visible" : "hidden")), backed = useTransform(q, (v) => (v < 0.6 ? "hidden" : "visible"));
  return <div ref={at} className={cn(FOOT, "bg-[var(--night)] py-[3svh] text-white max-[900px]:py-5")}><Wipe from="left" when={[0.82, 0.98]} className="absolute inset-0 bg-[var(--go)]" /><div className="relative flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1"><p className="big grid !text-[clamp(27px,2.7vw,46px)] whitespace-nowrap *:col-start-1 *:row-start-1"><motion.span style={{ visibility: asked }}>The bill asks for</motion.span><motion.span style={{ visibility: backed }}>Backed by the papers</motion.span></p><p className="num text-[clamp(30px,3.6vw,58px)]/[1] font-semibold tracking-[-0.05em]">Rs {rupees(line.payable_amount)}</p></div></div>;
}
const Answer = () => (
  <div className="flex h-full flex-col justify-between gap-[2.2svh] max-[900px]:gap-6"><p className="text-[clamp(20px,1.6vw,25px)]/[1.2] font-semibold tracking-[-0.03em]">{called(line)}</p>
    <div className="grid grid-cols-3 items-end gap-4 max-[900px]:gap-2.5">{SAME.map((x, i) => <div key={x.k}><Paper of={x.of} name={x.name} alt={`The whole page of the ${x.name} with ${x.v} ringed`} className="outline-1 outline-black/15"><Ring at={x.at} by={x.by} when={[0.06 + i * 0.12, 0.18 + i * 0.12]} /></Paper><p className="mt-3 text-[16px]/[1.3]">{x.k}</p><p className="num text-[clamp(16px,1.7vw,27px)]/[1.2] max-[350px]:text-[14px]/[1.2] font-semibold tracking-[-0.035em] whitespace-nowrap">{x.v}</p></div>)}</div>
    <ul className="grid gap-2 text-[clamp(17px,1.4vw,21px)]/[1.3] font-medium">{["The bill asks for what was measured", `The bill uses the agreed price, Rs\u00a0${amount(line.claimed_rate)}`].map((t, i) => <li key={t} className="flex items-center gap-3"><Tick when={[0.5 + i * 0.14, 0.6 + i * 0.14]} size={24} className="shrink-0 text-[var(--go)]" />{t}</li>)}</ul>
    <Result /></div>
);
const STATE = [Pile, Read, Sums, Answer], Box = ({ n, className }: { n: number; className?: string }) => { const S = STATE[n]!; return <div className={cn("text-[var(--night)]", n > 1 && "overflow-hidden bg-white p-8 max-[900px]:p-5", className)} data-ui><S /></div>; };

/* The walk in screens. A room stands still for its REST, then the next one pushes it out of the window within GO. No sheet passes over words, so between two rooms the window shows the foot of one and the head of the next, as any page does. */
const REST = [0.3, 0.5, 0.65, 0.55], GO = 0.25, IN = REST.map((_, i) => REST.slice(0, i).reduce((a, b) => a + b + GO, 0)), END = IN[3]! + REST[3]!;
/** How many rooms have been pushed out. */
const gone = (v: number) => IN.slice(1).reduce((n, a) => { const q = held((v - a + GO) / GO); return n + q * q * (3 - 2 * q); }, 0);
/** All four are there for a screen reader. When the keyboard goes into one that is out of the window, the walk goes there too. */
function Room({ s, to, i, className, children }: { s: MotionValue<number>; to: (v: number) => void; i: number; className: string; children: ReactNode }) {
  const y = useTransform(s, (v) => `${((i - gone(v)) * 100).toFixed(3)}%`);
  return <motion.div className={cn("room absolute inset-0 flex flex-col justify-between pt-[13svh] pb-[9svh]", className)} style={{ y }} onFocus={() => { if (Math.abs(i - gone(s.get())) > 0.5) to(IN[i]! + REST[i]! * 0.8); }}>{children}</motion.div>;
}
const Rooms = ({ s, to }: { s: MotionValue<number>; to: (v: number) => void }) => <>{ROOMS.map((r, i) => <Room key={r.say[0]} s={s} to={to} i={i} className={r.field}><Head as="h3" lines={r.say} when={i ? [-2, -1.5] : undefined} className="!text-[clamp(41px,5.4vw,104px)]" /><p className="lead max-w-[16em] font-medium">{r.text}</p>
  <div className="absolute top-1/2 right-[var(--edge)] w-[min(51vw,86svh)] -translate-y-1/2"><During s={s} from={i ? IN[i]! - 0.04 : -1.1} to={i ? IN[i]! + REST[i]! * 0.72 : -0.1}><Box n={i} className="h-[min(80svh,max(760px,68svh))]" /></During></div></Room>)}</>;
/** One line of a bill goes from paper to payment, after Motion Prompt #077. */
export function Walk() {
  const wide = useWide(), head = <h2 id="how-h" className="sr-only">How it works: from paper to an answer</h2>;
  if (!wide) return <section id="how" aria-labelledby="how-h">{head}{ROOMS.map((r, i) => <div key={r.say[0]} className={cn("room flex flex-col gap-8 overflow-clip py-16 max-[900px]:gap-5 max-[900px]:py-10", r.field)}><Head as="h3" lines={r.say} /><Rise i={1}><p className="max-w-[26em]">{r.text}</p></Rise><Passing from={0.95} to={i ? 0.12 : 0.35}><Box n={i} className={cn("flat w-full max-w-[640px]", i === 0 && "aspect-[1/1.12]", i > 1 && "min-h-[380px]")} /></Passing></div>)}</section>;
  return <Pin screens={END} id="how" label="how-h">{(s, to) => <>{head}<Rooms s={s} to={to} /></>}</Pin>;
}
