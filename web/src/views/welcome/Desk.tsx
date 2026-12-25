import { useState } from "react";
import { motion, useMotionValueEvent, useTransform, type MotionValue } from "motion/react";
import signin from "../../assets/story/desk-signin.webp";
import list from "../../assets/story/desk-list.webp";
import people from "../../assets/story/desk-people.webp";
import machine from "../../assets/story/desk-machine.webp";
import { cn } from "../../kit/cn";
import { held, out, Pin } from "./clock";
import { Head, Rise, useWide } from "./parts";

/** What an office installs. It has none of the pages of this website. Photographed on a new installation by demo/desk.mjs. */
const PARTS = [
  { pic: signin, name: "It opens at the sign-in", text: "It opens in its own window like any desktop app, with a login for each staff member." },
  { pic: list, name: "Your bills, in one list", text: "Bills sort by what each waits for. Finished bills move aside; deleted ones can be restored for 30 days." },
  { pic: people, name: "You say who may do what", text: "Clerks check figures and engineers approve payments, while the history logs every change." },
  { pic: machine, name: "Status on one page", text: "See running jobs, queued bills, disk space and the last backup. Scanners can also save papers to a watched folder." },
];
const SAYS = "This website replays a previously checked bill. The installed app runs on your own computer for your own papers and staff.";
const START = 0.35, EACH = 0.6, SLIDE = 0.34, END = START + (PARTS.length - 1) * EACH + 0.35;

function Shot({ s, i }: { s: MotionValue<number>; i: number }) {
  const from = START + (i - 1) * EACH + 0.12, y = useTransform(s, (v) => (i ? `${((1 - out(held((v - from) / SLIDE))) * 101).toFixed(2)}%` : "0%")), dim = useTransform(s, (v) => 0.26 * held((v - from - EACH) / SLIDE));
  return <motion.div className="absolute inset-0" style={{ y }}><img src={PARTS[i]!.pic} width={2160} height={1350} loading="lazy" alt={`Installed Milaan screen: ${PARTS[i]!.name.toLowerCase()}`} className="block h-full w-full object-cover object-top" />{i < PARTS.length - 1 && <motion.span aria-hidden="true" className="absolute inset-0 bg-black" style={{ opacity: dim }} />}</motion.div>;
}
function Scene({ s, to }: { s: MotionValue<number>; to: (at: number) => void }) {
  const [n, setN] = useState(0), x = useTransform(s, (v) => `${((1 - out(held((v + 0.75) / 0.85))) * 34).toFixed(2)}vw`);
  useMotionValueEvent(s, "change", (v) => setN(Math.max(0, Math.min(PARTS.length - 1, Math.floor((v - START - 0.12 - SLIDE / 2) / EACH) + 1))));
  return (
    <><div className="flex min-w-0 flex-col justify-between py-[9svh]"><div><Head id="desk-h" lines={["At your", "own desk"]} className="!text-[clamp(41px,min(5vw,9.4svh),92px)]" /><p className="mt-6 max-w-[25em] font-medium">{SAYS}</p></div>
      <ol className="flex flex-col gap-[1.6svh]">{PARTS.map((p, i) => <li key={p.name}><button type="button" aria-current={i === n ? "step" : undefined} onClick={() => to(i ? START + (i - 1) * EACH + 0.12 + SLIDE : 0.02)} className={cn("block w-full text-left transition-opacity duration-200", i === n ? "" : "opacity-55 hover:opacity-100")}><span className="block text-[clamp(21px,1.7vw,28px)]/[1.15] font-semibold tracking-[-0.035em]">{p.name}</span></button>
        <div className={cn("grid transition-[grid-template-rows] duration-300", i === n ? "grid-rows-[1fr]" : "grid-rows-[0fr]")}><p className={cn("min-h-0 max-w-[27em] overflow-hidden", i !== n && "invisible")}><span className="block pt-1">{p.text}</span></p></div></li>)}</ol></div>
      <motion.div data-ui className="relative aspect-[16/10] max-h-[84svh] w-full self-center overflow-clip bg-white" style={{ x }}>{PARTS.map((p, i) => <Shot key={p.name} s={s} i={i} />)}</motion.div></>
  );
}
export function Desk() {
  const wide = useWide();
  if (wide) return <Pin screens={END} id="desk" label="desk-h" className="bg-[var(--sun)]" inner="room grid grid-cols-[minmax(0,1fr)_minmax(0,2.05fr)] gap-x-[clamp(28px,4vw,72px)]">{(s, to) => <Scene s={s} to={to} />}</Pin>;
  return <section id="desk" aria-labelledby="desk-h" className="bg-[var(--sun)] py-16"><div className="room"><Head id="desk-h" lines={["At your own desk"]} /><p className="lead mt-6 font-medium">{SAYS}</p></div>
    <ul className="mt-10 grid gap-12">{PARTS.map((p) => <li key={p.name} className="min-w-0"><Rise><div data-ui className="overflow-x-auto pl-[var(--edge)]" tabIndex={0} role="region" aria-label={p.name}><img src={p.pic} width={2160} height={1350} loading="lazy" alt={`Installed Milaan screen: ${p.name.toLowerCase()}`} className="h-auto w-[760px] max-w-none" /></div></Rise><div className="room mt-4"><h3 className="text-[24px]/[1.2] font-semibold tracking-[-0.035em]">{p.name}</h3><p className="mt-1">{p.text}</p></div></li>)}</ul></section>;
}
