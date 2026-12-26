import { useRef, type ReactNode } from "react";
import { motion, useTransform } from "motion/react";
import { cn } from "../../kit/cn";
import { held, Move, out, Pin, Runs, useClock, useOwn } from "./clock";
import { Art, Sign, type Verdict } from "./layers";
import { Head, Paper, Ring, useWide } from "./parts";
import type { At } from "./story";

/* The practice bill in demo/papers/freight, as Milaan checks it (samples/samples.json, "freight"). The amounts are the ones the product shows, and demo/key/key.json has the same. */
const BILL = { image: "fr-bill.webp", w: 1384, h: 1964 }, SLIP = { w: 1284, h: 884 };
/** Where a line of the bill stands on its page. */
const line = (n: number): At => [5.3, 21.75 + (n - 1) * 2.84, 89.4, 2.84];
interface Found { of: Verdict; big: string; title: string; text: string; rows: [number, "sun" | "pink"][]; paper: { image: string; w: number; h: number; name: string; alt: string; at: At; className: string; turn: number } }
const FOUND: Found[] = [
  { of: "hold", big: "Rs 13,350.40", title: "One trip is billed twice", text: "Lines 5 and 7 both name receipt 3096.", rows: [[5, "sun"], [7, "pink"]],
    paper: { ...SLIP, image: "fr-3096.webp", name: "lorry receipt 3096", alt: "Pink lorry receipt number 3096, filled in by hand", at: [9, 15.5, 11, 8.5], className: "slip-a", turn: 4 } },
  { of: "hold", big: "Rs 1,280.00", title: "The weight is too high", text: "The bill says 16.250 tonnes. The receipt says 14.250.", rows: [[1, "pink"]],
    paper: { ...SLIP, image: "fr-3081.webp", name: "lorry receipt 3081", alt: "Lorry receipt number 3081, filled in by hand, weight 14.250 tonnes", at: [70, 52, 15, 9], className: "slip-b", turn: -3 } },
  { of: "hold", big: "Rs 5,603.20", title: "The rate is too high", text: "Billed at Rs 815 a tonne. The agreed rate for that town is Rs 475.", rows: [[3, "pink"]],
    paper: { w: 1390, h: 1973, image: "fr-rates.webp", name: "rate contract", alt: "The rate contract with four towns and their rates", at: [9, 27.6, 82.5, 2.9], className: "slip-c", turn: 2 } },
];

/** A line of the bill is marked with a felt pen. */
function Mark({ at: [x, y, w, h], colour, when }: { at: At; colour: string; when: [number, number] }) {
  const c = useClock()!, width = useTransform(c, (v) => `${(w * out(held((v - when[0]) / (when[1] - when[0])))).toFixed(2)}%`);
  return <motion.i aria-hidden="true" className="absolute mix-blend-multiply" style={{ left: `${x}%`, top: `${y}%`, height: `${h}%`, width, background: colour }} />;
}
const Card = ({ of, big, title, text }: { of: Verdict; big: string; title: string; text: ReactNode }) => (
  <div className="card grid gap-3 p-[clamp(18px,1.9vw,28px)]">
    <p className="flex items-center gap-4 text-[clamp(21px,1.7vw,28px)]/[1.15] font-semibold tracking-[-0.035em]"><Sign of={of} size={40} />{title}</p>
    <p className="num text-[clamp(34px,3.5vw,58px)]/[1] font-semibold tracking-[-0.055em]">{big}</p>
    <p className="max-w-[30em]">{text}</p>
  </div>
);
const END = <>That is Rs 20,233.60 less than the bill asked for. A person helped by reading three unclear spots.</>;
const HEAD = ["One lorry bill,", "three mistakes"];
const NOTE = "We made up these papers, so we know every mistake in them.";

function Lorry() {
  const c = useClock()!, x = useTransform(c, (v) => `${(24 - 34 * held((v + 0.6) / 4.2)).toFixed(2)}vw`);
  return <motion.div className="lorry" style={{ x }} aria-hidden="true"><Art name="lorry" wide="24vw" /></motion.div>;
}
/** One bill, checked while the page is scrolled: a line is marked, the paper that proves it comes in, and the card says what is wrong. */
export function Example() {
  const wide = useWide(1000, 660);
  return wide ? (
    <Pin screens={3.6} id="example" label="example-h" className="bench" inner="room">
      {() => (
        <div className="grid h-full grid-cols-[minmax(0,5fr)_minmax(0,7fr)] gap-x-[4vw]">
          <div className="relative flex flex-col pt-[8svh]">
            <Head id="example-h" lines={HEAD} when={[-0.7, -0.3]} className="!text-[clamp(41px,min(4.7vw,9svh),88px)]" />
            <p className="small mt-3">{NOTE}</p>
            <div className="deck mt-[3.5svh]">
              {FOUND.map((f, i) => <Move key={f.title} when={[i * 0.9 + 0.1, i * 0.9 + 0.45]} y="70svh" fade={false} className="deck-card" style={{ top: i * 26, left: i * 14 }}><Card {...f} /></Move>)}
              <Move when={[2.85, 3.2]} y="70svh" fade={false} className="deck-card" style={{ top: 78, left: 42 }}><Card of="pay" title="You pay" big="Rs 61,589.50" text={END} /></Move>
            </div>
            <Lorry />
          </div>
          <div className="relative">
            <Move when={[-0.8, -0.2]} y={120} turn={-4} fade={false} className="bill"><Paper of={BILL} name="bill" alt="The whole bill: seven trips, Rs 81,823.10" className="-rotate-[1.2deg]" wide="40vw">
              {FOUND.flatMap((f, i) => f.rows.map(([n, tone], k) => <Mark key={`${i}${n}`} at={line(n)} colour={`var(--${tone})`} when={[i * 0.9 + k * 0.12, i * 0.9 + 0.2 + k * 0.12]} />))}
            </Paper></Move>
            {FOUND.map(({ paper: p }, i) => <Move key={p.name} when={[i * 0.9 + 0.12, i * 0.9 + 0.5]} x="56vw" y={0} turn={p.turn * 4} fade={false} className={p.className}>
              <Paper of={p} name={p.name} alt={p.alt} wide="34vw" style={{ rotate: `${p.turn}deg` }}><Ring at={p.at} no when={[i * 0.9 + 0.5, i * 0.9 + 0.66]} by={p.at[2] > 50 ? 0.01 : 0.12} /></Paper>
            </Move>)}
          </div>
        </div>
      )}
    </Pin>
  ) : <Tall />;
}
function One({ f }: { f: Found }) {
  const at = useRef<HTMLDivElement>(null), c = useOwn(at, 0.8, 0.35);
  return (
    <div ref={at}><Runs by={c}>
      <Move when={[0, 0.5]} y={50} turn={f.paper.turn} fade={false} className={cn(f.paper.h > f.paper.w ? "w-[78%]" : "w-full")}><Paper of={f.paper} name={f.paper.name} alt={f.paper.alt} wide="92vw"><Ring at={f.paper.at} no when={[0.5, 0.8]} by={f.paper.at[2] > 50 ? 0.01 : 0.12} /></Paper></Move>
      <div className="relative -mt-8 ml-5"><Card {...f} /></div>
    </Runs></div>
  );
}
function Tall() {
  const at = useRef<HTMLDivElement>(null), c = useOwn(at, 0.7, 0.2);
  return (
    <section id="example" aria-labelledby="example-h" className="bench room grid gap-9 overflow-clip py-14">
      <div><Head id="example-h" lines={HEAD} /><p className="small mt-3">{NOTE}</p></div>
      <div ref={at}><Runs by={c}><Paper of={BILL} name="bill" alt="The whole bill: seven trips, Rs 81,823.10" wide="92vw">
        {FOUND.flatMap((f, i) => f.rows.map(([n, tone]) => <Mark key={`${i}${n}`} at={line(n)} colour={`var(--${tone})`} when={[i * 0.2, i * 0.2 + 0.3]} />))}
      </Paper></Runs></div>
      {FOUND.map((f) => <One key={f.title} f={f} />)}
      <Card of="pay" title="You pay" big="Rs 61,589.50" text={END} />
    </section>
  );
}
