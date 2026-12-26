import { useEffect, useRef, useState, type ComponentProps, type ReactNode } from "react";
import { motion, useTransform, type MotionValue } from "motion/react";
import { cn } from "../../kit/cn";
import type { Damage, TradeOff } from "../../types";
import { Grow, held, Move, out, Passing, useClock, type Stretch } from "./clock";
import { BIG, FORMS, GROUPS, RUNS, SPEED, TESTS, TONGUES, TUNED, WAYS } from "./facts";
import { Head } from "./parts";

/* A reader stops anywhere. So nothing here fades: a text is there or it is not, and a movement is short and followed by a long rest. */
/** Comes up a little way with its place in the window and can be read all the while. */
export const Up = ({ i = 0, ...rest }: { i?: number } & ComponentProps<typeof Move>) => <Move fade={false} late={i * 0.035} y={26} {...rest} />;
/** A heading that has come up by the time it stands in the window. */
export const Top = (p: ComponentProps<typeof Head>) => <Passing from={0.97} to={0.87}><Head when={[0, 1]} {...p} /></Passing>;
/** Text that belongs to a drawing stands there only when the drawing is complete, so no number is seen beside half a bar. */
export function Full({ className, style, children }: { className?: string; style?: { left: string }; children: ReactNode }) { const c = useClock()!, opacity = useTransform(c, (v) => (v > 0.999 ? 1 : 0)); return <motion.span className={className} style={{ ...style, opacity }}>{children}</motion.span>; }

/* Every chart here is drawn by the clock of the field it stands on, so it grows and goes back with the scroll. All bars of a chart grow together. */
const ALL: Stretch = [0, 1];
export const GOOD = "#2f9770"; const DEEP = "#0f6146", BAD = "#df4a2a", REST = "#d9d9d9", GREY = "#8d8d8d", PALE = "#a9cfbc";
const n0 = (n: number) => n.toLocaleString("en-IN"), pc = (v: number, d = 1) => `${(v * 100).toFixed(d)}%`;

function useSize() {
  const at = useRef<HTMLDivElement>(null), [size, set] = useState<[number, number]>([640, 400]);
  useEffect(() => { const o = new ResizeObserver(([e]) => set([Math.round(e!.contentRect.width), Math.round(e!.contentRect.height)])); if (at.current) o.observe(at.current); return () => o.disconnect(); }, []);
  return [at, ...size] as const;
}
const Bar = ({ part, colour }: { part: number; colour: string }) => <Grow when={ALL} className="absolute inset-y-0 left-0" style={{ width: `${part * 100}%`, background: colour }} />;
const useStage = (a: number, b: number): MotionValue<number> => { const c = useClock()!; return useTransform(c, (v) => held((v - a) / (b - a))); };
export const Key = ({ of, className }: { of: [string, string][]; className?: string }) => <p className={cn("flex flex-wrap gap-x-6 gap-y-1.5 text-[16px]", className)}>{of.map(([c, w]) => <span key={w} className="flex items-center gap-2.5"><i className="size-3.5" style={{ background: c }} />{w}</span>)}</p>;

/** What was accepted in each test, and how much of it was wrong. The wrong part is drawn at least 3 px wide, so that it can be seen. */
const red = (t: { accepted: number; figures: number; all: number; wrong: number }) => `max(3px, ${(t.wrong / t.all) * (t.accepted / t.figures) * 100}%)`;
export function Tests() {
  return (
    <div><Key of={[[GOOD, "Accepted and right"], [BAD, "Accepted and wrong"], [REST, "Left to a person"]]} className="mb-[2.6svh]" />
      <ul className="flex flex-col gap-[2.5svh] max-[900px]:gap-6 [@media(min-width:1101px)_and_(max-height:760px)]:gap-[1.7svh]">{TESTS.map((t) => (
        <li key={t.name} className="grid grid-cols-12 items-start gap-x-6 gap-y-2"><div className="col-span-6 max-[900px]:col-span-12"><h4 className="text-[19px]/[1.2] font-semibold tracking-[-0.025em]">{t.name}</h4><p className="mt-1 text-[16px]/[1.35]">{t.what}</p></div>
          <div className="col-span-6 max-[900px]:col-span-12"><div className="relative h-[clamp(22px,4.2svh,48px)] max-[900px]:h-[37px]" style={{ background: REST }}><Bar part={t.accepted / t.figures} colour={GOOD} />{t.wrong > 0 && <Full><i className="absolute inset-y-0" style={{ left: `calc(${(t.accepted / t.figures) * 100}% - ${red(t)})`, width: red(t), background: BAD }} /></Full>}</div>
            <p className="mt-1.5 text-[16px]/[1.35]"><Full><b className="num font-semibold">{n0(t.accepted)} of {n0(t.figures)}</b> accepted. <b className="num font-semibold">{t.wrong === 0 ? "None" : t.wrong} wrong</b>{t.all > t.accepted && ` of all ${n0(t.all)} checked`}</Full></p></div></li>))}</ul></div>
  );
}

/** More accepted without a person against more of it wrong. */
const TOP = 0.035, LINE: Record<string, [string, number, string, number]> = { look: ["#a5a5a5", 3, "One read, by confidence", -2], agree: ["#6b6b6b", 3, "Multiple reads agree", -10], proof: [DEEP, 5, "Proof, then agreeing reads", 16] };
function Curve({ d, colour, width }: { d: string; colour: string; width: number }) { const pathLength = useStage(0, 0.85), opacity = useTransform(pathLength, (v) => (v > 0.005 ? 1 : 0)); return <motion.path d={d} fill="none" stroke={colour} strokeWidth={width} strokeLinejoin="round" strokeLinecap="round" style={{ pathLength, opacity }} />; }
export function Trade({ t }: { t: TradeOff }) {
  const [at, w, h] = useSize(), [on, setOn] = useState<number | null>(null), L = 46, R = w < 560 ? 12 : 236, T = 16, B = 58, x = (v: number) => L + v * (w - L - R), y = (v: number) => T + (1 - Math.min(v, TOP) / TOP) * (h - T - B), dot = useStage(0.85, 1), r = useTransform(dot, (v) => 10 * out(v));
  const near = (P: number[][], v: number) => (v < P[0]![0]! - 0.01 || v > P.at(-1)![0]! + 0.01 ? null : P.reduce((a, b) => (Math.abs(b[0]! - v) < Math.abs(a[0]! - v) ? b : a)));
  const over = on === null ? [] : t.curves.map((c) => [c, near(c.points, on)] as const).filter(([, p]) => p);
  return (
    <div ref={at} className="relative h-[clamp(300px,64svh,620px)] max-[900px]:h-[clamp(300px,48svh,480px)]"><svg width={w} height={h} role="img" aria-label={`Share accepted against share wrong. The rule Milaan uses accepts ${pc(t.chosen.share)} with ${pc(t.chosen.error, 2)} wrong.`} className="absolute inset-0 block overflow-visible text-[16px]" onPointerMove={(e) => { const v = (e.clientX - e.currentTarget.getBoundingClientRect().left - L) / (w - L - R); setOn(v < 0 || v > 1.02 ? null : Math.min(1, v)); }} onPointerLeave={() => setOn(null)}>
      <rect width={w} height={h} fill="transparent" />{[0, 0.01, 0.02, 0.03].map((v) => <g key={v}><line x1={L} x2={w - R} y1={y(v)} y2={y(v)} stroke="#cfcfcf" /><text x={L - 10} y={y(v) + 5} textAnchor="end" className="num">{pc(v, 0)}</text></g>)}
      {[0, 0.25, 0.5, 0.75, 1].map((v) => <text key={v} x={x(v)} y={h - B + 24} textAnchor="middle" className="num">{pc(v, 0)}</text>)}<text x={x(0.5)} y={h - 6} textAnchor="middle">Accepted without a person</text>
      <line x1={L} x2={w - R} y1={y(t.promise)} y2={y(t.promise)} stroke={BAD} strokeWidth="2" strokeDasharray="6 6" />
      {on !== null && <line x1={x(on)} x2={x(on)} y1={T} y2={h - B} stroke="#8d8d8d" />}
      {t.curves.map((c) => <Curve key={c.id} colour={LINE[c.id]![0]} width={LINE[c.id]![1]} d={c.points.map(([a, b], k) => `${k ? "L" : "M"}${x(a!).toFixed(1)} ${y(b!).toFixed(1)}`).join("")} />)}
      {R > 100 && t.curves.map((c) => { const e = c.points.at(-1)!; return <text key={c.id} x={x(Math.max(e[0]!, 0.94)) + 12} y={y(e[1]!) + LINE[c.id]![3] + 5} className={c.id === "proof" ? "font-semibold" : ""}>{LINE[c.id]![2]}</text>; })}
      <text x={L + 8} y={y(t.promise) - 9} stroke="#ececec" strokeWidth="5" strokeLinejoin="round" paintOrder="stroke">The limit we aim for: {pc(t.promise, 0)} wrong</text>
      <motion.circle cx={x(t.chosen.share)} cy={y(t.chosen.error)} r={r} fill={DEEP} stroke="#fff" strokeWidth="3" /><text x={x(t.chosen.share) - 6} y={y(t.chosen.error) - 24} textAnchor="end" className="font-semibold" stroke="#ececec" strokeWidth="7" strokeLinejoin="round" paintOrder="stroke">The rule we use</text></svg>
      {on !== null && over.length > 0 && <div className="pointer-events-none absolute top-0 z-10 w-[290px] bg-[var(--night)] px-4 py-3 text-[16px] text-white" style={x(on) + 310 > w ? { right: w - x(on) + 12 } : { left: x(on) + 12 }}><p className="mb-1 font-semibold">{pc(on, 0)} accepted, error rate:</p>{over.map(([c, p]) => <p key={c.id} className="flex justify-between gap-4"><span>{LINE[c.id]![2]}</span><span className="num font-semibold">{pc(p![1]!, 2)}</span></p>)}</div>}</div>
  );
}

/** A file is right only if all of it is right: two lines over the size of the file. */
export function Groups() {
  const [at, w, H] = useSize(), L = 52, R = 132, x = (i: number) => L + (i / 3) * (w - L - R), y = (v: number) => 26 + (1 - v / 100) * (H - 76), dots = useTransform(useStage(0.85, 1), (v) => (v < 1 ? 0 : 1));
  return (
    <div ref={at} className="h-[clamp(300px,62svh,600px)] max-[900px]:h-[clamp(300px,48svh,470px)]"><svg width={w} height={H} role="img" aria-label={`Share of files with no mistake left. First reading: ${GROUPS.plain.join(", ")} percent. Milaan: ${GROUPS.milaan.join(", ")} percent.`} className="block overflow-visible text-[16px]">
      {[0, 50, 100].map((v) => <g key={v}><line x1={L} x2={w - R} y1={y(v)} y2={y(v)} stroke="#d4d4d4" /><text x={L - 12} y={y(v) + 5} textAnchor="end" className="num">{v}%</text></g>)}{GROUPS.sizes.map((s, i) => <text key={s} x={x(i)} y={H - 12} textAnchor="middle" className="num">{w < 520 && s > 5 ? s : `${s} papers`}</text>)}
      {([["milaan", DEEP, "With Milaan", -16, 5], ["plain", GREY, "First reading", 30, 3.5]] as const).map(([k, c, name, dy, width]) => <g key={k}><Curve colour={c} width={width} d={GROUPS[k].map((v, i) => `${i ? "L" : "M"}${x(i)} ${y(v)}`).join("")} /><motion.g style={{ opacity: dots }}>{GROUPS[k].map((v, i) => <g key={i}><circle cx={x(i)} cy={y(v)} r="7" fill={c} stroke="#fff" strokeWidth="2.5" /><text x={x(i)} y={y(v) + dy} textAnchor="middle" className="num font-semibold">{Math.round(v)}%</text></g>)}</motion.g><text x={x(3) + 18} y={y(GROUPS[k][3]!) + 5} className="font-semibold">{name}</text></g>)}</svg></div>
  );
}

/** Damaged pages: how much is still read right, and how much of it Milaan dares to accept. */
export function Damaged({ of }: { of: Damage[] }) {
  const kinds = [...new Set(of.map((d) => d.name))];
  return (
    <div><Key of={[[GOOD, "Accepted, none of it wrong"], [PALE, "Read right, but left to a person"], [REST, "Wrong or not seen, and asked about"]]} className="mb-[2svh]" />
      <table className="w-full table-fixed border-separate border-spacing-x-3 border-spacing-y-[1.1svh] text-left max-[900px]:border-spacing-x-1.5"><thead><tr className="text-[16px]"><th scope="col" className="w-[27%] max-[900px]:w-[38%]"><span className="sr-only">Damage</span></th>{["Light", "Strong", "Severe"].map((w) => <th key={w} scope="col" className="font-medium">{w}</th>)}</tr></thead>
        <tbody>{kinds.map((k) => <tr key={k}><th scope="row" className="pr-3 text-[17px]/[1.2] font-semibold tracking-[-0.02em] max-[900px]:text-[16px]/[1.15]">{k}</th>{[1, 2, 3].map((l) => { const d = of.find((x) => x.name === k && x.level === l); return <td key={l}>{d && <div className="relative h-[clamp(28px,6.6svh,64px)] max-[900px]:h-[40px]" style={{ background: REST }} title={`${k}: ${Math.round(d.right * 100)}% read right, ${Math.round(d.accepted * 100)}% accepted, ${d.wrong} wrong`}><Bar part={d.right} colour={PALE} /><Bar part={d.accepted} colour={GOOD} /><Full className="num absolute inset-y-0 left-2.5 flex items-center text-[16px] font-semibold">{Math.round(d.accepted * 100)}%</Full></div>}</td>; })}</tr>)}</tbody></table></div>
  );
}

/** The same pictures before and after tuning. A line that runs to the left is a loss, and is shown as one. */
function Shift({ of: t }: { of: (typeof TUNED)[number] }) {
  const from = 60, part = (v: number) => ((v - from) / (100 - from)) * 100, go = useStage(0, 1), end = useTransform(go, (v) => `${part(t.plain + (t.tuned - t.plain) * out(v))}%`), left = useTransform(go, (v) => `${part(Math.min(t.plain, t.plain + (t.tuned - t.plain) * out(v)))}%`), width = useTransform(go, (v) => `${(Math.abs(t.tuned - t.plain) / (100 - from)) * 100 * out(v)}%`), up = t.tuned >= t.plain;
  return <li className="grid grid-cols-[minmax(0,14em)_minmax(0,1fr)_7.4em] items-center gap-x-5 max-[900px]:grid-cols-[1fr_auto] max-[900px]:gap-y-1.5"><span className="font-medium">{t.name}</span>
    <span className="relative block h-[clamp(26px,4.6svh,42px)] bg-black/6 max-[900px]:col-span-2 max-[900px]:row-start-2 max-[900px]:h-[22px]" title={`${t.name}: ${t.plain}% before, ${t.tuned}% after`}><motion.i className="absolute top-1/2 h-1.5 -translate-y-1/2" style={{ left, width, background: up ? DEEP : BAD }} /><i className="absolute top-1/2 size-4 -translate-1/2 rounded-full" style={{ left: `${part(t.plain)}%`, background: "#6f6f6f" }} /><motion.i className="absolute top-1/2 size-5 -translate-1/2 rounded-full" style={{ left: end, background: up ? DEEP : BAD }} /></span>
    <Full className="num text-right font-semibold whitespace-nowrap">{t.plain.toFixed(1)} to {t.tuned.toFixed(1)}</Full></li>;
}
export const Tuned = () => <div><Key of={[["#6f6f6f", "Patram 1.5 as released"], [DEEP, "Fine-tuned by us, better"], [BAD, "Fine-tuned by us, worse"]]} className="mb-[3.4svh]" /><ul className="flex flex-col gap-[1.9svh]">{TUNED.map((t) => <Shift key={t.name} of={t} />)}</ul><p className="mt-4 text-[16px]">Percent read correctly. The scale starts at 60.</p></div>;

/** Four runs, each planned from the mistakes of the one before. */
function Run({ of: r, i }: { of: (typeof RUNS)[number]; i: number }) {
  const go = useStage(0, 1), scaleY = useTransform(go, out);
  return <li className="flex min-w-0 flex-col max-[900px]:grid max-[900px]:grid-cols-[4.2em_1fr] max-[900px]:gap-x-4"><div className="relative h-[42svh] bg-black/5 max-[900px]:h-[76px]"><motion.i aria-hidden="true" className="absolute inset-x-0 bottom-0 origin-bottom" style={{ height: `${r.right}%`, scaleY, background: i ? (i === RUNS.length - 1 ? DEEP : "#5fa583") : "#8fb09c" }} /><Full className={cn("num absolute inset-x-0 bottom-3 text-center text-[clamp(24px,2.3vw,38px)] font-semibold tracking-[-0.045em] max-[900px]:text-[24px]", i === RUNS.length - 1 && "text-white")}>{Math.round(r.right)}</Full></div>
    <div className="mt-3 max-[900px]:mt-0 max-[900px]:self-center"><p className="text-[19px]/[1.2] font-semibold tracking-[-0.025em]">{r.name}</p><p className="mt-1.5 text-[16px]/[1.35]">{r.note}</p></div></li>;
}
export const Runs = () => <div><p className="mb-4 font-medium">Correct handwritten quantities, out of 100</p><ol className="grid grid-cols-5 gap-3 max-[900px]:grid-cols-1">{RUNS.map((r, i) => <Run key={r.name} of={r} i={i} />)}</ol></div>;

/** 284 public questions: the right page first, and among the first five where that was counted. */
function Found({ of }: { of: { name: string; first: number; five?: number }[] }) {
  return <div><Key of={[[DEEP, "Right page first"], ["#e5b429", "In the top five"]]} className="mb-[2.2svh]" /><ul className="flex flex-col gap-[1.8svh]">{of.map((b) => <li key={b.name} className="grid grid-cols-[minmax(0,15em)_minmax(0,1fr)] items-center gap-x-5 max-[900px]:grid-cols-1 max-[900px]:gap-y-1"><p className="text-[17px]/[1.2] font-medium">{b.name}</p><div className="relative mr-14 h-[clamp(26px,6.2svh,60px)] bg-black/6 max-[900px]:h-[38px]" title={`${b.name}: ${b.first}% first${b.five ? `, ${b.five}% among five` : ""}`}>{b.five && <Bar part={b.five / 100} colour="#e5b429" />}<Bar part={b.first / 100} colour={DEEP} /><Full className="num absolute inset-y-0 left-3 flex items-center font-semibold text-white">{b.first}</Full>{b.five && <Full className="num absolute inset-y-0 flex items-center pl-2.5 font-semibold" style={{ left: `${b.five}%` }}>{b.five}</Full>}</div></li>)}</ul></div>;
}
export const Big = () => <Found of={BIG} />;
export const Forms = () => <Found of={FORMS} />;

/** Three limits, and the number before and after. */
export const Ways = () => <ul className="flex flex-col gap-[clamp(28px,7svh,72px)] max-[900px]:gap-8">{WAYS.map((w) => <li key={w.limit} className="grid grid-cols-12 items-start gap-x-6 gap-y-3"><div className="col-span-6 max-[900px]:col-span-12"><h4 className="text-[clamp(21px,1.7vw,28px)]/[1.15] font-semibold tracking-[-0.035em]">{w.limit}</h4><p className="mt-1.5 max-w-[32em]">{w.how}</p></div>
  <Move when={ALL} fade={false} y={36} className="col-span-6 max-[900px]:col-span-12"><p className="num flex flex-wrap items-baseline gap-x-4 text-[clamp(36px,3.7vw,62px)]/[1] font-semibold tracking-[-0.05em]"><span className="text-[#6b6b6b]">{w.from}</span><span className="text-[0.5em] font-medium tracking-normal">becomes</span><span>{w.to}</span></p><p className="mt-1.5 max-w-[26em]">{w.what}</p></Move></li>)}</ul>;

/** Every language three times: a printed page read, a passage found, a question asked in the running product. */
function Pair({ a, b }: { a: number; b: number }) { const go = useStage(0, 1), la = useTransform(go, (v) => `${a * out(v)}%`), lb = useTransform(go, (v) => `${b * out(v)}%`), left = useTransform(go, (v) => `${Math.min(a, b) * out(v)}%`), width = useTransform(go, (v) => `${Math.abs(a - b) * out(v)}%`); return <><motion.i className="absolute top-1/2 h-1 -translate-y-1/2 bg-[#b4b4b4]" style={{ left, width }} /><motion.i className="absolute top-1/2 size-4 -translate-1/2 rounded-full" style={{ left: la, background: GREY }} /><motion.i className="absolute top-1/2 size-4 -translate-1/2 rounded-full" style={{ left: lb, background: GOOD }} /></>; }
export function Languages() {
  const tall = "relative h-[clamp(20px,4.1svh,40px)] max-[900px]:h-[28px]";
  return (
    <table className="tongues w-full border-separate border-spacing-y-[0.7svh] text-left"><thead><tr className="align-bottom text-[16px]/[1.3]"><th scope="col" className="w-[15%] font-medium">Language</th><th scope="col" className="w-[29%] pr-8 font-medium max-[900px]:pr-3">Printed text accuracy</th><th scope="col" className="w-[37%] pr-8 font-medium max-[900px]:pr-3">Right passage first: <span className="whitespace-nowrap"><i className="mr-1.5 inline-block size-3 rounded-full" style={{ background: GREY }} />NVIDIA,</span> <span className="whitespace-nowrap"><i className="mr-1.5 inline-block size-3 rounded-full" style={{ background: GOOD }} />BharatGen</span></th><th scope="col" className="font-medium">Of 12 asked</th></tr></thead>
      <tbody>{TONGUES.map((t) => <tr key={t.name}><th scope="row" className="pr-3 text-[17px]/[1] font-semibold tracking-[-0.02em] max-[900px]:text-[16px]">{t.name}</th>
        <td className="pr-8 max-[900px]:pr-3"><div className={cn(tall, "bg-black/6")}><Bar part={t.print / 100} colour={DEEP} /><Full className={cn("num absolute inset-y-0 flex items-center pl-2.5 text-[16px] font-semibold", t.print >= 50 && "left-0 text-white")} style={t.print < 50 ? { left: `${t.print}%` } : undefined}>{Math.round(t.print)}%</Full></div></td>
        <td className="pr-8 max-[900px]:pr-3"><div className={cn(tall, "bg-black/6")} title={`${t.name}: Nemotron ${t.nemotron}%, Param2 ${t.param2}%`}><Pair a={t.nemotron} b={t.param2} /></div></td>
        <td className="num text-[17px]/[1] font-semibold">{t.asked}</td></tr>)}</tbody></table>
  );
}

export const Speed = () => <ul className="flex flex-col gap-[clamp(28px,5svh,52px)]">{SPEED.map((s) => <li key={s.name}><div className="mb-2 flex flex-wrap items-baseline justify-between gap-x-6"><p className="text-[21px]/[1.2] font-semibold tracking-[-0.025em]">{s.name}</p><p className="num font-semibold">Rs {n0(s.rupees)} for 1,000 pages</p></div><div className="relative h-[clamp(40px,9svh,88px)] bg-white/12 max-[900px]:h-[60px]"><Bar part={s.pages / 8} colour="#bdeccb" /><Full className={cn("num absolute inset-y-0 flex items-center font-semibold", s.pages > 3 && "left-4 text-[#0b3a2a]")} style={s.pages > 3 ? undefined : { left: `calc(${(s.pages / 8) * 100}% + 14px)` }}>{s.pages} pages a minute</Full></div><p className="mt-1.5 text-[16px] opacity-85">{s.what}</p></li>)}</ul>;

export const Title = ({ children, sub }: { children: ReactNode; sub?: ReactNode }) => <div><h3 className="text-[clamp(30px,min(3.3vw,5.8svh),58px)]/[1.02] font-semibold tracking-[-0.045em] text-balance">{children}</h3>{sub && <p className="mt-4 max-w-[40em]">{sub}</p>}</div>;
