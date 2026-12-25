import { useEffect, useRef, useState, type ReactNode } from "react";
import { motion, useMotionValueEvent, useTransform, type MotionValue } from "motion/react";
import { cn } from "../../kit/cn";
import papers from "../../assets/story/app-papers.webp";
import result from "../../assets/story/app-result.webp";
import proof from "../../assets/story/app-proof.webp";
import question from "../../assets/story/app-question.webp";
import ask from "../../assets/story/app-ask.webp";
import { go } from "../../lib/router";
import { ArrowLeft, ArrowRight } from "../../ui/icons";
import { Top, Up } from "./charts";
import { held, out, Pin } from "./clock";
import { useWide } from "./parts";

/** The product as it is, photographed on a real bill (demo/shots.mjs takes these pictures again). */
const SCREENS = [
  { pic: papers, name: "Every paper in its place", text: "The pages came in mixed up. Now they are straight and sorted by kind." },
  { pic: result, name: "The answer comes first", text: "See what the papers support, what to hold back and what needs a person." },
  { pic: proof, name: "Every amount shows its proof", text: "Pages open side by side, linking each figure directly to its reason." },
  { pic: question, name: "It asks when it can't be sure", text: "You see the handwriting on the page and type what it says." },
  { pic: ask, name: "Ask your questions", text: "Ask in fourteen languages. The page with the answer opens beside it." },
];
const OPEN = 0.4, EACH = 0.4, SLIDE = 0.08, END = OPEN + SCREENS.length * EACH - SLIDE;
function Shot({ s, i }: { s: MotionValue<number>; i: number }) {
  const from = OPEN + i * EACH - SLIDE, y = useTransform(s, (v) => (i ? `${((1 - out(held((v - from) / SLIDE))) * 101).toFixed(2)}%` : "0%")), dim = useTransform(s, (v) => 0.3 * held((v - from - EACH) / SLIDE));
  return <motion.div className="absolute inset-0" style={{ y }}><img src={SCREENS[i]!.pic} width={2400} height={1350} loading="lazy" alt={`Milaan: ${SCREENS[i]!.name.toLowerCase()}. ${SCREENS[i]!.text}`} className="block h-full w-full object-cover object-top" /><motion.span aria-hidden="true" className="absolute inset-0 bg-black" style={{ opacity: dim }} /></motion.div>;
}
function Scene({ s }: { s: MotionValue<number> }) {
  const [n, setN] = useState(0), p = useTransform(s, (v) => held(v / OPEN)), width = useTransform(p, (v) => `min(${52 + 48 * v}vw, ${(1.7778 * (56 + 34 * v)).toFixed(2)}svh)`), top = useTransform(p, (v) => `${(32 * (1 - v)).toFixed(2)}svh`), up = useTransform(p, (v) => `${(-32 * v).toFixed(2)}svh`), foot = useTransform(p, (v) => `${(100 * (1 - held((v - 0.7) / 0.3))).toFixed(2)}%`);
  useMotionValueEvent(s, "change", (v) => setN(Math.max(0, Math.min(SCREENS.length - 1, Math.floor((v - OPEN + SLIDE / 2) / EACH)))));
  return <><motion.div className="room pt-[11svh] text-center" style={{ y: up }}><Top id="whole-h" lines={["The whole bill on one screen"]} className="!text-[clamp(41px,5.6vw,100px)]" /></motion.div>
    <motion.div data-ui className="absolute left-1/2 aspect-[16/9] overflow-clip" style={{ width, top, x: "-50%" }}>{SCREENS.map((k, i) => <Shot key={k.name} s={s} i={i} />)}</motion.div>
    <motion.div className="room absolute inset-x-0 bottom-0 flex h-[10svh] items-center justify-between gap-8 bg-[var(--night)]" style={{ y: foot }}><p className="flex flex-wrap items-baseline gap-x-5"><span className="text-[clamp(20px,1.7vw,28px)]/[1.2] font-semibold tracking-[-0.035em]">{SCREENS[n]!.name}</span><span className="text-[17px]/[1.4] max-[1100px]:hidden">{SCREENS[n]!.text}</span></p><button type="button" className="go sm light" onClick={() => go()}>Open it</button></motion.div></>;
}
/** A screen of the app is too fine for a phone at full width, so it slides sideways in a box of its own. The line under it says so and shows which part is seen. */
export function Slide({ name, pic, w, alt, wide, children }: { name: string; pic: string; w: number; alt: string; wide: string; children: ReactNode }) {
  const at = useRef<HTMLDivElement>(null), [seen, setSeen] = useState([0, 100]), more = seen[1] < 99, look = () => { const e = at.current; if (e) setSeen([(e.scrollLeft / e.scrollWidth) * 100, (e.clientWidth / e.scrollWidth) * 100]); };
  useEffect(() => { const o = new ResizeObserver(look); o.observe(at.current!); return () => o.disconnect(); }, []);
  return <><Up className="room"><div ref={at} data-ui className="overflow-x-auto [scrollbar-width:none] [&::-webkit-scrollbar]:hidden" tabIndex={more ? 0 : undefined} role={more ? "region" : undefined} aria-label={more ? name : undefined} onScroll={look}><img src={pic} width={w} height={1350} loading="lazy" alt={alt} className={cn("h-auto max-w-none", wide)} style={{ minWidth: `min(100%, ${Math.round((82 * w) / 1350)}svh)` }} /></div>
    {more && <p className="small mt-3 flex items-center gap-2.5" aria-hidden="true"><ArrowLeft size={18} weight="bold" /><span className="shrink-0">Slide the picture</span><ArrowRight size={18} weight="bold" /><span className="relative ml-2 h-1 flex-1 bg-current/20"><i className="absolute inset-y-0 bg-current" style={{ left: `${seen[0]}%`, width: `${seen[1]}%` }} /></span></p>}</Up><div className="room mt-5">{children}</div></>;
}
/** From a window to the whole screen, after Motion Prompt #152. Then one screen of the product slides over the other. */
export function Whole() {
  const wide = useWide();
  if (wide) return <Pin screens={END} label="whole-h" className="dark bg-[var(--night)] text-white">{(s) => <Scene s={s} />}</Pin>;
  return <section aria-labelledby="whole-h" className="dark bg-[var(--night)] py-16 text-white"><div className="room"><Top id="whole-h" lines={["The whole bill", "on one screen"]} /></div>
    <ul className="mt-10 grid gap-14">{SCREENS.map((k) => <li key={k.name} className="min-w-0"><Slide name={k.name} pic={k.pic} w={2400} wide="w-[860px]" alt={`Milaan: ${k.name.toLowerCase()}`}><h3 className="text-[24px]/[1.2] font-semibold tracking-[-0.035em]">{k.name}</h3><p className="mt-1">{k.text}</p></Slide></li>)}</ul></section>;
}
