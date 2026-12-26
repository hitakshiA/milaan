import { useRef, type CSSProperties, type ReactNode } from "react";
import { motion, useReducedMotion, useScroll, useTransform } from "motion/react";
import { cn } from "../../kit/cn";
import { Pic } from "./pic";

/** Lies over or under the rest of a section and moves a little slower or faster than the page. `by` is how far, in pixels, over the whole way through the window. */
export function Drift({ by = 60, turn = 0, className, style, children }: { by?: number; turn?: number; className?: string; style?: CSSProperties; children: ReactNode }) {
  const at = useRef<HTMLDivElement>(null), still = useReducedMotion();
  const { scrollYProgress } = useScroll({ target: at, offset: ["start end", "end start"] });
  const y = useTransform(scrollYProgress, (v) => (still ? 0 : (0.5 - v) * 2 * by));
  const rotate = useTransform(scrollYProgress, (v) => (still ? 0 : (0.5 - v) * 2 * turn));
  return <motion.div ref={at} className={className} style={{ ...style, y, rotate }}>{children}</motion.div>;
}

/** A drawn number. It has no ground of its own, so it can stand on anything. */
export const Art = ({ name, wide, first, className, alt = "" }: { name: string; /** its width on the screen */ wide: string; first?: boolean; className?: string; alt?: string }) =>
  <Pic name={`art-${name}`} sizes={wide} first={first} alt={alt} draggable={false} className={cn("block h-auto w-full select-none", className)} />;

export type Verdict = "pay" | "hold" | "ask";
const LOOK: Record<Verdict, [colour: string, sign: ReactNode]> = {
  pay: ["var(--mint)", <path key="p" d="M6 15.5l6 6L24 8.5" />],
  hold: ["var(--pink)", <path key="h" d="M9 7v16M21 7v16" />],
  ask: ["var(--sun)", <path key="a" d="M10 10.5c0-7 11-6.5 11 0 0 4.5-5.5 4.5-5.5 9M15.5 25v.5" />],
};
export const Sign = ({ of, size = 44 }: { of: Verdict; size?: number }) => (
  <span className="grid shrink-0 place-items-center rounded-full" style={{ width: size, height: size, background: LOOK[of][0] }} aria-hidden="true">
    <svg viewBox="0 0 30 30" width={size * 0.62} height={size * 0.62} fill="none" stroke="#0b3a2a" strokeWidth={3.4} strokeLinecap="round" strokeLinejoin="round">{LOOK[of][1]}</svg>
  </span>
);
