import { useRef, type ReactNode, type RefObject } from "react";
import { motion, useReducedMotion, useScroll, useTransform } from "motion/react";
import { cn } from "../kit/cn";

/** The line beside the record. It is drawn as far down as the reader has scrolled, and a dot marks the place: green while the seal holds, red when it is broken. */
export function Spine({ children, scroller, broken = false }: { children: ReactNode; scroller: RefObject<HTMLElement | null>; broken?: boolean }) {
  const box = useRef<HTMLDivElement>(null), still = useReducedMotion(), { scrollYProgress } = useScroll({ container: scroller, target: box, offset: ["start 0.35", "end end"] });
  const top = useTransform(scrollYProgress, (p) => `${100 * p}%`), ink = broken ? "bg-hold-line" : "bg-tie-line";
  return (
    <div ref={box} className="relative">
      <div className="noprint absolute inset-y-2 left-[5px] w-0.5 rounded-full bg-line-2" aria-hidden="true">
        <motion.div className={cn("absolute inset-0 origin-top rounded-full", ink)} style={{ scaleY: still ? 1 : scrollYProgress }} />
        {!still && <motion.div className={cn("absolute left-1/2 size-2.5 -translate-x-1/2 -translate-y-1/2 rounded-full ring-4 ring-panel", ink)} style={{ top }} />}
      </div>
      {children}
    </div>
  );
}
