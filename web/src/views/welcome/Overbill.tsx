import { useRef, useState, type ReactNode } from "react";
import { animate, AnimatePresence, motion, useMotionValue, useMotionValueEvent, useTransform, type MotionValue } from "motion/react";
import { cn } from "../../kit/cn";
import { amount, group } from "../../lib/format";
import { Minus, Plus } from "../../ui/icons";
import { Rolling } from "../../ui/Money";
import { Top } from "./charts";
import { held, Pin, Runs, useOwn } from "./clock";
import { Cross, EXPO, Tick, useWide } from "./parts";
import { called, story, unit } from "./story";

type Wrote = Record<string, { qty: string; rate: string }>;
const T = story.tries, REAL: Wrote = Object.fromEntries(T.map((t) => [t.item_no, { qty: t.claimed_qty, rate: t.claimed_rate }])), SHOW = T.find((t) => t.item_no === story.agree.line.item_no) ?? T[0]!;
const num = (s: string) => { const n = Number(s.replace(/,/g, "")); return Number.isFinite(n) && n > 0 ? n : 0; }, money = (n: number) => amount(Math.round(n).toString()).replace(/\.00$/, ""), clean = (s: string) => { const [a, ...b] = s.replace(/[^\d.]/g, "").split("."); return (b.length ? `${a}.${b.join("")}` : a!).slice(0, 8); };

/** What Milaan would say: no more than the book measured, at no more than the agreed rate. */
function judge(t: (typeof T)[number], w: Wrote[string]) {
  const q = num(w.qty), r = num(w.rate), claimed = Math.round(q * r), pay = Math.min(claimed, Math.round(Math.min(q, num(t.measured)) * Math.min(r, num(t.agreed_rate)))), why: string[] = [];
  if (q > num(t.measured)) why.push(`Only ${t.measured} ${unit(t.unit)} was measured on site.`);
  if (r > num(t.agreed_rate)) why.push(`The agreed price is Rs ${group(t.agreed_rate)}.`);
  return { claimed, pay, hold: claimed - pay, why };
}

const Step = ({ label, onClick, slim, children }: { label: string; onClick: () => void; slim: boolean; children: ReactNode }) => <button type="button" aria-label={label} onClick={onClick} className={cn("grid size-14 shrink-0 place-items-center bg-white/10 text-white transition-[background,scale] duration-200 hover:bg-white/22 active:scale-95 max-[640px]:h-12 max-[640px]:w-11 min-[901px]:max-[1180px]:hidden", slim && "max-[640px]:hidden")}>{children}</button>;      // on a phone the price has no buttons, so both stand in one row

/** The live part: a real bill lies open. The scroll raises one quantity and takes it back; as soon as somebody types, the bill is theirs. */
export function Overbill() {
  const pin = useWide(901, 850), at = useRef<HTMLElement>(null), own = useOwn(at, 0.75, 0.1);
  if (pin) return <Pin screens={0.8} id="try" label="try-h" inner="grid grid-cols-2">{(s) => <Desk s={s} from={0.08} to={0.5} />}</Pin>;
  return <section id="try" ref={at} aria-labelledby="try-h" className="chapter grid grid-cols-2 max-[900px]:grid-cols-1"><Runs by={own}><Desk s={own} from={0.1} to={1} /></Runs></section>;
}
const MORE = 10, over = (v: number): Wrote => (v > 0 ? { ...REAL, [SHOW.item_no]: { ...REAL[SHOW.item_no]!, qty: (num(SHOW.claimed_qty) + Math.round(v * MORE * 2) / 2).toFixed(2) } } : REAL);
function Desk({ s, from, to }: { s: MotionValue<number>; from: number; to: number }) {
  const [w, setW] = useState<Wrote>(() => over(held((s.get() - from) / (to - from)))), [mine, setMine] = useState(false), typed = useRef(false), pull = () => held((s.get() - from) / (to - from)), flood = useMotionValue(0), clipPath = useTransform(flood, (v) => `circle(${v.toFixed(2)}% at 0% 55%)`);
  const follow = () => { const v = pull(); setW((o) => { const x = over(v); return x[SHOW.item_no]!.qty === o[SHOW.item_no]!.qty && o !== REAL ? o : x; }); flood.set(160 * held(v / 0.4)); };
  useMotionValueEvent(s, "change", () => { if (!typed.current) follow(); });
  const put = (id: string, k: "qty" | "rate", v: string) => { const x = { ...w, [id]: { ...w[id]!, [k]: clean(v) } }; typed.current = true; setMine(true); setW(x); animate(flood, T.some((t) => judge(t, x[t.item_no]!).hold) ? 160 : 0, { duration: 0.75, ease: EXPO }); }, by = (id: string, k: "qty" | "rate", d: number) => put(id, k, Math.max(0, num(w[id]![k]) + d).toFixed(2));
  const back = () => { setMine(false); setW(REAL); animate(flood, 0, { duration: 0.6, ease: EXPO }); };      // from here on the bill belongs to the visitor, not to the scroll
  const sum = (t: string) => (mine ? <Rolling>{t}</Rolling> : t), out = T.map((t) => ({ t, ...judge(t, w[t.item_no]!) })), pay = out.reduce((s, o) => s + o.pay, 0), hold = out.reduce((s, o) => s + o.hold, 0), drawn = mine ? { on: true } : { when: [-9, -8] as const }, touched = T.some((t) => w[t.item_no]!.qty !== REAL[t.item_no]!.qty || w[t.item_no]!.rate !== REAL[t.item_no]!.rate);
  const said = ({ hold: h, why, pay: p }: (typeof out)[number], className?: string) => <><p className={cn("flex items-center gap-4 text-[clamp(22px,2.1vw,32px)]/[1.1] font-semibold tracking-[-0.035em] max-[900px]:gap-3 max-[900px]:text-[19px]/[1.2]", className)}><span className="w-10 shrink-0">{h ? <Cross {...drawn} size={32} className="text-[#b3261a] [.dark_&]:text-[#ff9c8c]" /> : <Tick {...drawn} size={38} className="text-[var(--go)] [.dark_&]:text-[var(--mint)]" />}</span><span>Rs {sum(money(p))} backed by the papers{h > 0 && <span className="block text-[#8f1f0e] [.dark_&]:text-[#ff9c8c]">Rs {sum(money(h))} on hold</span>}</span></p>
            <AnimatePresence initial={false}>{why.map((x) => <motion.p key={x.slice(0, 14)} className="ml-14 max-w-[34em] overflow-hidden max-[900px]:ml-[52px]" initial={{ height: 0, opacity: 0 }} animate={{ height: "auto", opacity: 1 }} exit={{ height: 0, opacity: 0 }} transition={{ duration: mine ? 0.35 : 0, ease: EXPO }}>{x}</motion.p>)}</AnimatePresence></>;
  return (
    <>
      <h2 id="try-h" className="sr-only">Try to overbill it</h2>
      <div className="dark room flex flex-col gap-10 bg-[var(--pine)] pt-[11svh] pb-14 text-white max-[900px]:gap-7 max-[900px]:pt-10 max-[900px]:pb-8"><Top as="p" lines={["Try to"]} className="text-right max-[900px]:hidden" /><Top as="p" lines={["Try to overbill it"]} className="min-[901px]:hidden" />
        <ul className="flex flex-1 flex-col justify-center gap-9 max-[900px]:gap-7">{T.map((t) => { const v = w[t.item_no]!, name = called(t); return (
          <li key={t.item_no}><p className="mb-3 flex justify-between gap-4 font-medium max-[900px]:mb-1.5"><span>{name}</span><span className="num">Rs {money(num(v.qty) * num(v.rate))}</span></p>
            <div className="grid grid-cols-2 items-end gap-3 max-[640px]:grid-cols-[1.35fr_1fr] max-[350px]:grid-cols-[1.6fr_1fr]">{(["qty", "rate"] as const).map((k) => <div key={k}><p className="small mb-1.5" aria-hidden="true">{k === "qty" ? `Quantity, ${unit(t.unit)}` : `Price per ${unit(t.unit)}, Rs`}</p><div className="flex gap-1"><Step slim={k === "rate"} label={`${k === "qty" ? "Less" : "Lower price"}: ${name}`} onClick={() => by(t.item_no, k, k === "qty" ? -1 : -50)}><Minus size={18} weight="bold" /></Step>
              <label className="min-w-0 flex-1"><span className="sr-only">{k === "qty" ? `Quantity in ${unit(t.unit)}` : "Price in rupees"}: {name}</span><input className={cn("num-in max-[350px]:!px-1", num(v[k]) > num(k === "qty" ? t.measured : t.agreed_rate) && "up")} inputMode="decimal" value={v[k]} onChange={(e) => put(t.item_no, k, e.target.value)} onFocus={() => { typed.current = true; }} /></label>
              <Step slim={k === "rate"} label={`${k === "qty" ? "More" : "Higher price"}: ${name}`} onClick={() => by(t.item_no, k, k === "qty" ? 1 : 50)}><Plus size={18} weight="bold" /></Step></div></div>)}</div><div className="min-[901px]:hidden">{said(out.find((o) => o.t === t)!, "mt-3")}</div></li>); })}</ul>
        <p className="small flex min-h-11 items-center justify-between gap-6"><span>Three lines of a real school bill. Change a quantity or a price and see how much the papers still back.</span>{touched && typed.current && <button type="button" className="go sm light" onClick={back}>Put it back</button>}</p></div>
      <div className="room relative flex flex-col gap-10 overflow-clip pt-[11svh] pb-14 max-[900px]:py-7"><motion.div className="absolute inset-0 bg-[var(--pink)]" style={{ clipPath }} aria-hidden="true" />
        <Top as="p" lines={["overbill it"]} className="relative max-[900px]:hidden" />
        <ul className="relative flex flex-1 flex-col justify-center gap-9 max-[900px]:hidden" aria-live="polite">{out.map((o) => <li key={o.t.item_no} className="flex min-h-[124px] flex-col justify-center gap-1">{said(o)}</li>)}</ul>
        <div className="relative flex min-h-11 flex-wrap items-end justify-between gap-x-10 gap-y-2 font-semibold"><p className="text-[clamp(30px,3.3vw,50px)]/[1] tracking-[-0.04em]">Rs {sum(money(pay))} <span className="text-[0.6em] tracking-[-0.03em] whitespace-nowrap">backed by the papers</span></p>{hold > 0 && <p className="text-[clamp(20px,1.7vw,26px)]/[1.1] tracking-[-0.03em] text-[#8f1f0e]">Rs {sum(money(hold))} on hold</p>}</div></div>
    </>
  );
}
