import { useEffect, useRef, useState, type FocusEvent, type ReactNode } from "react";
import { motion, useMotionValueEvent, useReducedMotion, useScroll, useTransform, type MotionValue } from "motion/react";
import { cn } from "../../kit/cn";
import { Top, Up } from "./charts";
import { During, held, Move, out, Pin, Runs, useClock, useGo, useOwn } from "./clock";
import { Paper, Ring, Tick, useWide } from "./parts";
import { rupees, story } from "./story";

const { wanted, asked } = story;

/** The next chapter is laid on this one, after a rest of REST screens. The covered sheet shrinks 4.5% and darkens 16%, after Motion Prompt #147. */
const REST = 0.3;
function Sheet({ children, className, id, label }: { children: ReactNode; className: string; id: string; label: string }) {
  const at = useRef<HTMLDivElement>(null), still = useReducedMotion(), { scrollYProgress: p } = useScroll({ target: at, offset: ["end end", "end start"] }), tall = useRef(false), stuck = useRef(true), scale = useTransform(p, (v) => (still || tall.current || !stuck.current ? 1 : 1 - 0.045 * held(v - REST))), dim = useTransform(p, (v) => (still || !stuck.current ? 0 : 0.16 * held((v - REST) / (1 - REST))));      // where it is not covered it only scrolls away
  const [top, setTop] = useState(0);      // a sheet taller than the window is read to its end before the next one covers it
  useEffect(() => { const e = at.current; if (!e) return; const fit = () => { const over = Math.min(0, innerHeight - e.offsetHeight); tall.current = over < -40; stuck.current = getComputedStyle(e).position === "sticky"; setTop(stuck.current ? over : 0); }, o = new ResizeObserver(fit); o.observe(e); addEventListener("resize", fit); return () => { o.disconnect(); removeEventListener("resize", fit); }; }, []);
  // The keyboard can go back into a sheet that is covered, and the browser takes it for visible. Then the sheet that covers it is pushed down.
  const show = (e: FocusEvent) => { const low = at.current?.nextElementSibling?.getBoundingClientRect().bottom ?? 0; if (stuck.current && e.target.matches(":focus-visible") && low < e.target.getBoundingClientRect().bottom) scrollBy({ top: low - innerHeight, behavior: "smooth" }); };
  return <><div ref={at} className="pile" style={{ top }} onFocus={show}><motion.section id={id} aria-labelledby={label} className={cn("chapter room flex flex-col overflow-clip pt-[clamp(64px,11svh,120px)] pb-[clamp(40px,8svh,90px)] max-[900px]:min-h-0 max-[900px]:py-11", className)} style={{ scale, transformOrigin: "50% 0%" }}>{children}<motion.span aria-hidden="true" className="pointer-events-none absolute inset-0 bg-black" style={{ opacity: dim }} /></motion.section></div><div className="pile-rest" style={{ height: `${REST * 100}svh` }} aria-hidden="true" /></>;
}

/** The answer is typed with the scroll, one sign after the other. */
function Typed({ text, from, to }: { text: string; from: number; to: number }) {
  const at = useRef<HTMLParagraphElement>(null), go = useGo(at, { when: [from, to] }), seal = useGo(at, { when: [to, to + 0.06] }), shown = useTransform(go, (v) => text.slice(0, Math.round(v * text.length))), backgroundColor = useTransform(seal, [0, 1], ["#efefef", "#bdeccb"]), pen = useTransform(go, (v) => (v < 1 ? 1 : 0));
  return <motion.p ref={at} className="num mt-5 flex h-16 items-center justify-between px-5 text-[30px] font-semibold tracking-[-0.03em]" style={{ backgroundColor }}><span><span className="sr-only">{text}</span><motion.span aria-hidden="true">{shown}</motion.span><motion.i aria-hidden="true" className="ml-0.5 inline-block h-7 w-[3px] translate-y-1 bg-current" style={{ opacity: pen }} /></span><Tick when={[to + 0.02, to + 0.14]} size={32} className="text-[var(--go)]" /></motion.p>;
}
/** One handwritten figure that no sum proves: the product shows the page, marks the place, and a person types what stands there. It happened on the real file. */
export function Wanted() {
  const at = useRef<HTMLDivElement>(null), c = useOwn(at, 0.85, 0.32);
  return (
    <Sheet id="asks" label="asks-h" className="bg-[var(--sun)]"><Top id="asks-h" lines={["When unsure, it asks you"]} className="!text-[clamp(41px,6vw,112px)]" />
      <Runs by={c}><div ref={at} className="mt-[6svh] grid flex-1 grid-cols-12 items-center gap-x-6 gap-y-10 max-[900px]:mt-6 max-[900px]:gap-y-6">
        <Move when={[0, 0.4]} y={70} turn={-2.2} fade={false} className="col-span-7 max-[900px]:col-span-12"><Paper of={wanted} name="page of the measurement book" alt="A whole handwritten page of the measurement book, with one figure ringed"><Ring at={wanted.at} when={[0.42, 0.56]} by={0.14} /></Paper></Move>
        <div className="col-span-5 flex flex-col gap-8 max-[900px]:col-span-12 max-[900px]:gap-5"><Up i={1}><p className="lead max-w-[22em] font-medium">When nothing on the papers proves a figure, Milaan rings the place on the page, and a person types what is written there.</p></Up>
          <Up i={2}><div data-ui className="bg-white p-7 max-[900px]:p-5"><p className="text-[21px]/[1.25] font-semibold tracking-[-0.025em]">What is written in the ring?</p><p className="mt-1">Rs {rupees(wanted.rupees)} of the bill depends on this figure.</p><Typed text={wanted.said} from={0.62} to={0.84} /></div></Up>
          <Up i={3}><p className="max-w-[30em]">If the typed figure doesn't match the ink on the page, a second person has to read the same place before it counts.</p></Up></div></div></Runs>
    </Sheet>
  );
}

const TONGUE: Record<string, string> = { en: "English", hi: "हिन्दी", bn: "বাংলা", mr: "मराठी", te: "తెలుగు", ta: "தமிழ்", gu: "ગુજરાતી", ur: "اردو", kn: "ಕನ್ನಡ", or: "ଓଡ଼ିଆ", ml: "മലയാളം", pa: "ਪੰਜਾਬੀ", as: "অসমীয়া", ne: "नेपाली" }, seenLang = new Set<string>(), ASK = asked.filter((a) => !a.none && a.picture && !seenLang.has(a.lang) && seenLang.add(a.lang)), rtl = (l: string) => (l === "ur" ? "rtl" : undefined);
const EACH = 0.11, said = /^(.+?)(?: \(([^()]+)\))?\.$/.exec(ASK[0]!.text), rate = /([\d,.]+)$/.exec(said?.[1] ?? "")?.[1];
/** The words of a question settle one after the other. No box cuts them: the letters of some languages stand far above and below the line. */
function Word({ i, children }: { i: number; children: string }) {
  const c = useClock()!, y = useTransform(c, (v) => `${((1 - out(held((v - i * 0.08) / 0.5))) * 0.45).toFixed(3)}em`);
  return <motion.span className="inline-block" style={{ y }}>{children}&nbsp;</motion.span>;
}
/** One question in every language Milaan takes; the answer and its page stay the same. */
function Talk({ s, to }: { s: MotionValue<number>; to?: (v: number) => void }) {
  const [n, setN] = useState(0), [own, setOwn] = useState<number | null>(null), on = own ?? n, a = ASK[0]!, max = ASK.length - 1;
  useMotionValueEvent(s, "change", (v) => setN(Math.max(0, Math.min(max, Math.floor(v / EACH)))));
  return <div className="grid min-h-0 flex-1 grid-cols-12 items-center gap-x-[clamp(24px,3vw,56px)] gap-y-10 max-[900px]:gap-y-6"><div className="col-span-6 flex flex-col gap-[clamp(20px,4.4svh,52px)] max-[900px]:col-span-12">
      <div role="group" aria-label="Language" className="flex max-w-[640px] flex-wrap gap-1.5">{ASK.map((k, i) => <button key={k.lang} type="button" lang={k.lang} aria-pressed={i === on} onClick={() => (to ? to((i + 0.65) * EACH) : setOwn(i))} className={cn("chip", i === on ? "bg-[var(--night)] text-white" : "bg-white hover:bg-[var(--sun)]")}>{TONGUE[k.lang]}</button>)}</div>
      <div className="grid"><p className="sr-only" lang={ASK[on]!.lang}>{ASK[on]!.q}</p>{ASK.map((k) => <p key={k.lang} lang={k.lang} aria-hidden="true" className="big invisible col-start-1 row-start-1 !text-[clamp(32px,min(3.5vw,6svh),62px)] !leading-[1.14]">{k.q}</p>)}
        <During key={on} s={s} from={own !== null ? -9 : on ? on * EACH : -0.45} to={own !== null ? -8 : on ? on * EACH + 0.04 : -0.35}><p lang={ASK[on]!.lang} dir={rtl(ASK[on]!.lang)} aria-hidden="true" className="big col-start-1 row-start-1 !text-[clamp(32px,min(3.5vw,6svh),62px)] !leading-[1.14]">{ASK[on]!.q.split(" ").map((x, i) => <Word key={i} i={i}>{x}</Word>)}</p></During></div>
      <Move when={[-0.35, -0.2]} y={24} fade={false} className="self-start"><p className="flex items-center gap-4 bg-[var(--night)] px-6 py-4 text-white max-[380px]:gap-3 max-[380px]:px-4"><span><span className="num block text-[clamp(26px,2.3vw,36px)]/[1.1] max-[380px]:text-[20px]/[1.1] font-semibold tracking-[-0.04em]">Rs {rate} per sq m</span><span className="mt-1 block">{said?.[2]}</span></span><Tick size={36} when={[-0.2, -0.08]} className="text-[var(--mint)]" /></p></Move></div>
    <Move when={[-0.7, -0.3]} y={70} turn={2} fade={false} className="col-span-6 max-[900px]:col-span-12"><Paper of={a.picture!} name="agreed price list" alt="The full price list page with the matching price circled" className="mx-auto w-[min(100%,82svh)]"><Ring at={a.picture!.at} by={0.5} when={[-0.25, -0.12]} /></Paper></Move></div>;
}
const Say = () => <><Top id="ask-h" lines={["Ask in your own language"]} className="!text-[clamp(41px,5.6vw,104px)]" /><Up i={1}><p className="lead mt-[2.4svh] max-w-[36em] font-medium">Type a question about the papers in any of {ASK.length} languages. Each answer opens the page it comes from.</p></Up></>;
export function Tongues() {
  const wide = useWide(), at = useRef<HTMLElement>(null), own = useOwn(at, 1.4, 0.75, { foot: true }), s = useTransform(own, [0, 1], [-0.7, ASK.length * EACH]);
  if (wide) return <Pin screens={ASK.length * EACH + 0.1} id="ask" label="ask-h" className="bg-[var(--mint)]" inner="room flex flex-col gap-[4svh] pt-[9svh] pb-[6svh]">{(t, to) => <><div><Say /></div><Talk s={t} to={to} /></>}</Pin>;
  return <section ref={at} id="ask" aria-labelledby="ask-h" className="room relative flex flex-col gap-9 overflow-clip bg-[var(--mint)] py-16 max-[900px]:gap-6 max-[900px]:py-11"><div><Say /></div><Runs by={s}><Talk s={s} /></Runs></section>;
}
