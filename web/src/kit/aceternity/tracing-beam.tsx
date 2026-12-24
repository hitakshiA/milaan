// From ui.aceternity.com (free inside a product, not for resale as a kit). See src/kit/NOTICE.md.
// Changed for Milaan: it scrolls inside a given box, stands beside a list, and the beam is the green of the file tape (red when the seal is broken).
import { useEffect, useRef, useState, type ReactNode, type RefObject } from "react";
import { motion, useScroll, useSpring, useTransform } from "motion/react";

export function TracingBeam({ children, scroller, broken = false }: { children: ReactNode; scroller: RefObject<HTMLElement | null>; broken?: boolean }) {
  const inner = useRef<HTMLDivElement>(null), [h, setH] = useState(0), { scrollYProgress } = useScroll({ container: scroller });
  useEffect(() => { const see = new ResizeObserver(([r]) => setH(r!.contentRect.height)); see.observe(inner.current!); return () => see.disconnect(); }, []);
  const spring = { stiffness: 500, damping: 90 }, y1 = useSpring(useTransform(scrollYProgress, [0, 0.8], [40, h]), spring), y2 = useSpring(useTransform(scrollYProgress, [0, 1], [260, h + 120]), spring), top = useTransform(y1, (v) => v - 60);
  return (
    <div className="relative">
      <svg width="12" height={h} viewBox={`0 0 12 ${h || 1}`} className="noprint absolute top-0 left-0 block" aria-hidden="true">
        <path d={`M6 8V${h}`} stroke="var(--line-2)" strokeWidth="1.5" />
        <motion.path d={`M6 8V${h}`} stroke="url(#tape)" strokeWidth="2.5" strokeLinecap="round" />
        <defs><motion.linearGradient id="tape" gradientUnits="userSpaceOnUse" x1="0" x2="0" y1={top} y2={y2}><stop stopColor={broken ? "var(--hold-line)" : "var(--tie-line)"} stopOpacity="0" /><stop offset="0.3" stopColor={broken ? "var(--hold-line)" : "var(--tie-line)"} /><stop offset="1" stopColor={broken ? "var(--hold-line)" : "var(--tie-line)"} stopOpacity="0" /></motion.linearGradient></defs>
      </svg>
      <div ref={inner}>{children}</div>
    </div>
  );
}
