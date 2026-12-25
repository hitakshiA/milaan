import { useEffect, useRef, useState, type ReactNode } from "react";
import { motion, useMotionValueEvent, useTransform, type MotionValue } from "motion/react";
import data from "../../assets/story/steps.json";
import { cn } from "../../kit/cn";
import type { Quality } from "../../types";
import { TONGUES, TUNED } from "./facts";
import { During, Grow, held, Move, Passing, Pin, useClock, useOwn, Wipe, type Stretch } from "./clock";
import { Cross, fig, Head, Paper, Ring, Rise, Tick, useWide } from "./parts";
import { story } from "./story";

type Box = [number, number, number, number];
const seen = data as unknown as { marks: { kind: string; at: Box }[]; looks: Record<string, { how: string; text: string | null }[]> };
const { book, bill, agreement } = story.agree;

/* The machine: every dot is one figure of a real bill. */
interface Lot { n: number; color: string }
const CELL = 12, TIME = 6.3;
/** The figures fly out of the page, through the four parts of the machine, and settle where they ended up. How far they are is the clock's business: `t` runs from 0 to TIME, both ways. Everything is measured from the boxes on the page, so the same drawing works across and down. */
function useFlow(lots: Lot[], clock: MotionValue<number>) {
  const stage = useRef<HTMLDivElement>(null), sheet = useRef<HTMLCanvasElement>(null), paint = useRef<(t: number) => void>(() => undefined);
  useEffect(() => {
    const host = stage.current, c = sheet.current; if (!host || !c || !lots.length) return;
    const g = c.getContext("2d")!, total = lots.reduce((s, l) => s + l.n, 0), kinds: number[] = []; lots.forEach((l, k) => { for (let i = 0; i < l.n; i++) kinds.push(k); });
    let seed = 7; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
    for (let i = kinds.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [kinds[i], kinds[j]] = [kinds[j]!, kinds[i]!]; }
    const lane = kinds.map(() => rnd()), nth = lots.map(() => 0), dots = kinds.map((k, i) => ({ k, lane: lane[i]!, cell: nth[k]!++, start: (i / total) * 2.9 }));
    let W = 0, H = 0, across = true, gates: { a: number; b: number }[] = [], from = { x: 0, y: 0, w: 0, h: 0 }, ends: { x: number; y: number; cols: number }[] = [];
    const layout = () => {
      const put = (e: HTMLElement) => { let x = 0, y = 0; for (let n: HTMLElement | null = e; n && n !== host; n = n.offsetParent as HTMLElement | null) { x += n.offsetLeft; y += n.offsetTop; } return { x, y, w: e.offsetWidth, h: e.offsetHeight }; }, own = [...host.querySelectorAll<HTMLElement>("[data-lot]")];
      own.forEach((e, k) => { const cols = Math.max(1, Math.floor(e.clientWidth / CELL)); e.style.height = `${Math.ceil(lots[k]!.n / cols) * CELL}px`; });
      W = host.offsetWidth; H = host.offsetHeight; across = getComputedStyle(host).flexDirection === "row"; from = put(host.querySelector("[data-from]")!); gates = [...host.querySelectorAll<HTMLElement>("[data-gate]")].map((e) => { const b = put(e); return across ? { a: b.x, b: b.x + b.w } : { a: b.y, b: b.y + b.h }; }); ends = own.map((e) => { const b = put(e); return { x: b.x, y: b.y, cols: Math.max(1, Math.floor(b.w / CELL)) }; });
      const d = Math.min(2, devicePixelRatio || 1); c.width = W * d; c.height = H * d; c.style.width = `${W}px`; c.style.height = `${H}px`; g.setTransform(d, 0, 0, d, 0, 0);
    };
    paint.current = (t) => {
      g.clearRect(0, 0, W, H); const s0 = across ? from.x + from.w * 0.8 : from.y + from.h * 0.8, s1 = gates[3]!.b, go = 2.6;
      for (const d of dots) {
        const lot = lots[d.k]!, u = (t - d.start) / go, e = ends[d.k]!, tx = e.x + (d.cell % e.cols) * CELL + CELL / 2, ty = e.y + Math.floor(d.cell / e.cols) * CELL + CELL / 2; if (u < 0) continue;
        const wide = (across ? H : W) * (0.08 + 0.84 * d.lane), v0 = across ? from.y + from.h * (0.15 + 0.7 * d.lane) : from.x + from.w * (0.15 + 0.7 * d.lane); let x: number, y: number, col = "rgba(255,255,255,0.55)", r = 2.3;
        if (u < 1) { const m = s0 + (s1 - s0) * u, near = held((m - s0) / Math.max(1, gates[0]!.a - s0)), v = v0 + (wide - v0) * near * near * (3 - 2 * near); [x, y] = across ? [m, v] : [v, m]; if (gates.some((k) => m > k.a && m < k.b)) continue; col = m > gates[2]!.a || (m > gates[0]!.b && lot.color === MISS) ? lot.color : m > gates[1]!.a ? "#ffffff" : col; }
        else { const q = Math.min(1, (t - d.start - go) / 0.75), z = 1 - (1 - q) ** 4, a = across ? s1 : wide, b = across ? wide : s1; x = a + (tx - a) * z; y = b + (ty - b) * z; col = lot.color; r = 2.3 + 1.9 * z; }
        g.fillStyle = col; g.beginPath(); g.arc(x, y, r, 0, 6.2832); g.fill();
      }
    };
    const again = () => { layout(); paint.current(clock.get() * TIME); }, eyes = new ResizeObserver(again); eyes.observe(host); again(); return () => eyes.disconnect();
  }, [lots, clock]);
  useMotionValueEvent(clock, "change", (v) => paint.current(v * TIME));
  return { stage, sheet };
}

const MISS = "#fbc6c5", GATES = [
  { name: "Finder", text: "A small vision model marks every figure on the page.", from: "RF-DETR Small, tuned by us", look: "bg-[#262626] basis-[13%]" },
  { name: "Patram 1.5", text: "BharatGen's model reads each figure alone, then reads it again with its row.", from: "7.8 billion parameters, tuned by us on handwriting", look: "bg-[var(--mint)] text-[var(--night)] basis-[22%]" },
  { name: "Sums", text: "The figures have to multiply and add up. A reading that doesn't fit is thrown out.", from: "Exact arithmetic in code", look: "bg-[#262626] basis-[13%]" },
  { name: `${story.checks.length} checks`, text: "Then each paper is compared with the others.", from: "Written rules in code", look: "bg-[#262626] basis-[13%]" },
], ENDS = [["Proved", "It goes into the answer."], ["Unclear", "A person is asked."], ["Not seen", "The line stays open."]] as const;
function Machine({ q, flow, when }: { q?: Quality; flow: MotionValue<number>; when: (i: number) => Stretch }) {
  const [lots] = useState<Lot[]>(() => [{ n: q?.real.reduce((s, r) => s + r.accepted, 0) ?? 454, color: "#bdeccb" }, { n: q?.asked ?? 97, color: "#ffdf85" }, { n: q?.unseen ?? 16, color: MISS }]), { stage, sheet } = useFlow(lots, flow);
  return <><p className="sr-only">Every figure of a bill goes through four steps: {GATES.map((k) => `${k.name}: ${k.text}`).join(" ")} At the end it is proved, a person is asked, or its line stays open.</p>
    <div ref={stage} aria-hidden="true" className="relative flex min-h-0 flex-1 items-stretch gap-[3.4%] max-[1000px]:flex-col max-[1000px]:gap-9"><canvas ref={sheet} className="pointer-events-none absolute inset-0 z-10" />
      <div data-from className="relative w-[9%] shrink-0 self-center max-[1000px]:w-[46%]"><Paper of={book} name="measurement book" alt="A handwritten page of the measurement book" /></div>
      {GATES.map((k, i) => <div key={k.name} data-gate className={cn("relative grow max-[1000px]:basis-auto", k.look.split(" ").filter((x) => x.startsWith("basis")).join(" "))}><Wipe when={when(i)} className={cn("flex h-full flex-col justify-between gap-6 px-5 py-6 max-[1000px]:gap-3 max-[1000px]:py-5", k.look.replace(/ ?basis-\S+/, ""))}><p className="text-[clamp(24px,2.2vw,38px)]/[1.05] font-semibold tracking-[-0.045em]">{k.name}</p><div><p className="text-[17px]/[1.4]">{k.text}</p><p className="mt-3 text-[16px]/[1.35] font-semibold">{k.from}</p></div></Wipe></div>)}
      <div className="relative flex w-[19%] shrink-0 flex-col justify-center gap-[3.4svh] max-[1000px]:w-full">{lots.map((l, k) => <div key={l.color}><p className="text-[clamp(22px,1.9vw,30px)]/[1.1] font-semibold tracking-[-0.04em]">{ENDS[k]![0]}</p><p className="mt-1 mb-2.5 text-[16px]/[1.35]">{ENDS[k]![1]}</p><div data-lot /></div>)}</div></div></>;
}

/* The parts, one by one, on the same page. Each has a clock from 0 to 1. */
const Two = ({ rows, from, to }: { rows: { name: string; a: number; b: number }[]; from: string; to: string }) => (
  <div className="grid gap-5">{rows.map((r, i) => <div key={r.name}><p className="mb-2 font-medium">{r.name}</p>{([[from, r.a, "bg-white/35"], [to, r.b, "bg-[var(--mint)]"]] as const).map(([k, v, look], j) => { const t = 0.2 + i * 0.16 + j * 0.1; return <div key={k} className="mb-1.5 grid grid-cols-[1fr_auto] items-center gap-3"><span className="relative block h-9 bg-white/8"><Grow when={[t, t + 0.34]} className={cn("absolute inset-y-0 left-0", look)} style={{ width: `${v}%` }} /><span className={cn("absolute inset-y-0 left-3 flex items-center text-[16px] font-medium", j && v > 30 && "text-[var(--night)]")}>{k}</span></span><span className="num w-[2.4em] text-right text-[20px] font-semibold tracking-[-0.03em]">{Math.round(v)}</span></div>; })}</div>)}</div>
);
const tuned = (n: string) => TUNED.find((t) => t.name === n)!, ink = seen.marks.filter((m) => !["tick", "stamp"].includes(m.kind) && m.at[2] - m.at[0] < 0.2), kind = (k: string) => seen.marks.filter((m) => m.kind === k);
/** A place where the first look and the closer one differ. */
const alone = (key: string) => seen.looks[key]?.find((x) => x.how === "alone in its box")?.text ?? "";
const doubt = Object.entries(seen.looks).flatMap(([key, l]) => { const a = alone(key), b = l.find((x) => x.how === "closer")?.text, row = key.split(".")[0]!; return b && a !== b && /^\d\.\d\d$/.test(a) && /^\d\.\d\d$/.test(b) ? [{ a, b, number: alone(`${row}.number`), depth: alone(`${row}.depth`), written: alone(`${row}.quantity`) }] : []; })[0]!, times = (v: string) => (Number(doubt.number) * Number(v) * Number(doubt.depth)).toFixed(2);
const odia = TONGUES.find((t) => t.name === "Odia")!, kannada = TONGUES.find((t) => t.name === "Kannada")!, asked = story.asked.filter((a) => a.picture && ["or", "ta", "hi"].includes(a.lang)).slice(0, 3), COLOUR = { figure: "#0f8a5a", tick: "#d6301a", stamp: "#d99a00" };
const PARTS: { id: string; say: string[]; text: string; model: string; made: string; fact: ReactNode }[] = [
  { id: "find", say: ["It finds every", "mark on the page"], text: "It puts a box around numbers, pen ticks, stamps and crossed-out words, so each is read for what it is and a tick is not taken for a 1.", model: "Milaan Finder", made: "RF-DETR Small by Roboflow, tuned by us", fact: <ul className="flex flex-wrap gap-x-8 gap-y-3 text-[19px] font-medium">{([["Figures", COLOUR.figure], ["Pen ticks", COLOUR.tick], ["Stamps", COLOUR.stamp]] as const).map(([w, c], i) => <li key={w}><Move when={[0.3 + i * 0.12, 0.45 + i * 0.12]} y={14} className="flex items-center gap-2.5"><i className="size-4" style={{ background: c }} />{w}</Move></li>)}</ul> },
  { id: "read", say: ["Patram reads", "each one alone"], text: "Reading one box alone stops guesses from nearby numbers. Then it reads the whole row as a second check.", model: "Milaan Reader 7B", made: "Patram 1.5 by BharatGen, tuned by us on handwritten figures", fact: <><p className="mb-4">Correct handwritten figures, out of 100</p><Two from="Patram as released" to="After our tuning" rows={[{ name: "Lengths in metres", a: tuned("Handwritten lengths").plain, b: tuned("Handwritten lengths").tuned }, { name: "Quantities", a: tuned("Handwritten quantities").plain, b: tuned("Handwritten quantities").tuned }]} /></> },
  { id: "prove", say: ["Sums check", "the reading"], text: `Two reads of the ringed length gave ${doubt.a} and ${doubt.b}. Instead of guessing, Milaan checks both against the sum on the page.`, model: "Exact arithmetic", made: "Checked by code, with no model", fact: <ul className="grid gap-3 text-[clamp(20px,1.9vw,30px)]/[1.15] font-semibold tracking-[-0.035em]">{([[doubt.a, false], [doubt.b, true]] as const).map(([v, ok], i) => <li key={v}><Move when={[0.3 + i * 0.22, 0.46 + i * 0.22]} y={0} x={44} className={cn("flex items-center justify-between gap-4 px-5 py-4 text-[var(--night)]", ok ? "bg-[var(--mint)]" : "bg-[var(--pink)]")}><span className="num">{doubt.number} × {v} × {doubt.depth} = {times(v)}</span>{ok ? <Tick when={[0.7, 0.84]} size={32} className="text-[var(--go)]" /> : <Cross when={[0.48, 0.6]} size={26} className="text-[#a3260f]" />}</Move></li>)}<li className="text-[17px]/[1.4] font-normal tracking-normal">The engineer wrote {doubt.written} at the end of the row.</li></ul> },
  { id: "compare", say: ["Compare", "the papers"], text: "The measured quantity, agreed price and bill must match. When they disagree, Milaan holds the amount and shows both pages.", model: `${story.checks.length} written checks`, made: "Every rule can be read and audited", fact: <ul className="grid gap-2.5">{["Does the bill claim the quantity in the book?", "Is the rate in the bill the agreed rate?", "Is anything measured twice?"].map((t, i) => <li key={t}><Move when={[0.4 + i * 0.13, 0.55 + i * 0.13]} y={14} className="flex items-center gap-3 text-[19px]/[1.3] font-medium"><Tick when={[0.5 + i * 0.13, 0.64 + i * 0.13]} size={26} className="text-[var(--mint)]" />{t}</Move></li>)}</ul> },
  { id: "ask", say: ["It answers in", `${TONGUES.length} languages`], text: "Two search models scan the file together. BharatGen's model handles languages like Odia and Kannada that the other misses.", model: "Param2-Embedding", made: "BharatGen, with Nemotron search by NVIDIA", fact: <><p className="mb-4">Right passage found first, out of 100 questions</p><Two from="Nemotron" to="Param2" rows={[{ name: "Odia", a: odia.nemotron, b: odia.param2 }, { name: "Kannada", a: kannada.nemotron, b: kannada.param2 }]} /></> },
];
const Boxes = ({ of, colour, fill = 0.18 }: { of: Box[]; colour: string; fill?: number }) => <svg viewBox="0 0 1 1" preserveAspectRatio="none" className="absolute inset-0 size-full" aria-hidden="true">{of.map(([a, b, c, d], i) => <rect key={i} x={a} y={b} width={c - a} height={d - b} fill={colour} fillOpacity={fill} stroke={colour} strokeWidth="2.5" vectorEffect="non-scaling-stroke" />)}</svg>;
/** A bar of light goes down the page and leaves its finds behind. */
function Beam({ children }: { children: ReactNode }) {
  const c = useClock()!, b = useTransform(c, (v) => held((v - 0.04) / 0.72) * 100), clipPath = useTransform(b, (v) => `inset(0 0 ${(100 - v).toFixed(2)}% 0)`), top = useTransform(b, (v) => `${v.toFixed(2)}%`), opacity = useTransform(b, (v) => (v > 0 && v < 100 ? 1 : 0));
  return <><motion.div aria-hidden="true" className="pointer-events-none absolute inset-0" style={{ clipPath }}>{children}</motion.div><motion.i aria-hidden="true" className="absolute inset-x-0 h-[4px] bg-[var(--go)]" style={{ top, opacity }} /></>;
}
/** The page as the machine has it in hand at each part. */
function View({ id }: { id: string }) {
  if (id === "compare") return <div className="relative h-full min-h-[320px]">{[{ of: agreement, n: "price list", at: "left-0 top-0 w-[56%]", key: "rate", by: 1.6 }, { of: bill, n: "contractor's bill", at: "right-0 top-[20%] w-[56%]", key: "qty_this_bill", by: 2 }, { of: book, n: "measurement book", at: "left-[6%] bottom-0 w-[56%]", key: "total", by: 0.4 }].map((x, i) => <Move key={x.n} when={[i * 0.12, 0.3 + i * 0.12]} y={110} className={cn("absolute", x.at)}><Paper of={x.of} name={x.n} alt={`A page of the ${x.n} with the figure ringed`}><Ring at={fig(x.of, x.key).at} by={x.by} when={[0.4 + i * 0.1, 0.52 + i * 0.1]} /></Paper></Move>)}</div>;
  if (id === "ask") return <div className="flex h-full flex-col justify-center gap-[2.4svh]"><ul className="grid gap-2">{asked.map((a, i) => <li key={a.lang}><Move when={[i * 0.1, 0.22 + i * 0.1]} y={0} x={-70}><p lang={a.lang} className="w-fit max-w-full bg-[var(--sun)] px-5 py-[1.2svh] text-[clamp(18px,1.6vw,25px)]/[1.35] font-semibold text-[var(--night)]">{a.q}</p></Move></li>)}</ul><Paper of={asked[0]!.picture!} name="price list" alt={`The page with the answer: ${asked[0]!.text}`} className="w-[min(100%,72svh)]"><Ring at={asked[0]!.picture!.at} by={0.5} when={[0.45, 0.6]} /></Paper></div>;
  return <div className="flex h-full items-center"><Paper of={book} name="measurement book" className="w-full" alt="The handwritten page with what the machine found on it">
    {id === "find" && <Beam><Boxes of={ink.map((m) => m.at)} colour={COLOUR.figure} /><Boxes of={kind("tick").map((m) => m.at)} colour={COLOUR.tick} fill={0.12} /><Boxes of={kind("stamp").map((m) => m.at)} colour={COLOUR.stamp} /></Beam>}
    {id === "read" && <Beam>{story.read.map((f, i) => <span key={i} className="num absolute flex items-center justify-center bg-[var(--mint)] text-[clamp(10px,1.35vw,21px)] font-semibold tracking-[-0.03em] text-[var(--night)]" style={{ left: `${f.at[0] - 0.8}%`, top: `${f.at[1] - 0.8}%`, minWidth: `${f.at[2] + 1.6}%`, height: `${f.at[3] + 1.6}%` }}>{f.text}</span>)}</Beam>}
    {id === "prove" && [book.figures[5]!, book.figures[7]!].map((f, i) => <Ring key={i} at={f.at} no={i === 0} by={0.3} when={[0.08 + i * 0.5, 0.2 + i * 0.5]} />)}</Paper></div>;
}
const Say = ({ x }: { x: (typeof PARTS)[number] }) => <><h3 className="big !text-[clamp(33px,min(3.7vw,6.4svh),70px)]">{x.say.map((l) => <span key={l} className="block">{l}</span>)}</h3><p className="mt-[2.2svh] max-w-[30em]">{x.text}</p><div className="my-[3svh] bg-white/10 px-5 py-4"><p className="text-[clamp(24px,2.1vw,34px)]/[1.1] font-semibold tracking-[-0.04em]">{x.model}</p><p className="mt-1">{x.made}</p></div>{x.fact}</>;

const EACH = 0.8, LAST = PARTS.length - 1;
/** One part fills the window, plays, and makes room for the next. */
function Part({ s, i }: { s: MotionValue<number>; i: number }) {
  const x = PARTS[i]!, opacity = useTransform(s, (v) => (i ? held((v - i * EACH) / 0.08) : 1) * (i < LAST ? 1 - held((v - (i + 1) * EACH + 0.08) / 0.08) : 1)), y = useTransform(s, (v) => (i ? (1 - held((v - i * EACH) / 0.16)) ** 3 * 60 : 0) - (i < LAST ? held((v - (i + 1) * EACH + 0.08) / 0.08) * 30 : 0));
  return <During s={s} from={i ? i * EACH + 0.03 : -0.4} to={(i + 0.86) * EACH}><motion.div className="grid min-h-0 flex-1 grid-cols-12 items-center gap-x-[clamp(24px,4vw,72px)]" style={{ opacity, y }}><div className="col-span-7 h-[min(78svh,46vw)]"><View id={x.id} /></div><div className="col-span-5"><Say x={x} /></div></motion.div></During>;
}
function Parts({ s, to }: { s: MotionValue<number>; to: (v: number) => void }) {
  const [n, setN] = useState(0); useMotionValueEvent(s, "change", (v) => setN(Math.max(0, Math.min(LAST, Math.floor(v / EACH)))));
  return <><Part key={n} s={s} i={n} /><div className="flex gap-2" role="group" aria-label="Steps in the pipeline">{PARTS.map((k, i) => <button key={k.id} type="button" aria-label={k.model} aria-current={i === n ? "step" : undefined} onClick={() => to((i + 0.7) * EACH)} className="group flex-1 text-left"><During s={s} from={i * EACH} to={(i + 1) * EACH}><span className="relative block h-1.5 bg-white/18"><Line /></span></During><span className={cn("mt-2 block truncate text-[16px]", i === n ? "font-semibold" : "opacity-65 group-hover:opacity-100")}>{k.model}</span></button>)}</div></>;
}
const Line = () => { const scaleX = useClock()!; return <motion.i aria-hidden="true" className="absolute inset-0 origin-left bg-[var(--mint)]" style={{ scaleX }} />; };

const LEAD = "BharatGen's Patram 1.5 is the only model that reads your papers. We tuned it on handwriting and added checks around it, so no figure is accepted on the model's word alone.", LINES = ["Patram reads,", "sums prove it"];
function Down({ q }: { q?: Quality }) { const at = useRef<HTMLDivElement>(null), flow = useOwn(at, 0.7, 0.9, { foot: true }); return <div ref={at} className="mt-12 flex"><Passing from={0.95} to={0.2} className="flex w-full"><Machine q={q} flow={flow} when={(i) => [i * 0.2, 0.3 + i * 0.2]} /></Passing></div>; }
function Across({ q, s }: { q?: Quality; s: MotionValue<number> }) { const flow = useTransform(s, (v) => held((v + 0.15) / 1.85)); return <Machine q={q} flow={flow} when={(i) => [-0.6 + i * 0.13, -0.25 + i * 0.13]} />; }
/** What is inside: first the figures of a real bill go through the whole machine, then each part shows its work on one page. */
export function Engine({ q }: { q?: Quality }) {
  const wide = useWide(1001);
  return (
    <div className="dark bg-[var(--night)] text-white">
      {wide ? <><Pin screens={1.8} id="engine" label="engine-h" inner="room flex flex-col gap-[4.5svh] pt-[9svh] pb-[7svh]">{(s) => <><div className="grid grid-cols-12 items-end gap-x-6"><Head id="engine-h" lines={LINES} className="col-span-7 !text-[clamp(41px,min(5.6vw,10svh),100px)]" /><Rise className="col-span-5"><p className="lead font-medium">{LEAD}</p></Rise></div><Across key={q ? 1 : 0} q={q} s={s} /></>}</Pin>
        <Pin screens={PARTS.length * EACH} label="parts-h" inner="room flex flex-col gap-[2svh] pt-[5svh] pb-[3svh]">{(s, to) => <><h3 id="parts-h" className="sr-only">Each step in detail</h3><Parts s={s} to={to} /></>}</Pin></>
        : <section id="engine" aria-labelledby="engine-h" className="room py-16"><Head id="engine-h" lines={LINES} /><Rise i={1}><p className="lead mt-6 font-medium">{LEAD}</p></Rise><Down key={q ? 1 : 0} q={q} /><div className="mt-20 grid gap-20">{PARTS.map((k) => <Passing key={k.id} from={0.9} to={-0.15}><Say x={k} /><div className={cn("mt-8", k.id === "compare" && "h-[92vw]")}><View id={k.id} /></div></Passing>)}</div></section>}
    </div>
  );
}
