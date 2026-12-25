import { createContext, useContext, useEffect, useLayoutEffect, useRef, type CSSProperties, type ReactNode, type RefObject } from "react";
import { animate, motion, useMotionValue, useReducedMotion, useTransform, type MotionValue } from "motion/react";
import { cn } from "../../kit/cn";

/* Everything on this page moves with the scroll and with nothing else: down plays it, up takes it back, and when the page stands still, so does the picture.
   A thing takes its time either from its own place in the window or from the clock of the scene it stands in. */

export const held = (v: number) => Math.max(0, Math.min(1, v));
/** Fast at first, then it settles. */
export const out = (v: number) => 1 - (1 - v) ** 3;
const span = (v: number, [a, b]: Stretch) => held((v - a) / (b - a));
export type Stretch = readonly [from: number, to: number];

/* One listener for the whole page. */
interface Watcher { fit: () => void; run: (y: number) => void }
const all = new Set<Watcher>(); let eyes: ResizeObserver | null = null;
const run = () => { const y = scrollY; all.forEach((w) => w.run(y)); }, fit = () => { all.forEach((w) => w.fit()); run(); };
function watch(w: Watcher) {
  all.add(w); w.fit(); w.run(scrollY);
  if (!eyes) { eyes = new ResizeObserver(fit); eyes.observe(document.body); addEventListener("scroll", run, { passive: true }); addEventListener("resize", fit); }
  return () => { all.delete(w); if (!all.size) { eyes?.disconnect(); eyes = null; removeEventListener("scroll", run); removeEventListener("resize", fit); } };
}
/** Where something stands on the page while nothing is pinned or moved. */
function place(e: Element): { top: number; tall: number } {
  let n: HTMLElement | null = e instanceof HTMLElement ? e : e.parentElement, top = 0; const tall = n?.offsetHeight ?? 0;
  while (n) {
    if (getComputedStyle(n).position === "sticky") { for (let s = n.previousElementSibling; s; s = s.previousElementSibling) if (s instanceof HTMLElement && getComputedStyle(s).position !== "absolute") top += s.offsetHeight; n = n.parentElement; }
    else { top += n.offsetTop; n = n.offsetParent as HTMLElement | null; }
  }
  return { top, tall };
}

/** A clock of its own: 0 when the thing reaches `from` in the window, 1 when it reaches `to` (1 is the lower edge of the window, 0 the upper). Things at the very end of the page still finish. */
export function useOwn(at: RefObject<Element | null>, from = 0.98, to = 0.68, { foot = false, off = false, spare = 0.12 } = {}): MotionValue<number> {
  const still = useReducedMotion(), done = still || off, p = useMotionValue(done ? 1 : 0);
  useLayoutEffect(() => {
    if (done) { p.set(1); return; }
    let a = 0, b = 1;
    return watch({
      fit: () => { const e = at.current; if (!e) return; const { top, tall } = place(e), vh = innerHeight, last = document.documentElement.scrollHeight - vh; b = top + (foot ? tall : 0) - to * vh; a = top - from * vh; const over = b - (last - spare * vh); if (over > 0) { b -= over; a = Math.min(a, b - 0.2 * vh); } },
      run: (y) => p.set(held((y - a) / (b - a))),
    });
  }, [at, from, to, foot, done, spare, p]);
  return p;
}

/** The clock of a scene. */
const Clock = createContext<MotionValue<number> | null>(null);
export const useClock = () => useContext(Clock);
export const Runs = ({ by, children }: { by: MotionValue<number>; children: ReactNode }) => <Clock.Provider value={by}>{children}</Clock.Provider>;
/** One part of a scene has a clock of its own that runs from 0 to 1 between two moments of the scene. */
export function During({ s, from, to, children }: { s: MotionValue<number>; from: number; to: number; children: ReactNode }) { const c = useTransform(s, (v) => span(v, [from, to])); return <Runs by={c}>{children}</Runs>; }
/** A block that gives its content a clock while it passes through the window. */
export function Passing({ from = 0.9, to = 0.25, foot, className, style, children, ...rest }: { from?: number; to?: number; foot?: boolean; className?: string; style?: CSSProperties; children: ReactNode; "data-ui"?: boolean }) {
  const at = useRef<HTMLDivElement>(null), c = useOwn(at, from, to, { foot }); return <div ref={at} className={className} style={style} {...rest}><Runs by={c}>{children}</Runs></div>;
}

/** A scene that stands still while the page is scrolled on. Its clock counts screens: 0 when it is pinned, `screens` when it lets go, and less than 0 while it is still coming up. */
export function Pin({ screens, id, label, className, inner, children }: { screens: number; id?: string; label: string; className?: string; inner?: string; children: (s: MotionValue<number>, to: (at: number) => void) => ReactNode }) {
  const at = useRef<HTMLElement>(null), s = useMotionValue(-1), top = useRef(0);
  useLayoutEffect(() => watch({ fit: () => { if (at.current) top.current = place(at.current).top; }, run: (y) => s.set((y - top.current) / innerHeight) }), [s]);
  const to = (v: number) => scrollTo({ top: top.current + v * innerHeight, behavior: "smooth" });
  return <section id={id} ref={at} aria-labelledby={label} className={cn("relative", className)} style={{ height: `${(screens + 1) * 100}svh` }}><div className={cn("sticky top-0 h-[100svh] overflow-clip", inner)}><Runs by={s}>{children(s, to)}</Runs></div></section>;
}

/** How far one movement has come, from 0 to 1. `when` is its stretch of the scene; without one it follows its own place. Only where a person has just done something (`on`) does it run by itself. */
export function useGo(at: RefObject<Element | null>, { when, on, delay = 0, seconds = 0.5, late = 0 }: { when?: Stretch; on?: boolean; delay?: number; seconds?: number; late?: number }): MotionValue<number> {
  const scene = useClock(), still = useReducedMotion(), timed = on !== undefined, staged = !timed && !!when && !!scene, own = useOwn(at, 0.98 - late, 0.7 - late, { off: timed || staged }), time = useMotionValue(still && on ? 1 : 0), none = useMotionValue(0), from = scene ?? none, a = when?.[0] ?? 0, b = when?.[1] ?? 1;
  useEffect(() => { if (!timed) return; if (still) { time.set(on ? 1 : 0); return; } const run = animate(time, on ? 1 : 0, { duration: on ? seconds : 0.15, delay: on ? delay : 0, ease: "linear" }); return () => run.stop(); }, [timed, on, still, delay, seconds, time]);
  const staging = useTransform(from, (v) => span(v, [a, b]));
  return timed ? time : staged ? staging : own;
}

/** Anything that comes into place. It is there or it is not, never faint: only its place follows the scroll, so it can be read wherever the page is stopped. */
export function Move({ when, late, y = 28, x = 0, turn = 0, grow = 1, fade = true, className, style, children, ...rest }: { when?: Stretch; late?: number; y?: number | string; x?: number | string; turn?: number; grow?: number; fade?: boolean; className?: string; style?: CSSProperties; children?: ReactNode; "data-ui"?: boolean; lang?: string }) {
  const at = useRef<HTMLDivElement>(null), q = useGo(at, { when, late }), far = (d: number | string) => { const n = parseFloat(String(d)), u = typeof d === "string" ? d.replace(/^[-\d.]+/, "") : "px"; return (v: number) => `${((1 - out(v)) * n).toFixed(3)}${u}`; };
  const X = useTransform(q, far(x)), Y = useTransform(q, far(y)), rotate = useTransform(q, (v) => (1 - out(v)) * turn), scale = useTransform(q, (v) => grow + (1 - grow) * out(v)), opacity = useTransform(q, (v) => (fade && v <= 0 ? 0 : 1));
  return <motion.div ref={at} className={className} style={{ ...style, x: X, y: Y, rotate, scale, opacity }} {...rest}>{children}</motion.div>;
}
/** A field that is drawn open from one side. Words lie on it, not in it, or its edge would cut them. */
export function Wipe({ when, from = "bottom", className, children }: { when?: Stretch; from?: "bottom" | "left"; className?: string; children?: ReactNode }) {
  const at = useRef<HTMLDivElement>(null), q = useGo(at, { when }), clipPath = useTransform(q, (v) => { const r = ((1 - out(v)) * 100).toFixed(2); return from === "left" ? `inset(0 ${r}% 0 0)` : `inset(${r}% 0 0 0)`; });
  return <motion.div ref={at} className={className} style={{ clipPath }}>{children}</motion.div>;
}
/** A bar that grows to its length. */
export function Grow({ when, className, style }: { when?: Stretch; className?: string; style?: CSSProperties }) { const at = useRef<HTMLSpanElement>(null), q = useGo(at, { when }), scaleX = useTransform(q, out); return <motion.span ref={at} aria-hidden="true" className={cn("block origin-left", className)} style={{ ...style, scaleX }} />; }
/** A number that runs up to its value. */
export function CountUp({ to, when, show }: { to: number; when?: Stretch; show: (n: number) => string }) {
  const at = useRef<HTMLSpanElement>(null), q = useGo(at, { when }), text = useTransform(q, (v) => show(to * (1 - (1 - v) ** 4)));
  return <span ref={at} className="num"><span className="sr-only">{show(to)}</span><motion.span aria-hidden="true">{text}</motion.span></span>;
}
