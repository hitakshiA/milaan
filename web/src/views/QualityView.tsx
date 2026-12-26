import { Fragment, useEffect, useRef, useState, type PointerEvent, type ReactNode } from "react";
import type { Damage, Quality, TradeOff, Unseen } from "../types";
import { cn } from "../kit/cn";
import CountUp from "../kit/react-bits/count-up";
import { api } from "../lib/api";
import { clock } from "../lib/format";
import { useLoad } from "../lib/store";
import { Failed, finger, Loading, useNarrow } from "../ui/bits";
import { CaretDown } from "../ui/icons";
import { Head } from "../ui/Shell";
import { TESTS } from "./welcome/facts";

const pc = (x: number, n = 1) => `${(x * 100).toFixed(n)}%`, many = (n: number) => n.toLocaleString("en-IN");
const Title = ({ children, sub }: { children: ReactNode; sub?: ReactNode }) => <header className="mb-6"><h2 className="text-[17px]/[24px] font-semibold tracking-[-0.014em]">{children}</h2>{sub && <p className="mt-1 max-w-[620px] text-[14px]/[21px] text-ink-2">{sub}</p>}</header>;

/** How far reading goes, how often that is wrong, and what was measured to know it. */
export function QualityView() {
  const load = useLoad("quality", api.quality), rel = useLoad("release", api.release), q = load.data;
  if (load.error && !q) return <Failed load={load} what="The test results" />;
  if (!q) return <Loading what="test results" />;
  return (
    <>
      <Head title="How accurate it is" note="Milaan accepts a number when a sum, a second paper or a person confirms it. A typed number is also accepted when several readings of it agree, but no money rests on that. Milaan asks a person about the rest. What matters is how many of the accepted numbers were wrong." />
      <div className="flex max-w-[1240px] flex-col gap-16 px-7 pb-20 narrow:gap-12 narrow:px-4 narrow:pb-12">
        <Fresh sets={q.blind} />
        <Real q={q} />
        <Trade t={q.trade} />
        <div className="grid grid-cols-2 gap-x-14 gap-y-16 max-[1120px]:grid-cols-1"><Damaged rows={q.damage} figures={q.damage_figures} /><Languages q={q} /></div>
        <Measures q={q} />
        {rel.data ? <Running of={rel.data} /> : rel.error && <Failed load={rel} what="The release" />}
      </div>
    </>
  );
}

/* ---- the trade-off: more accepted without a person against more of it wrong */

const TOP = 0.035, L = 46, T = 14, B = 40, H = 372;
const LINE: Record<string, [string, number]> = { look: ["var(--line-3)", 2], agree: ["var(--ink-3)", 2], proof: ["var(--tie-line)", 2.75] };

export function Trade({ t }: { t: TradeOff }) {
  const narrow = useNarrow(), box = useRef<HTMLDivElement>(null), [w, setW] = useState(820), [at, setAt] = useState<number | null>(null), slim = w < 640, R = slim ? 14 : narrow ? 200 : 176;      // a slim chart has the names of its lines below it
  useEffect(() => { const o = new ResizeObserver(([e]) => setW(Math.round(e!.contentRect.width))); if (box.current) o.observe(box.current); return () => o.disconnect(); }, []);
  const x = (v: number) => L + v * (w - L - R), y = (v: number) => T + (1 - Math.min(v, TOP) / TOP) * (H - T - B), path = (P: number[][]) => P.map(([a, b], i) => `${i ? "L" : "M"}${x(a!).toFixed(1)} ${y(b!).toFixed(1)}`).join("");
  const value = (P: number[][], v: number) => (v < P[0]![0]! - 0.004 || v > P.at(-1)![0]! + 0.004 ? null : P.reduce((a, b) => (Math.abs(b[0]! - v) < Math.abs(a[0]! - v) ? b : a)));
  // A finger that is lifted leaves the numbers standing.
  const see = (e: PointerEvent) => { const v = (e.clientX - e.currentTarget.getBoundingClientRect().left - L) / (w - L - R); setAt(v < 0 || v > 1.02 ? null : Math.min(1, v)); };
  const over = at === null ? [] : t.curves.map((c) => [c, value(c.points, at)] as const).filter(([, p]) => p), left = at !== null && x(at) + 252 > w - R;
  return (
    <section aria-label="What is accepted, and how much of it is wrong">
      <Title sub={`The same question on ${t.papers} public shop receipts it had never seen, ${many(t.figures)} numbers. Further right means less work for people. Lower means fewer mistakes. We set the threshold on ${many(t.practice)} other receipts so that at most ${pc(t.promise, 0)} would be wrong, and then measured once.`}>More numbers accepted, or fewer mistakes?</Title>
      <div className="grid grid-cols-[minmax(0,1fr)_236px] items-start gap-12 max-[1120px]:grid-cols-1">
        <div ref={box} className="relative select-none">
          <svg width={w} height={H} role="img" aria-label={`Share accepted against share wrong. Proof with agreeing readings accepts ${pc(t.chosen.share)} with ${pc(t.chosen.error, 2)} wrong.`} className="block touch-pan-y overflow-visible text-[12.5px]" onPointerDown={see} onPointerMove={see} onPointerLeave={(e) => { if (e.pointerType === "mouse") setAt(null); }}>
            <rect width={w} height={H} fill="transparent" />
            {[0, 0.01, 0.02, 0.03].map((v) => <g key={v}><line x1={L} x2={w - R} y1={y(v)} y2={y(v)} stroke="var(--line)" /><text x={L - 10} y={y(v) + 4} textAnchor="end" className="num fill-ink-3">{pc(v, 0)}</text></g>)}
            {[0, 0.25, 0.5, 0.75, 1].map((v) => <text key={v} x={x(v)} y={H - B + 20} textAnchor="middle" className="num fill-ink-3">{pc(v, 0)}</text>)}
            <text x={x(0.5)} y={H - 1} textAnchor="middle" className="fill-ink-2">Accepted without a person</text>
            <line x1={L} x2={w - R} y1={y(t.promise)} y2={y(t.promise)} stroke="var(--hold-line)" strokeWidth="1.25" strokeDasharray="4 5" /><text x={L + 8} y={y(t.promise) - 8} className="fill-ink-2">The limit we set, {pc(t.promise, 0)} wrong</text>
            {at !== null && <line x1={x(at)} x2={x(at)} y1={T} y2={H - B} stroke="var(--line-2)" />}
            {t.curves.map((c) => <path key={c.id} d={path(c.points)} fill="none" stroke={LINE[c.id]![0]} strokeWidth={LINE[c.id]![1]} strokeLinejoin="round" strokeLinecap="round" />)}
            {!slim && t.curves.map((c) => { const e = c.points.at(-1)!, dy = { look: -2, agree: -8, proof: 14 }[c.id] ?? 0; return <text key={c.id} x={x(Math.max(e[0]!, 0.94)) + 12} y={y(e[1]!) + dy + 4} className={c.id === "proof" ? "fill-ink font-semibold" : "fill-ink-2"}>{c.name}</text>; })}
            <circle cx={x(t.proof.share)} cy={y(t.proof.error)} r="5" fill="var(--panel)" stroke="var(--tie-line)" strokeWidth="2.5" />{!slim && <text x={x(t.proof.share)} y={y(t.proof.error) - 14} textAnchor="middle" className="halo fill-ink-2">Proof alone</text>}
            <circle cx={x(t.chosen.share)} cy={y(t.chosen.error)} r="7" fill="var(--tie-line)" stroke="var(--panel)" strokeWidth="2.5" />{!slim && <text x={x(t.chosen.share) + 13} y={y(t.chosen.error) + 17} className="halo fill-ink font-semibold">The threshold we use</text>}
            {over.map(([c, p]) => <circle key={c.id} cx={x(p![0]!)} cy={y(p![1]!)} r="4" fill={LINE[c.id]![0]} stroke="var(--panel)" strokeWidth="2" />)}
          </svg>
          {at !== null && over.length > 0 && <div className="pointer-events-none absolute top-3 z-10 w-[236px] rounded-[12px] bg-raised px-3.5 py-3 text-[13px] shadow-float" style={slim ? { right: R } : left ? { right: w - x(at) + 12 } : { left: x(at) + 12 }}><p className="mb-1.5 font-medium">{pc(at, 0)} accepted</p>{over.map(([c, p]) => <p key={c.id} className="flex items-center gap-2 py-0.5 text-ink-2"><i className="h-0.5 w-3 rounded-full" style={{ background: LINE[c.id]![0] }} />{c.name}<span className="num ml-auto font-medium text-ink">{pc(p![1]!, 2)}</span></p>)}</div>}
          {slim && <ul className="mt-4 flex flex-col gap-1.5 text-[14px] text-ink-2">{t.curves.map((c) => <li key={c.id} className={cn("flex items-center gap-2.5", c.id === "proof" && "font-semibold text-ink")}><i className="h-[3px] w-5 rounded-full" style={{ background: LINE[c.id]![0] }} aria-hidden="true" />{c.name}</li>)}
            <li className="flex items-center gap-2.5"><i className="mx-1 size-3 rounded-full border-[2.5px] border-tie-line" aria-hidden="true" />Proof alone</li><li className="flex items-center gap-2.5 font-semibold text-ink"><i className="mx-[3px] size-3.5 rounded-full bg-tie-line" aria-hidden="true" />The threshold we use</li></ul>}
        </div>
        <dl className="flex flex-col gap-7 max-[1120px]:flex-row max-[1120px]:flex-wrap max-[1120px]:gap-x-14">
          <Big value={<CountUp to={+(t.chosen.share * 100).toFixed(1)} decimals={1} suffix="%" duration={1.1} />} text="accepted without a person" />
          <Big value={pc(t.chosen.error, 2)} text={`of those wrong, ${t.chosen.wrong} of ${many(t.chosen.accepted)}`} />
          <Big value={pc(t.proof.share)} text={`accepted on proof alone, ${t.proof.wrong} wrong`} />
        </dl>
      </div>
      <Table head={["", "Accepted", "Wrong among them"]} rows={t.curves.flatMap((c) => [0.25, 0.5, 0.75, 0.9].map((v) => value(c.points, v)).filter((p): p is number[] => !!p).map((p) => [c.name, pc(p[0]!), pc(p[1]!, 2)]))} />
    </section>
  );
}
const Big = ({ value, text }: { value: ReactNode; text: string }) => <div className="flex flex-col-reverse"><dt className="text-[14px] text-ink-2">{text}</dt><dd className="num text-[34px]/[42px] font-semibold tracking-[-0.03em]">{value}</dd></div>;
const Table = ({ head, rows }: { head: string[]; rows: string[][] }) => (
  <details className="group mt-3 text-[14px]"><summary className="-mx-2 inline-flex list-none items-center gap-1.5 rounded-lg px-2 py-1 font-medium text-ink-2 hover:bg-hover hover:text-ink touch:min-h-11">As a table<CaretDown size={14} className="transition-transform group-open:rotate-180" /></summary>
    <table className="mt-2 border-separate border-spacing-0"><thead><tr>{head.map((h, i) => <th key={i} className={cn("pr-10 pb-2 font-medium text-ink-3 narrow:pr-5", i ? "text-right" : "text-left")}>{h || <span className="sr-only">Way</span>}</th>)}</tr></thead><tbody>{rows.map((r, i) => <tr key={i}>{r.map((v, n) => <td key={n} className={cn("border-t border-line py-2 pr-10 narrow:pr-5", n && "num text-right")}>{v}</td>)}</tr>)}</tbody></table></details>
);

/* ---- bills nobody had looked at */

const Bar = ({ accepted, right, figures }: { accepted: number; right: number; figures: number }) => (
  <span className="flex h-2.5 gap-0.5" role="img" aria-label={`${accepted} accepted, ${figures - accepted} for a person, of ${figures}`}><i className="rounded-l-[2px] rounded-r-[4px] bg-tie-line" style={{ flexGrow: accepted }} />{right > accepted && <i className="rounded-[2px] bg-wait-line" style={{ flexGrow: right - accepted }} />}{figures > right && <i className="rounded-r-[4px] bg-line-2" style={{ flexGrow: figures - right }} />}</span>
);
function Fresh({ sets }: { sets: Unseen[] }) {
  const last = sets.at(-1); if (!last) return null;
  return (
    <section data-tour="trade" aria-label="Bills nobody had seen">
      <Title sub={`${sets.reduce((n, s) => n + s.bills, 0)} running bills of the city of Bengaluru, from scans to pencil notes. We froze the code, an AI model transcribed one page of each paper as the answer key, and Milaan was scored once. Expect results like these on a new office's papers.`}>Bills nobody had seen</Title>
      <dl className="mb-6 flex gap-12 max-md:flex-col max-md:gap-4"><Big value={pc(last.right / last.figures)} text="read right in the latest test" /><Big value={pc(last.accepted / last.figures)} text="accepted without asking anybody" /><Big value={<span className={last.wrong ? "text-hold" : "text-tie"}>{last.wrong}</span>} text={`wrong in ${many(last.all_accepted)} accepted on these pages`} /></dl>
      <ul className="flex flex-col">{sets.map((s) => (
        <li key={s.name} className="grid grid-cols-[236px_minmax(0,1fr)_212px] items-center gap-4 border-t narrow:grid-cols-1 narrow:gap-1.5 border-line py-3 text-[14px]"><span>{s.name}<span className="block text-[13.5px] text-ink-3">{s.bills} bills, {many(s.figures)} numbers typed</span></span><Bar {...s} /><span className="num text-right text-[13.5px] text-ink-2 narrow:text-left">{s.wrong} wrong in {many(s.all_accepted)} accepted</span></li>))}</ul>
      <ul className="mt-4 flex flex-wrap gap-x-6 gap-y-2 text-[13.5px] text-ink-2"><Legend tone="bg-tie-line">Accepted</Legend><Legend tone="bg-wait-line">Read right, still asked</Legend><Legend tone="bg-line-2">Asked or not seen</Legend></ul>
    </section>
  );
}

/* ---- a real file */

function Real({ q }: { q: Quality }) {
  const all = q.real.reduce((a, p) => ({ figures: a.figures + p.figures, accepted: a.accepted + p.accepted, wrong: a.wrong + p.wrong, right: a.right + p.right }), { figures: 0, accepted: 0, wrong: 0, right: 0 });
  return (
    <section aria-label="The sample bill">
      <Title sub={`${q.real_file.name}, ${q.real_file.pages} pages, most of them handwritten. All ${many(all.figures)} numbers were transcribed again from the images and compared with what Milaan read.`}>The sample bill</Title>
      <dl className="mb-6 flex gap-12 max-md:flex-col max-md:gap-4"><Big value={pc(all.right / all.figures)} text="read right" /><Big value={pc(all.accepted / all.figures)} text="accepted without asking anybody" /><Big value={<span className={all.wrong ? "text-hold" : "text-tie"}>{all.wrong}</span>} text="accepted, but wrong" /></dl>
      <p className="mb-6 max-w-[620px] text-[14px]/[21px] text-ink-2">Milaan also accepted {many(TESTS[0].all - TESTS[0].accepted)} numbers on these pages that the answer key does not hold, such as item numbers. Of all {many(TESTS[0].all)} accepted numbers, {TESTS[0].wrong} are wrong or stand under a wrong heading.</p>
      <ul className="flex flex-col">{q.real.map((p) => (
        <li key={p.name} className="grid grid-cols-[132px_minmax(0,1fr)_140px] items-center gap-4 border-t narrow:grid-cols-[minmax(0,1fr)_auto] narrow:gap-x-4 narrow:gap-y-1.5 narrow:[&>:nth-child(2)]:order-last narrow:[&>:nth-child(2)]:col-span-2 border-line py-3"><span className="text-[14px]">{p.name}</span>
          <Bar {...p} />
          <span className="num text-right text-[13.5px] text-ink-2">{p.accepted} of {p.figures} accepted</span></li>))}</ul>
      <ul className="mt-4 flex flex-wrap gap-x-6 gap-y-2 text-[13.5px] text-ink-2"><Legend tone="bg-tie-line">Accepted</Legend><Legend tone="bg-wait-line">Read right, still asked</Legend><Legend tone="bg-line-2">Asked or not seen</Legend></ul>
    </section>
  );
}
const Legend = ({ tone, children }: { tone: string; children: ReactNode }) => <li className="flex items-center gap-2"><i className={cn("size-2.5 rounded-[3px]", tone)} aria-hidden="true" />{children}</li>;

/* ---- our own stress test */

function Damaged({ rows, figures }: { rows: Damage[]; figures: number }) {
  const kinds = [...new Set(rows.map((r) => r.name))], wrong = rows.reduce((n, r) => n + r.wrong, 0);
  return (
    <section aria-label="Pages damaged on purpose">
      <Title sub={`12 handwritten pages, damaged in ${kinds.length} ways at three strengths. ${figures} figures each time, so every wrong one shows.`}>Pages damaged on purpose</Title>
      <dl className="mb-6"><Big value={<span className={wrong ? "text-hold" : "text-tie"}>{wrong}</span>} text={`accepted and wrong, in ${rows.length} tests`} /></dl>
      <div className="grid grid-cols-[minmax(150px,1.3fr)_repeat(3,minmax(0,1fr))] items-center gap-x-4 text-[14px] narrow:grid-cols-[minmax(0,1.7fr)_repeat(3,minmax(0,1fr))] narrow:gap-x-3">
        <span className="pb-2 text-[13px] text-ink-3">Accepted</span>{["Light", "Medium", "Heavy"].map((h) => <span key={h} className="pb-2 text-[13px] text-ink-3">{h}</span>)}
        {kinds.map((k) => <Fragment key={k}><span className="border-t border-line py-2.5 narrow:flex narrow:items-center narrow:self-stretch">{k}</span>{[1, 2, 3].map((n) => { const r = rows.find((d) => d.name === k && d.level === n)!; return (
          <span key={n} className="flex items-center gap-2.5 self-stretch border-t border-line py-2.5 narrow:flex-col-reverse narrow:items-stretch narrow:justify-center narrow:gap-1" title={`${pc(r.right)} read right, ${pc(r.accepted)} accepted, ${r.wrong} accepted wrong`}><span className="relative h-2.5 flex-1 overflow-hidden rounded-[3px] bg-hover narrow:flex-none"><i className="absolute inset-y-0 left-0 rounded-r-[3px] bg-tie-soft" style={{ width: pc(r.right) }} /><i className="absolute inset-y-0 left-0 rounded-r-[3px] bg-tie-line" style={{ width: pc(r.accepted) }} /></span><span className="num w-8 text-right text-[13.5px] text-ink-2 narrow:w-auto narrow:text-left">{pc(r.accepted, 0)}</span></span>); })}</Fragment>)}
      </div>
      <ul className="mt-4 flex flex-wrap gap-x-6 gap-y-2 text-[13.5px] text-ink-2"><Legend tone="bg-tie-line">Accepted</Legend><Legend tone="bg-tie-soft">Read right, left for a person</Legend></ul>
      {finger() && <Table head={["", "Read right", "Accepted", "Wrong"]} rows={kinds.flatMap((k) => ["light", "medium", "heavy"].map((h, i) => { const r = rows.find((d) => d.name === k && d.level === i + 1)!; return [`${k}, ${h}`, pc(r.right), pc(r.accepted), String(r.wrong)]; }))} />}
    </section>
  );
}

/* ---- languages, search, speed */

function Languages({ q }: { q: Quality }) {
  const x = (v: number) => `${((v - 50) / 50) * 100}%`;
  return !q.languages.length ? null : (
    <section aria-label="Languages"><Title sub="Words read right on public pages, before and after tuning. The scale starts at 50%.">Languages</Title>
      <ul className="flex flex-col">{q.languages.map((l) => (
        <li key={l.name} className="grid grid-cols-[150px_minmax(0,1fr)_120px] items-center gap-4 border-t border-line py-3 narrow:grid-cols-[104px_minmax(0,1fr)_96px] narrow:gap-3"><span className="text-[14px]">{l.name}</span>
          <span className="relative h-4" aria-hidden="true"><i className="absolute top-1/2 right-0 left-0 h-px bg-line" /><i className="absolute top-1/2 h-0.5 -translate-y-1/2 rounded-full bg-line-2" style={{ left: x(Math.min(l.plain, l.tuned)), width: `${Math.abs(l.tuned - l.plain) * 2}%` }} /><i className="absolute top-1/2 size-2.5 -translate-1/2 rounded-full border-2 border-ink-3 bg-panel" style={{ left: x(l.plain) }} /><i className="absolute top-1/2 size-2.5 -translate-1/2 rounded-full bg-tie-line" style={{ left: x(l.tuned) }} /></span>
          <span className="num text-right text-[13.5px] text-ink-2">{l.plain.toFixed(1)} to <b className="font-semibold text-ink">{l.tuned.toFixed(1)}</b></span></li>))}</ul>
      <ul className="mt-4 flex gap-6 text-[13.5px] text-ink-2"><li className="flex items-center gap-2"><i className="size-2.5 rounded-full border-2 border-ink-3" aria-hidden="true" />Patram 1.5</li><li className="flex items-center gap-2"><i className="size-2.5 rounded-full bg-tie-line" aria-hidden="true" />Tuned</li></ul>
    </section>
  );
}
function Measures({ q }: { q: Quality }) {
  return (
    <div className="grid grid-cols-2 gap-x-14 gap-y-14 max-[1120px]:grid-cols-1">{([["Finding answers in the papers", q.search], ["Speed and cost", q.speed]] as const).map(([name, L]) => !!L.length && (
      <section key={name} aria-label={name}><Title>{name}</Title><dl>{L.map((m) => <div key={m.text} className="grid grid-cols-[110px_minmax(0,1fr)] items-baseline gap-4 border-t border-line py-3"><dd className="num text-[19px] font-semibold tracking-[-0.02em]">{m.value}</dd><dt className="order-last text-[14px]">{m.text}{m.note && <span className="mt-0.5 block text-[13.5px] text-ink-3">{m.note}</span>}</dt></div>)}</dl></section>))}</div>
  );
}

/* ---- what is running */

const words = (k: string) => ({ sha256: "Fingerprint", bytes: "Size in bytes" })[k] ?? (k.charAt(0).toUpperCase() + k.slice(1)).replace(/_/g, " ");
const isMap = (v: unknown): v is Record<string, unknown> => !!v && typeof v === "object" && !Array.isArray(v);
/** Engine data can be any plain shape, so it is written out as it is. A long hash is cut, the full one is in its title. */
function Plain({ v }: { v: unknown }): ReactNode {
  if (v === null || v === undefined || v === "") return <span className="text-ink-3">not given</span>;
  if (Array.isArray(v)) return v.map((x) => (isMap(x) ? Object.values(x).join(", ") : String(x))).join(", ");
  if (isMap(v)) return <dl className="flex flex-col gap-1">{Object.entries(v).map(([k, x]) => <div key={k} className="grid grid-cols-[180px_minmax(0,1fr)] gap-4 narrow:grid-cols-1 narrow:gap-0"><dt className="text-ink-3">{words(k)}</dt><dd><Plain v={x} /></dd></div>)}</dl>;
  const s = String(v);
  return /^[0-9a-f]{24,}$/.test(s) ? <span className="num" title={s}>{finger() ? <span className="break-all whitespace-normal">{s}</span> : s.slice(0, 12)}</span> : <span className="break-words">{s}</span>;
}
function Running({ of: r }: { of: NonNullable<Awaited<ReturnType<typeof api.release>>> }) {
  return (
    <section aria-label="What is running" id="release"><Title sub={r.numbered ? `Release ${r.number}${r.made_at ? `, made on ${clock(r.made_at)}` : ""}. Every reading and decision keeps the number of the release it came from.` : "Not a numbered release. This code is still being worked on, so the results above may not fit it."}>What is running</Title>
      <details className="group text-[14px]"><summary className="-mx-2 mb-3 inline-flex list-none items-center gap-1.5 rounded-lg px-2 py-1 font-medium text-ink-2 hover:bg-hover hover:text-ink touch:min-h-11">The exact version of every part<CaretDown size={14} className="transition-transform group-open:rotate-180" /></summary>
      <dl>{[...Object.entries(r.parts ?? {}), ["Mark of all parts together", r.hash] as const].map(([k, v]) => <div key={k} className="grid grid-cols-[230px_minmax(0,1fr)] gap-8 border-t border-line py-3.5 text-[14px] narrow:grid-cols-1 narrow:gap-1"><dt className="font-medium">{words(k)}</dt><dd className="text-ink-2"><Plain v={v} /></dd></div>)}</dl></details></section>
  );
}
