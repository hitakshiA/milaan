import { motion, useMotionValueEvent, useScroll, useTransform } from "motion/react";
import { useEffect, useRef, useState } from "react";
import { wake } from "../LiveView";

const KEY = "milaan.met";
/** What a visitor is told when the page opens: what scrolling shows and what the demo holds. It is a statement with nothing to press. A click anywhere, a key or the first scroll takes it away. */
export function Ways() {
  const { scrollY } = useScroll(), [gone, setGone] = useState(() => !!sessionStorage.getItem(KEY) || scrollY.get() > 80 || Number(history.state?.y) > 80), box = useRef<HTMLDivElement>(null), far = useTransform(scrollY, (v) => Math.min(1, v / (innerHeight * 0.32))), y = useTransform(far, (v) => `${v * -78}svh`), background = useTransform(far, (v) => `rgb(13 13 13 / ${0.62 * (1 - v)})`);
  const close = () => { sessionStorage.setItem(KEY, "1"); setGone(true); };
  useMotionValueEvent(far, "change", (v) => { if (v >= 1) close(); });
  useEffect(() => { const t = setTimeout(wake, 1500); return () => clearTimeout(t); }, []);
  useEffect(() => { if (gone) return; box.current?.focus({ preventScroll: true }); const key = (e: KeyboardEvent) => { if (["Escape", "Enter", " "].includes(e.key)) { e.preventDefault(); close(); } }; addEventListener("keydown", key); return () => removeEventListener("keydown", key); }, [gone]);
  if (gone) return null;
  return (
    <motion.div className="ways" style={{ background }} onClick={close}>
      <motion.div ref={box} role="dialog" aria-label="What you can do here" tabIndex={-1} style={{ y }} className="outline-none"><div className="ways-box">
        <p><b>Scroll down</b> for an interactive overview of the project, the research and the fine-tuning.</p>
        <p><b>Enter the demo</b> to watch our fine-tuned Patram read a page live, with all the details.</p>
        <p className="ways-end">Click anywhere to begin</p></div></motion.div>
    </motion.div>
  );
}
