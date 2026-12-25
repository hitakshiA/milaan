import { useEffect, useRef, useState } from "react";
import { motion, useMotionValueEvent, useTransform, type MotionValue } from "motion/react";
import road from "../../assets/story/road.webp";
import site from "../../assets/story/site.webp";
import trucks from "../../assets/story/trucks.webp";
import office from "../../assets/story/office.webp";
import { cn } from "../../kit/cn";
import { amount } from "../../lib/format";
import { Top, Up } from "./charts";
import { held, Pin } from "./clock";
import { useWide } from "./parts";
import { called, rupees, story, unit, WORD } from "./story";

const WHO = [
  { name: "Public works", text: "City, road and school departments pay hundreds of small contractors. With Milaan they can check every bill in full instead of only a few.", pic: road, alt: "Two road rollers behind barrier tape on a road being laid in Kolhapur" },
  { name: "Builders", text: "Developers and project managers can compare each contractor's bill with what was built, before the payment goes out.", pic: site, alt: "Two workers on the roof of a house under construction" },
  { name: "Factories", text: "Goods that leave by road are billed by the transporter. Milaan compares each trip with its lorry receipt and the agreed price for the route.", pic: trucks, alt: "A long line of lorries parked beside a highway" },
  { name: "Auditors", text: "Open any figure and see the page it came from, who confirmed it and when. Nothing has to be looked up in the store room.", pic: office, alt: "Steel shelves packed with bound files in a government office in Nagpur" },
];
const EACH = 0.34, TURN = 0.12, step = (v: number, i: number) => (i ? held((v - i * EACH + TURN) / TURN) : 1), weight = (v: number, i: number) => { const x = step(v, i) * (i < WHO.length - 1 ? 1 - step(v, i + 1) : 1); return x * x * (3 - 2 * x); };
/** One trade: its picture opens as the scroll reaches it, and its words are there as soon as they have room. */
function Trade({ s, i, now, go }: { s: MotionValue<number>; i: number; now: boolean; go: () => void }) {
  const w = WHO[i]!, text = useRef<HTMLParagraphElement>(null), [tall, setTall] = useState(110), k = useTransform(s, (v) => weight(v, i)), flexGrow = useTransform(k, (v) => 1 + 2.6 * v), y = useTransform(k, (v) => (1 - v) * tall), opacity = useTransform(k, (v) => (v > 0.88 ? 1 : 0)), scale = useTransform(k, (v) => 1.12 - 0.12 * v);
  useEffect(() => { const e = text.current; if (!e) return; const o = new ResizeObserver(() => setTall(e.offsetHeight + 10)); o.observe(e); return () => o.disconnect(); }, []);
  return <motion.li className="relative min-w-0 basis-0 overflow-clip" style={{ flexGrow }}><motion.div className="photo absolute inset-0" style={{ scale }}><img src={w.pic} alt={w.alt} loading="lazy" className="h-full w-full object-cover" /></motion.div>
    <motion.div className="absolute inset-x-0 bottom-0 bg-[var(--night)] px-7 pt-6 pb-6 max-[1200px]:px-4" style={{ y }}><h3 className="text-[clamp(22px,2vw,32px)]/[1.1] font-semibold tracking-[-0.035em] whitespace-nowrap">{w.name}</h3><motion.p ref={text} className="w-[min(36em,42vw)] pt-2.5" style={{ opacity }}>{w.text}</motion.p></motion.div>
    <button type="button" aria-expanded={now} onClick={go} className="absolute inset-0"><span className="sr-only">{w.name}</span></button></motion.li>;
}
function Trades({ s, to }: { s: MotionValue<number>; to: (v: number) => void }) {
  const [n, setN] = useState(0); useMotionValueEvent(s, "change", (v) => setN(Math.max(0, Math.min(WHO.length - 1, Math.floor((v + TURN / 2) / EACH)))));
  return <ul className="flex min-h-0 flex-1 gap-1.5">{WHO.map((w, i) => <Trade key={w.name} s={s} i={i} now={i === n} go={() => to(i * EACH + 0.1)} />)}</ul>;
}
/** Four trades, four photographs. */
export function People() {
  const wide = useWide();
  if (wide) return <Pin screens={(WHO.length - 1) * EACH + 0.25} id="who" label="who-h" className="dark bg-[var(--pine)] text-white" inner="flex flex-col gap-[5svh] pt-[10svh]">{(s, to) => <><div className="room"><Top id="who-h" lines={["For everyone who checks bills"]} className="!text-[clamp(41px,5.2vw,98px)]" /></div><Trades s={s} to={to} /></>}</Pin>;
  return <section id="who" aria-labelledby="who-h" className="dark bg-[var(--pine)] pt-16 text-white max-[900px]:pt-11"><div className="room"><Top id="who-h" lines={["For everyone who", "checks bills"]} /></div>
    <ul className="mt-10 grid grid-cols-2 gap-1.5 max-[900px]:mt-7 max-[900px]:grid-cols-1">{WHO.map((w) => <li key={w.name} className="flex flex-col max-[900px]:grid max-[900px]:grid-cols-[36%_1fr]"><div className="photo relative"><img src={w.pic} alt={w.alt} loading="lazy" className="block aspect-[4/3] w-full object-cover max-[900px]:absolute max-[900px]:inset-0 max-[900px]:h-full max-[900px]:aspect-auto" /></div><div className="room flex-1 bg-[var(--night)] pt-6 pb-10 max-[900px]:px-4 max-[900px]:py-5"><Up><h3 className="text-[26px]/[1.1] font-semibold tracking-[-0.035em]">{w.name}</h3><p className="mt-2.5">{w.text}</p></Up></div></li>)}</ul></section>;
}

const TOLD = { pay: "Backed by the papers", hold: "On hold", ask: "Needs a person" }, TINT = { pay: "bg-[var(--mint)]", hold: "bg-[var(--pink)]", ask: "bg-[var(--sun)]" };
const SHOWN = ["9", "19", "20", "22", "26"].map((n) => story.lines.find((l) => l.item_no === n)!).filter(Boolean);
const ALSO = [
  ["Every decision is on record", "The record shows who read each figure, who approved a payment and why. If somebody changes it later, that is noticed."],
  ["A clerk answers, an engineer decides", "Each person has their own role. Only an engineer can release money that is on hold."],
  ["It checks itself", "Two people read a few accepted figures again, picked by chance. If too many are wrong, Milaan stops accepting figures by itself."],
  ["A list for the site visit", "It shows what to measure again, with the largest amounts first."],
  ["Connects to your software", "Your own system can send papers and fetch the results through an API."],
  ["Runs in your own building", "One computer with a graphics card is enough, and your papers never leave the building."],
] as const;
/** What an office takes away from a checked bill: the table, the letter, and the rest of the day's work. */
export function Office() {
  return (
    <section id="office" aria-labelledby="office-h" className="bg-[var(--paper)]"><div className="room pt-[clamp(72px,12svh,130px)] pb-[clamp(72px,12svh,130px)] max-[900px]:py-11"><Top id="office-h" lines={["What your", "team gets"]} />
      <div className="mt-[7svh] grid grid-cols-12 items-start gap-x-6 gap-y-14 max-[900px]:mt-7 max-[900px]:gap-y-9"><div className="col-span-7 max-[1200px]:col-span-12"><Up><h3 className="text-[clamp(24px,2vw,32px)]/[1.15] font-semibold tracking-[-0.035em]">The checked bill, in Excel</h3><p className="mt-2 max-w-[34em]">Every line with its result, the amount backed by the papers and the reason.</p></Up>
        <Up i={1} className="mt-6"><div data-ui className="bg-[#efefef] p-2"><table className="w-full bg-white text-left text-[16px] max-[640px]:block"><caption className="sr-only">Five lines of the checked bill</caption><thead className="max-[640px]:sr-only"><tr className="text-[15px]">{["Item", "Work", "Billed, Rs", "Result", "Backed, Rs"].map((h, i) => <th key={h} scope="col" className={cn("px-4 py-3 font-medium whitespace-nowrap", (i === 2 || i === 4) && "text-right")}>{h}</th>)}</tr></thead>
          <tbody className="max-[640px]:block">{SHOWN.map((l) => { const w = WORD[l.result]!; return <tr key={l.item_no} className="odd:bg-[#f7f7f7] max-[640px]:grid max-[640px]:grid-cols-[auto_1fr_1fr] max-[640px]:gap-y-1 max-[640px]:px-3 max-[640px]:py-3 max-[640px]:[&>td]:p-0"><td className="num px-4 py-3 max-[640px]:w-9">{l.item_no}</td><td className="px-4 py-3 max-[640px]:col-span-2 max-[640px]:font-semibold">{called(l)}</td>
            <td className="num px-4 py-3 text-right max-[640px]:order-1 max-[640px]:col-start-2 max-[640px]:text-left"><span className="block text-[15px] min-[641px]:hidden">Billed, Rs </span>{amount(l.claimed_amount).replace(/\.00$/, "")}</td><td className="px-4 py-3 max-[640px]:col-span-2 max-[640px]:col-start-2"><span className={cn("inline-block px-2.5 py-0.5 font-semibold whitespace-nowrap", TINT[w])}>{TOLD[w]}</span></td><td className="num px-4 py-3 text-right font-semibold max-[640px]:order-1 max-[640px]:text-left"><span className="block text-[15px] font-normal min-[641px]:hidden">Backed, Rs </span>{l.payable_amount === null ? "" : rupees(l.payable_amount)}</td></tr>; })}</tbody></table></div></Up></div>
        <div className="col-span-5 max-[1200px]:col-span-12"><Up i={1}><h3 className="text-[clamp(24px,2vw,32px)]/[1.15] font-semibold tracking-[-0.035em]">A letter to the contractor</h3><p className="mt-2 max-w-[34em]">It explains every amount that is on hold. You read it and send it yourself.</p></Up>
          <Up i={3} y={60} className="mt-6"><div data-ui className="bg-[var(--pink)] p-7 max-[900px]:p-5"><p className="font-semibold">Item {story.clash.line.item_no}, {called(story.clash.line)}: {story.clash.held.replace(/\.00$/, "").replace("Rs ", "Rs\u00a0")} on hold</p><p className="mt-3">{story.clash.why.replace(/\b(Cum|Sqm)\b/g, (u) => unit(u))}</p><p className="mt-3">{story.clash.ends.replace(", for each line above", "")}</p></div></Up></div></div>
      <dl className="mt-[9svh] grid grid-cols-3 gap-x-10 gap-y-10 max-[1000px]:grid-cols-2 max-[900px]:mt-10 max-[900px]:gap-y-5 max-[600px]:grid-cols-1">{ALSO.map(([k, v], i) => <Up key={k} i={i % 3}><dt className="text-[clamp(22px,1.8vw,28px)]/[1.15] font-semibold tracking-[-0.035em]">{k}</dt><dd className="mt-2 max-w-[28em] max-[900px]:mt-1">{v}</dd></Up>)}</dl></div>
    </section>
  );
}
