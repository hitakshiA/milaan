import { motion, useMotionValueEvent, useScroll, useTransform } from "motion/react";
import { useEffect, useRef, useState } from "react";
import { go } from "../../lib/router";
import { ArrowDown, ArrowRight, X } from "../../ui/icons";
import { wake } from "../LiveView";

const KEY = "milaan.met";
/** What a visitor is told when the page opens: scroll, and the page explains the project, or go into the demo and use it. It lies over the page and leaves with the first scroll, so whoever just scrolls has already chosen. */
export function Ways() {
  const { scrollY } = useScroll(), [gone, setGone] = useState(() => !!sessionStorage.getItem(KEY) || scrollY.get() > 80 || Number(history.state?.y) > 80), box = useRef<HTMLDivElement>(null), far = useTransform(scrollY, (v) => Math.min(1, v / (innerHeight * 0.32))), y = useTransform(far, (v) => `${v * -78}svh`), background = useTransform(far, (v) => `rgb(13 13 13 / ${0.62 * (1 - v)})`), down = useTransform(scrollY, [0, 200], [0, 40]);
  const close = () => { sessionStorage.setItem(KEY, "1"); setGone(true); };
  useMotionValueEvent(far, "change", (v) => { if (v >= 1) close(); });
  useEffect(() => { const t = setTimeout(wake, 1500); return () => clearTimeout(t); }, []);
  useEffect(() => { if (gone) return; box.current?.focus({ preventScroll: true }); const key = (e: KeyboardEvent) => { if (e.key === "Escape") close(); }; addEventListener("keydown", key); return () => removeEventListener("keydown", key); }, [gone]);
  if (gone) return null;
  return (
    <motion.div className="ways" style={{ background }} onClick={close}>
      <motion.div ref={box} role="dialog" aria-label="Two ways to see Milaan" tabIndex={-1} style={{ y }} className="outline-none"><div className="ways-box">
        <button type="button" onClick={() => { close(); scrollTo({ top: innerHeight * 0.92, behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" }); }} className="bg-[var(--night)] text-white hover:bg-[#262626]"><motion.span style={{ y: down }} className="arrow"><ArrowDown weight="bold" aria-hidden="true" /></motion.span><span><b>Scroll down</b><span>for an interactive overview of the project, the research and the fine-tuning</span></span></button>
        <button type="button" onClick={() => { close(); go("live"); }} className="bg-[var(--mint)] text-[var(--night)] hover:bg-[#a5e2b6]"><span className="arrow"><ArrowRight weight="bold" aria-hidden="true" /></span><span><b>Enter the demo</b><span>for the live demo on a graphics card and all the details</span></span></button>
        <button type="button" aria-label="Close" onClick={close} className="shut"><X size={20} weight="bold" aria-hidden="true" /></button></div></motion.div>
    </motion.div>
  );
}
