// After Sticky Scroll Reveal of ui.aceternity.com (free inside a product, not for resale as a kit). See src/kit/NOTICE.md.
// The text runs past a picture that stays and changes with it. Milaan's version follows the page's own scrolling, says which step is on, and can be used from the keyboard.
import { useRef, useState, type ReactNode, type RefObject } from "react";
import { motion, useMotionValueEvent, useScroll } from "motion/react";
import { cn } from "../cn";

export function StickyScroll({ scroller, steps, children, className }: { scroller: RefObject<HTMLElement | null>; steps: { title: string; text: ReactNode }[]; children: (active: number) => ReactNode; className?: string }) {
  const [on, setOn] = useState(0), at = useRef<HTMLOListElement>(null), { scrollYProgress } = useScroll({ container: scroller, target: at, offset: ["start 0.62", "end 0.62"] });
  useMotionValueEvent(scrollYProgress, "change", (v) => setOn(Math.min(steps.length - 1, Math.max(0, Math.floor(v * steps.length)))));
  return (
    <div className={cn("grid grid-cols-[minmax(0,400px)_minmax(0,1fr)] gap-x-20 max-[1080px]:grid-cols-1", className)}>
      <ol ref={at} className="max-[1080px]:order-2">{steps.map((s, i) => (
        <motion.li key={s.title} animate={{ opacity: on === i ? 1 : 0.32 }} transition={{ duration: 0.3 }} aria-current={on === i ? "step" : undefined} className="flex min-h-[58vh] flex-col justify-center max-[1080px]:min-h-0 max-[1080px]:py-6 max-[1080px]:!opacity-100"><h3 className="text-[26px]/[32px] font-semibold tracking-[-0.024em]">{s.title}</h3><div className="mt-3 text-[16px]/[25px] text-ink-2">{s.text}</div></motion.li>))}</ol>
      <div className="max-[1080px]:order-1"><div className="sticky top-[14vh] max-[1080px]:static">{children(on)}</div></div>
    </div>
  );
}
