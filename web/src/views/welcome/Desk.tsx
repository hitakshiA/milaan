import { useState } from "react";
import { motion, useMotionValueEvent, useTransform, type MotionValue } from "motion/react";
import signin from "../../assets/story/desk-signin.webp";
import list from "../../assets/story/desk-list.webp";
import people from "../../assets/story/desk-people.webp";
import machine from "../../assets/story/desk-machine.webp";
import { cn } from "../../kit/cn";
import { Top } from "./charts";
import { held, out, Pin } from "./clock";
import { useWide } from "./parts";
import { Slide } from "./Whole";

/** What an office installs. It has none of the pages of this website. Photographed on a new installation by demo/desk.mjs. */
const PARTS = [
  { pic: signin, name: "It opens at the sign-in", text: "It opens in its own window like any desktop app, with a login for each staff member." },
  { pic: list, name: "Your bills, in one list", text: "Bills sort by what each waits for. Finished bills move aside; deleted ones can be restored for 30 days." },
  { pic: people, name: "You say who may do what", text: "Clerks check figures and engineers approve payments, while the history logs every change." },
  { pic: machine, name: "Status on one page", text: "See running jobs, queued bills, disk space and the last backup. Scanners can also save papers to a watched folder." },
];
const SAYS = "This website replays a previously checked bill. The installed app runs on your own computer for your own papers and staff.";
const START = 0.3, EACH = 0.4, SLIDE = 0.08, END = START + (PARTS.length - 1) * EACH;

function Shot({ s, i }: { s: MotionValue<number>; i: number }) {
  const from = START + (i - 1) * EACH, y = useTransform(s, (v) => (i ? `${((1 - out(held((v - from) / SLIDE))) * 101).toFixed(2)}%` : "0%")), dim = useTransform(s, (v) => 0.26 * held((v - from - EACH) / SLIDE));
  return <motion.div className="absolute inset-0" style={{ y }}><img src={PARTS[i]!.pic} width={2160} height={1350} loading="lazy" alt={`Installed Milaan screen: ${PARTS[i]!.name.toLowerCase()}`} className="block h-full w-full object-cover object-top" />{i < PARTS.length - 1 && <motion.span aria-hidden="true" className="absolute inset-0 bg-black" style={{ opacity: dim }} />}</motion.div>;
}
function Scene({ s, to }: { s: MotionValue<number>; to: (at: number) => void }) {
  const [n, setN] = useState(0), x = useTransform(s, (v) => `${((1 - out(held((v + 0.8) / 0.4))) * 20).toFixed(2)}vw`);
  useMotionValueEvent(s, "change", (v) => setN(Math.max(0, Math.min(PARTS.length - 1, Math.floor((v - START - SLIDE / 2) / EACH) + 1))));
  return (
    <><div className="flex min-w-0 flex-col justify-between py-[9svh]"><div><Top id="desk-h" lines={["At your", "own desk"]} className="!text-[clamp(41px,min(5vw,9.4svh),92px)]" /><p className="mt-6 max-w-[25em] font-medium">{SAYS}</p></div>
      <ol className="flex flex-col gap-[1.6svh]">{PARTS.map((p, i) => <li key={p.name}><button type="button" aria-current={i === n ? "step" : undefined} onClick={() => to(i ? START + (i - 1) * EACH + SLIDE + 0.06 : 0.02)} className={cn("block w-full text-left", i !== n && "opacity-65 hover:opacity-100")}><span className="block text-[clamp(21px,1.7vw,28px)]/[1.15] font-semibold tracking-[-0.035em]">{p.name}</span></button>
        <div hidden={i !== n}><p className="max-w-[27em] pt-1">{p.text}</p></div></li>)}</ol></div>
      <motion.div data-ui className="relative aspect-[16/10] max-h-[84svh] w-full self-center overflow-clip bg-white" style={{ x }}>{PARTS.map((p, i) => <Shot key={p.name} s={s} i={i} />)}</motion.div></>
  );
}
export function Desk() {
  const wide = useWide();
  if (wide) return <Pin screens={END} id="desk" label="desk-h" className="bg-[var(--sun)]" inner="room grid grid-cols-[minmax(0,1fr)_minmax(0,2.05fr)] gap-x-[clamp(28px,4vw,72px)]">{(s, to) => <Scene s={s} to={to} />}</Pin>;
  return <section id="desk" aria-labelledby="desk-h" className="bg-[var(--sun)] py-16"><div className="room"><Top id="desk-h" lines={["At your own desk"]} /><p className="lead mt-6 font-medium">{SAYS}</p></div>
    <ul className="mt-10 grid gap-14">{PARTS.map((p) => <li key={p.name} className="min-w-0"><Slide name={p.name} pic={p.pic} w={2160} wide="w-[760px]" alt={`Installed Milaan screen: ${p.name.toLowerCase()}`}><h3 className="text-[24px]/[1.2] font-semibold tracking-[-0.035em]">{p.name}</h3><p className="mt-1">{p.text}</p></Slide></li>)}</ul></section>;
}
