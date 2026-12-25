import { useEffect, useState } from "react";
import { motion, useReducedMotion } from "motion/react";
import { go } from "../../lib/router";
import { EXPO, fig, Head, Magnet, Paper, Ring, Tick } from "./parts";
import { called, rupees, story, unit } from "./story";

const { book, bill, line } = story.agree, built = fig(book, "total"), billed = fig(bill, "qty_this_bill"), U = unit(line.unit);
const Said = ({ k, v, on, className }: { k: string; v: string; on: boolean; className: string }) => <motion.p className={className} initial={{ opacity: 0, y: 14 }} animate={on ? { opacity: 1, y: 0 } : undefined} transition={{ duration: 0.5, ease: EXPO, delay: 0.15 }}><span className="block text-[17px]/[1.3] font-medium">{k}</span><span className="num ring-said mt-1.5 inline-block text-[clamp(22px,1.9vw,30px)]/[1.1] font-semibold tracking-[-0.03em] whitespace-nowrap">{v} {U}</span></motion.p>;

/** What it is, in one look: the site engineer's page, the contractor's page, the same figure ringed on both, and what follows from it. */
export function Meet() {
  const still = useReducedMotion(), [n, setN] = useState(still ? 3 : 0), show = (o: number) => (still ? undefined : { opacity: 0, y: o });
  useEffect(() => { if (still) return; const T = [900, 1600, 2300].map((ms, i) => setTimeout(() => setN(i + 1), ms)); return () => T.forEach(clearTimeout); }, [still]);
  return (
    <section aria-labelledby="meet-h" className="meet">
      <div className="room flex flex-col justify-center gap-9 pt-[100px] pb-12 max-[900px]:gap-7 max-[900px]:pb-10"><Head now as="h1" id="meet-h" lines={["Pay only what", "the papers prove"]} className="!text-[clamp(44px,4.8vw,100px)]" />
        <motion.p className="max-w-[29em] text-[clamp(18px,1.35vw,23px)]/[1.45]" initial={show(16)} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.7, ease: EXPO, delay: 0.3 }}>Milaan checks a contractor's bill before you pay it. It reads the engineer's handwritten measurements, the agreed prices and the bill, compares them line by line, and shows which amounts the papers support and which to hold back.</motion.p>
        <motion.div className="flex flex-wrap items-center gap-3" initial={show(16)} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.7, ease: EXPO, delay: 0.42 }}><Magnet><button type="button" className="go" onClick={() => go()}>Try it on a real bill</button></Magnet><button type="button" className="go plain" onClick={() => document.getElementById("how")?.scrollIntoView({ behavior: still ? "auto" : "smooth" })}>See how it works</button></motion.div>
        <motion.p className="max-w-[29em]" initial={show(16)} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.7, ease: EXPO, delay: 0.54 }}>The reader inside is Patram 1.5, BharatGen's open model. <button type="button" className="underline underline-offset-4" onClick={() => document.getElementById("engine")?.scrollIntoView({ behavior: still ? "auto" : "smooth" })}>See the models</button></motion.p></div>
      <div className="desk"><motion.div className="flood" aria-hidden="true" initial={false} animate={{ clipPath: `circle(${n > 2 ? 150 : 0}% at 60% 50%)` }} transition={{ duration: 1.1, ease: EXPO }} />
        <motion.div className="site" initial={still ? false : { y: "-70vh", rotate: -5 }} animate={{ y: 0, rotate: 0 }} transition={{ duration: 1.1, ease: EXPO, delay: 0.1 }}><Paper first of={book} name="measurement book" alt={`A page of the site engineer's measurement book, written by hand. For the windows it says ${built.text} ${U} in total.`}><Ring at={built.at} on={n > 0} /><motion.i className="wire" style={{ left: `${built.at[0] + built.at[2] * 1.2}%`, width: `calc(${103 - built.at[0] - built.at[2] * 1.2}% + 1.5vw)`, top: `${built.at[1] + built.at[3] / 2}%`, originX: 0 }} initial={{ scaleX: 0 }} animate={{ scaleX: n > 0 ? 1 : 0 }} transition={{ duration: 0.45, ease: EXPO, delay: 0.1 }} /></Paper></motion.div>
        <Said k="Measured on site" v={built.text} on={n > 0} className="said-site" />
        <motion.div className="claim" initial={still ? false : { y: "70vh", rotate: 5 }} animate={{ y: 0, rotate: 0 }} transition={{ duration: 1.1, ease: EXPO, delay: 0.24 }}><Paper first of={bill} name="contractor's bill" alt={`The contractor's printed bill. For the same windows it claims ${line.claimed_qty} ${U}.`}><Ring at={billed.at} on={n > 1} by={0.6} />
          <motion.i className="wire up" style={{ left: `${billed.at[0] + billed.at[2] / 2}%`, top: "57.6%", height: "4.6%", originY: 0 }} initial={{ scaleY: 0 }} animate={{ scaleY: n > 1 ? 1 : 0 }} transition={{ duration: 0.18, delay: 0.1 }} /><motion.i className="wire" style={{ left: `${billed.at[0] + billed.at[2] / 2}%`, width: `${103 - billed.at[0] - billed.at[2] / 2}%`, top: "62.2%", originX: 0 }} initial={{ scaleX: 0 }} animate={{ scaleX: n > 1 ? 1 : 0 }} transition={{ duration: 0.4, ease: EXPO, delay: 0.26 }} /></Paper></motion.div>
        <Said k="On the bill" v={line.claimed_qty} on={n > 1} className="said-claim" />
        <motion.div className="verdict" initial={still ? false : { opacity: 0, y: 22 }} animate={n > 2 ? { opacity: 1, y: 0 } : undefined} transition={{ duration: 0.6, ease: EXPO, delay: 0.25 }}><p className="text-[17px]/[1.3] font-medium">{called(line)}</p><p className="mt-2 flex items-center gap-3 text-[clamp(24px,2vw,32px)]/[1.1] font-semibold tracking-[-0.035em] whitespace-nowrap"><Tick on={n > 2} delay={0.6} size={32} />They match</p><p className="num mt-1 text-[clamp(24px,2vw,32px)]/[1.1] font-semibold tracking-[-0.035em] whitespace-nowrap">Rs {rupees(line.payable_amount)}</p><p className="mt-0.5 text-[17px]/[1.3] font-medium">backed by the papers</p></motion.div>
      </div>
    </section>
  );
}
