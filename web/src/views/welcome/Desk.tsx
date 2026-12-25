import { useState, type ReactNode } from "react";
import { motion, useMotionValueEvent, useTransform, type MotionValue } from "motion/react";
import signin from "../../assets/story/desk-signin.webp";
import list from "../../assets/story/desk-list.webp";
import people from "../../assets/story/desk-people.webp";
import machine from "../../assets/story/desk-machine.webp";
import { cn } from "../../kit/cn";
import { Top } from "./charts";
import { held, out, Pin } from "./clock";
import { useSmall, useWide } from "./parts";
import { Rows, Shot, Slide } from "./Whole";

/** What an office installs. It has none of the pages of this website. Photographed on a new installation by demo/desk.mjs. */
const PARTS = [
  { pic: signin, name: "It opens at the sign-in", text: "It opens in its own window like any desktop app, with a login for each staff member." },
  { pic: list, name: "Your bills, in one list", text: "Bills are sorted by what they are waiting for. Finished ones move aside, and deleted ones can be brought back for 30 days." },
  { pic: people, name: "You say who may do what", text: "Clerks read figures, engineers approve payments, and the history keeps every change." },
  { pic: machine, name: "Status on one page", text: "See which jobs are running, how many wait, how much disk space is left and when the last backup was made. A scanner can save papers straight into a folder that Milaan watches." },
];
const SAYS = "This website plays back a bill that was checked earlier. The app you install runs on your own computer, with your own papers and staff.";
const START = 0.3, EACH = 0.4, SLIDE = 0.08, END = START + (PARTS.length - 1) * EACH;


function Scene({ s, to }: { s: MotionValue<number>; to: (at: number) => void }) {
  const [n, setN] = useState(0), x = useTransform(s, (v) => `${((1 - out(held((v + 0.8) / 0.4))) * 20).toFixed(2)}vw`);
  useMotionValueEvent(s, "change", (v) => setN(Math.max(0, Math.min(PARTS.length - 1, Math.floor((v - START - SLIDE / 2) / EACH) + 1))));
  return (
    <><div className="flex min-w-0 flex-col justify-between py-[9svh]"><div><Top id="desk-h" lines={["At your", "own desk"]} className="!text-[clamp(41px,min(5vw,9.4svh),92px)]" /><p className="mt-6 max-w-[25em] font-medium">{SAYS}</p></div>
      <ol className="flex flex-col gap-[1.6svh]">{PARTS.map((p, i) => <li key={p.name}><button type="button" aria-current={i === n ? "step" : undefined} onClick={() => to(i ? START + (i - 1) * EACH + SLIDE + 0.06 : 0.02)} className={cn("block w-full text-left", i !== n && "opacity-65 hover:opacity-100")}><span className="block text-[clamp(21px,1.7vw,28px)]/[1.15] font-semibold tracking-[-0.035em]">{p.name}</span></button>
        <div hidden={i !== n}><p className="max-w-[27em] pt-1">{p.text}</p></div></li>)}</ol></div>
      <motion.div data-ui className="relative aspect-[16/10] max-h-[84svh] w-full self-center overflow-clip" style={{ x }}>{PARTS.map((p, i) => <Shot key={p.name} s={s} i={i} n={PARTS.length} first={START} each={EACH} long={SLIDE} pic={p.pic} w={2160} h={1350} alt={`Installed Milaan screen: ${p.name.toLowerCase()}`} />)}</motion.div></>
  );
}
export function Desk() {
  const wide = useWide(), small = useSmall(), slide = (p: (typeof PARTS)[number], under: ReactNode) => <Slide name={p.name} pic={p.pic} w={2160} wide="w-[760px]" alt={`Installed Milaan screen: ${p.name.toLowerCase()}`}>{under}</Slide>;
  if (wide) return <Pin screens={END} id="desk" label="desk-h" className="bg-[var(--sun)]" inner="room grid grid-cols-[minmax(0,1fr)_minmax(0,2.05fr)] gap-x-[clamp(28px,4vw,72px)]">{(s, to) => <Scene s={s} to={to} />}</Pin>;
  return <section id="desk" aria-labelledby="desk-h" className="bg-[var(--sun)] py-16 max-[900px]:py-11"><div className="room"><Top id="desk-h" lines={["At your own desk"]} /><p className="lead mt-6 font-medium max-[900px]:mt-4">{SAYS}</p></div>
    {small ? <Rows of={PARTS.map((p) => ({ name: p.name, body: slide(p, <p>{p.text}</p>) }))} /> : <ul className="mt-10 grid gap-14">{PARTS.map((p) => <li key={p.name} className="min-w-0">{slide(p, <><h3 className="text-[24px]/[1.2] font-semibold tracking-[-0.035em]">{p.name}</h3><p className="mt-1">{p.text}</p></>)}</li>)}</ul>}</section>;
}
