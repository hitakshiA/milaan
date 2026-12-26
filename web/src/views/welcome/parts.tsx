import { Fragment, useEffect, useRef, useState, type CSSProperties, type ReactNode } from "react";
import { motion, useMotionValue, useReducedMotion, useSpring, useTransform, type MotionValue } from "motion/react";
import { cn } from "../../kit/cn";
import { Plus } from "../../ui/icons";
import { held, Move, out, useGo, type Stretch } from "./clock";
import { Pic } from "./pic";
import { picture, stem, type At, type Cut, type Page } from "./story";

export const EXPO = [0.16, 1, 0.3, 1] as const, IN_OUT = [0.76, 0, 0.24, 1] as const;

/** One line of a heading settles into its place, whole all the way. */
function Line({ go, i, n, children }: { go: MotionValue<number>; i: number; n: number; children: string }) {
  const a = n > 1 ? (i / n) * 0.5 : 0, y = useTransform(go, (v) => `${((1 - out(held((v - a) / (1 - (n > 1 ? 0.5 * (1 - 1 / n) : 0))))) * 0.14).toFixed(4)}em`);
  return <motion.span className="line" style={{ y }}><span>{children}</span></motion.span>;
}
/** A heading whose lines come up one after the other with the scroll. */
export function Head({ id, lines, className, when, as: As = "h2" }: { id?: string; lines: string[]; className?: string; when?: Stretch; as?: "h1" | "h2" | "h3" | "p" }) {
  const at = useRef<HTMLHeadingElement>(null), go = useGo(at, { when });
  return <As id={id} ref={at} className={cn("big", className)}>{lines.map((l, i) => <Fragment key={l}><Line go={go} i={i} n={lines.length}>{l}</Line>{i < lines.length - 1 && " "}</Fragment>)}</As>;
}

/** The other parts of a section follow the heading, one after the other. */
export const Rise = ({ children, i = 0, ...rest }: { children: ReactNode; i?: number; y?: number; x?: number; className?: string; style?: CSSProperties }) => <Move late={i * 0.035} {...rest}>{children}</Move>;

/** One stroke of the checker's pen, after Motion Prompt #004. */
export function Tick({ on, delay, when, size = 44, className }: { on?: boolean; delay?: number; when?: Stretch; size?: number; className?: string }) {
  const at = useRef<SVGSVGElement>(null), go = useGo(at, { on, delay, when, seconds: 0.42 }), opacity = useTransform(go, (v) => (v > 0.01 ? 1 : 0));
  return <svg ref={at} viewBox="0 0 48 40" width={size} height={(size * 40) / 48} className={cn("tick shrink-0", className)} aria-hidden="true"><motion.path d="M5 21c4 3 7 7 10 13C22 21 31 11 44 4" style={{ pathLength: go, opacity }} /></svg>;
}
export function Cross({ on, delay, when, size = 40, className }: { on?: boolean; delay?: number; when?: Stretch; size?: number; className?: string }) {
  const at = useRef<SVGSVGElement>(null), go = useGo(at, { on, delay, when, seconds: 0.44 }), a = useTransform(go, (v) => held(v / 0.55)), b = useTransform(go, (v) => held((v - 0.45) / 0.55)), oa = useTransform(a, (v) => (v > 0.01 ? 1 : 0)), ob = useTransform(b, (v) => (v > 0.01 ? 1 : 0));
  return <svg ref={at} viewBox="0 0 40 40" width={size} height={size} className={cn("tick shrink-0", className)} aria-hidden="true"><motion.path d="M7 6c8 8 17 18 26 28" style={{ pathLength: a, opacity: oa }} /><motion.path d="M34 5C24 14 14 24 6 35" style={{ pathLength: b, opacity: ob }} /></svg>;
}

/** Goes to a part of the page, and the keyboard goes along. What lies in between can grow while it passes, so the place is taken once more at the end, unless somebody has moved on meanwhile. */
export function jump(id: string) { const e = document.getElementById(id); if (!e) return; e.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" }); const c = new AbortController(), o = { once: true, signal: c.signal }; addEventListener("scrollend", () => { c.abort(); if (Math.abs(e.getBoundingClientRect().top) < innerHeight / 2) e.scrollIntoView(); }, o); for (const k of ["wheel", "touchmove", "pointerdown", "keydown"]) addEventListener(k, () => c.abort(), { ...o, passive: true }); e.tabIndex = -1; e.style.outline = "none"; e.focus({ preventScroll: true }); }

/** A letter at a time turns over under the pointer, after Motion Prompt #156. */
export const Roll = ({ children }: { children: string }) => <span className="roll-word"><span className="sr-only">{children}</span><span aria-hidden="true">{[...children].map((c, n) => <i key={n} data-c={c} style={{ "--n": n } as CSSProperties}>{c}</i>)}</span></span>;

/** The button is drawn to the pointer and swings back, after Motion Prompt #084: a third of the way, within 110 px. */
export function Magnet({ children }: { children: ReactNode }) {
  const at = useRef<HTMLSpanElement>(null), still = useReducedMotion(), x = useMotionValue(0), y = useMotionValue(0), o = { stiffness: 210, damping: 11, mass: 0.7 }, sx = useSpring(x, o), sy = useSpring(y, o);
  useEffect(() => {
    if (still || !matchMedia("(pointer: fine)").matches) return;
    const move = (e: PointerEvent) => { const b = at.current?.getBoundingClientRect(); if (!b) return; const dx = e.clientX - b.x - b.width / 2 + x.get() * 0, dy = e.clientY - b.y - b.height / 2, near = Math.hypot(Math.max(0, Math.abs(dx) - b.width / 2 + 26), dy) < 110; x.set(near ? dx * 0.35 : 0); y.set(near ? dy * 0.35 : 0); };
    addEventListener("pointermove", move, { passive: true }); return () => removeEventListener("pointermove", move);
  }, [still, x, y]);
  return <motion.span ref={at} className="inline-block" style={{ x: sx, y: sy }}>{children}</motion.span>;
}

const roomy = ([x, y, w, h]: At, by: number) => ({ left: `${x + w / 2}%`, top: `${y + h / 2}%`, width: `max(${w * (1 + 2 * by)}%, 28px)`, height: `max(${h * (1 + 2.2 * by)}%, 17px)`, x: "-50%", y: "-50%" });      // on a small picture it stays a ring
/** A pen ring round a number on a page. */
export function Ring({ at: box, on, delay, when, no = false, by = 0.22 }: { at: At; on?: boolean; delay?: number; when?: Stretch; no?: boolean; by?: number }) {
  const at = useRef<HTMLSpanElement>(null), go = useGo(at, { on, delay, when, seconds: 0.45 }), scale = useTransform(go, (v) => 1.7 - 0.7 * out(v)), opacity = useTransform(go, (v) => held(v * 2.5));
  return <motion.span ref={at} className={cn("penring", no && "no")} style={{ ...roomy(box, by), scale, opacity }} />;
}
export const fig = (s: Page, key: string) => s.figures.find((f) => f.key === key)!;

/** A whole page of the file, never a piece of one. A click opens it at full size. */
export function Paper({ of, alt, name, className, style, first = false, wide = "55vw", children }: { of: Cut; alt: string; name: string; wide?: string; className?: string; style?: CSSProperties; first?: boolean; children?: ReactNode }) {
  const big = useRef<HTMLDialogElement>(null), [open, setOpen] = useState(false), shut = () => big.current?.close();
  useEffect(() => { if (open) big.current?.showModal(); }, [open]);
  return (
    <div className={cn("sheet relative bg-white", className)} style={style}><Pic name={stem(of.image)} first={first} sizes={`(max-width: 900px) 92vw, ${wide}`} className="block h-auto w-full" alt={alt} draggable={false} />{children}
      <button type="button" className="absolute inset-0 cursor-zoom-in" aria-label={`Open the ${name} at full size`} onClick={() => setOpen(true)} />
      {open && <dialog ref={big} className="lp-zoom" aria-label={name} onClose={() => setOpen(false)} onClick={(e) => { if (e.target === e.currentTarget) shut(); }}><div className="flex items-center justify-between gap-6 px-5 py-3"><p className="font-semibold first-letter:uppercase">{name}</p><button type="button" className="go sm" onClick={shut}>Close</button></div>
        <div className="overflow-auto"><img className="block h-auto w-full min-w-[1000px]" src={picture(of.image)} width={of.w} height={of.h} alt={alt} /></div></dialog>}</div>
  );
}

function useAsk(ask: string) {
  const [yes, set] = useState(() => matchMedia(ask).matches);
  useEffect(() => { const m = matchMedia(ask), f = () => set(m.matches); f(); m.addEventListener("change", f); return () => m.removeEventListener("change", f); }, [ask]);
  return yes;
}
/** Is there room for scenes that stand still while the page is scrolled? */
export const useWide = (min = 901, tall = 640) => useAsk(`(min-width: ${min}px) and (min-height: ${tall}px) and (prefers-reduced-motion: no-preference)`);
/** A phone. What stands side by side or one below the other on a large window becomes a list of rows there. */
export const useSmall = () => useAsk("(max-width: 900px)");
/** A row of such a list. A tap opens it. */
export const Fold = ({ head, open, className, children }: { head: ReactNode; open?: boolean; className?: string; children: ReactNode }) => <details className={cn("group", className)} open={open}><summary className="flex min-h-14 cursor-pointer list-none items-center justify-between gap-5 py-3.5 [&::-webkit-details-marker]:hidden">{head}<Plus size={22} weight="bold" className="shrink-0 transition-transform duration-300 group-open:rotate-45" /></summary>{children}</details>;

