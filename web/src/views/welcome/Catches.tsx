import { useState } from "react";
import { motion, useMotionValueEvent, useTransform, type MotionValue } from "motion/react";
import { cn } from "../../kit/cn";
import { CountUp, During, Grow, held, Move, Passing, Pin } from "./clock";
import { Head, Rise, useWide } from "./parts";
import { rupees, story } from "./story";

interface Catch { name: string; work: string; text: string; a: [string, string, number]; b: [string, string, number]; held: number; real?: boolean }
const c = story.clash, said = /price is per (.+?)\. The bill uses it per (.+?)\./.exec(c.why);
/** What goes wrong on bills, and how Milaan puts it. The unit is from the real school bill; the others are examples whose sums add up. */
const CATCH: Catch[] = [
  { name: "More billed than built", work: "Floor tiles", text: "The bill asks for 30 sq m that nobody measured.", a: ["Measured on site", "120 sq m", 0.8], b: ["Billed", "150 sq m", 1], held: 13500 },
  { name: "Price above agreement", work: "Cement plaster, 400 sq m", text: "The bill charges Rs 24 more for each sq m than the agreement.", a: ["Agreed price", "Rs 188", 0.89], b: ["Price in the bill", "Rs 212", 1], held: 9600 },
  { name: "The same work billed twice", work: "Wall paint, rooms 4 to 6", text: "The same rooms, with the same sizes, were measured on two pages.", a: ["Page 12 of the book", "86.40 sq m", 1], b: ["Page 31 of the book", "86.40 sq m", 1], held: 9504 },
  { name: "The wrong unit", work: "Pointing of stone masonry", text: "The price was agreed for a volume. The bill uses it for an area.", a: ["Agreed", `per ${said?.[1]}`, 1], b: ["Billed", `per ${said?.[2]}`, 1], held: Number(c.line.claimed_amount), real: true },
  { name: "A total that doesn't add up", work: "The last page of the bill", text: "The lines come to less than the total written under them.", a: ["The lines add up to", "Rs 4,82,600", 0.98], b: ["Total on the bill", "Rs 4,92,600", 1], held: 10000 },
  { name: "An advance never paid back", work: "Final bill", text: "Part of the advance is still unpaid, and this is the last bill it can come from.", a: ["Recovered so far", "Rs 1,20,000", 0.6], b: ["Advance given", "Rs 2,00,000", 1], held: 80000 },
  { name: "Material that never came", work: "Steel bars", text: "More steel was measured than any supplier sold to the site.", a: ["On the supplier's invoices", "9.8 tonnes", 0.79], b: ["Measured in the work", "12.4 tonnes", 1], held: 161200 },
  { name: "One lorry trip billed twice", work: "Transport bill", text: "The same lorry receipt appears on two lines.", a: ["Receipt on line 4", "No. 4471", 1], b: ["Receipt on line 19", "No. 4471", 1], held: 18500 },
];
/* One finding on its own clock: first what the two papers say, then the money. */
const Bar = ({ of: [k, v, w], tone, when }: { of: Catch["a"]; tone: string; when: [number, number] }) => <div><p className="flex items-baseline justify-between gap-5"><span>{k}</span><span className="num text-[clamp(21px,1.8vw,28px)] font-semibold tracking-[-0.03em] whitespace-nowrap">{v}</span></p><span className="mt-2 block h-4 bg-[#efefef]"><Grow when={when} className={cn("h-full", tone)} style={{ width: `${w * 100}%` }} /></span></div>;
const Finding = ({ of }: { of: Catch }) => (
  <div className="flex h-full flex-col"><Move when={[0, 0.14]} y={22}><p className="text-[clamp(22px,1.9vw,30px)]/[1.2] font-semibold tracking-[-0.03em]">{of.work}</p><p className="mt-2 max-w-[30em]">{of.text}</p></Move>
    <div className="my-[3.4svh] grid gap-[2.4svh] max-[900px]:my-7 max-[900px]:gap-6"><Bar of={of.a} tone="bg-[var(--go)]" when={[0.05, 0.35]} /><Bar of={of.b} tone="bg-[#c9341a]" when={[0.15, 0.5]} /></div>
    <div className="mt-auto flex flex-wrap items-end justify-between gap-x-6 gap-y-2"><p className="text-[clamp(34px,3.4vw,54px)]/[1] font-semibold tracking-[-0.05em] text-[#a3260f]">Hold <CountUp when={[0.25, 0.65]} to={of.held} show={(n) => `Rs ${rupees(Math.round(n).toString())}`} /></p><p className="small">{of.real ? "From a real school bill" : "Example"}</p></div></div>
);

const STAGES = [["measurement", "Against the measurements"], ["agreement", "Against the agreement"], ["running_bill", "Against the previous bill and sums"], ["final_bill", "On the final bill"], ["materials", "Against invoices and test reports"], ["freight", "On transport bills"]] as const;
const EACH = 0.35, SOFT = 0.08, near = (v: number, i: number) => (i ? held((v - i * EACH + SOFT) / SOFT) : 1) * (i < CATCH.length - 1 ? 1 - held((v - (i + 1) * EACH + SOFT) / SOFT) : 1);
/** The name of a mistake steps forward while its finding is shown. */
function Name({ s, i, now, go, children }: { s: MotionValue<number>; i: number; now: boolean; go: () => void; children: string }) {
  const x = useTransform(s, (v) => near(v, i) * 16), opacity = useTransform(s, (v) => 0.5 + 0.5 * near(v, i));
  return <motion.li style={{ x, opacity }}><button type="button" aria-pressed={now} onClick={go} className="text-left text-[clamp(25px,min(2.75vw,4.6svh),46px)]/[1.18] font-semibold tracking-[-0.045em]">{children}</button></motion.li>;
}
function Scene({ s, to }: { s: MotionValue<number>; to: (v: number) => void }) {
  const [n, setN] = useState(0); useMotionValueEvent(s, "change", (v) => setN(Math.max(0, Math.min(CATCH.length - 1, Math.floor(v / EACH)))));
  return <div className="grid min-h-0 flex-1 grid-cols-12 items-center gap-x-6"><ul className="col-span-6 flex flex-col items-start gap-[clamp(5px,1.1svh,12px)]">{CATCH.map((k, i) => <Name key={k.name} s={s} i={i} now={i === n} go={() => to((i + 0.75) * EACH)}>{k.name}</Name>)}</ul>
    <div data-ui className="col-span-6 h-[clamp(350px,52svh,500px)] bg-white p-[clamp(24px,2.2vw,36px)]"><During key={n} s={s} from={n ? n * EACH - 0.02 : -0.5} to={(n + 1) * EACH - 0.02}><Finding of={CATCH[n]!} /></During></div></div>;
}
const Lead = () => <><Head id="catches-h" lines={["What it catches"]} /><Rise i={1}><p className="lead mt-[2.4svh] max-w-[34em] font-medium">Every line of a bill goes through {story.checks.length} checks. When two papers disagree, Milaan holds back that amount and shows you both papers.</p></Rise></>;
/** What it finds, one kind of mistake after the other as the page is scrolled. */
export function Catches() {
  const wide = useWide();
  return <>
    {wide ? <Pin screens={CATCH.length * EACH + 0.05} id="catches" label="catches-h" className="bg-[var(--pink)]" inner="room flex flex-col gap-[3svh] pt-[9svh] pb-[6svh]">{(s, to) => <><div><Lead /></div><Scene s={s} to={to} /></>}</Pin>
      : <section id="catches" aria-labelledby="catches-h" className="room bg-[var(--pink)] py-16"><Lead /><ul className="mt-12 grid gap-12">{CATCH.map((k) => <li key={k.name}><Rise><h3 className="mb-4 text-[28px]/[1.1] font-semibold tracking-[-0.04em]">{k.name}</h3></Rise><Passing data-ui from={0.95} to={0.4} className="bg-white p-5"><Finding of={k} /></Passing></li>)}</ul></section>}
    <section aria-labelledby="all-h" className="room bg-white py-[clamp(56px,9svh,100px)]"><h3 id="all-h" className="text-[clamp(28px,2.9vw,48px)]/[1.05] font-semibold tracking-[-0.045em]">All {story.checks.length} checks</h3>
      <div className="mt-10 columns-3 gap-x-10 max-[1100px]:columns-2 max-[640px]:columns-1">{STAGES.map(([k, w], i) => <Rise key={k} i={i % 3} className="mb-10 break-inside-avoid"><h4 className="text-[20px] font-semibold tracking-[-0.025em]">{w}</h4><ul className="mt-3 grid gap-2">{story.checks.filter((x) => x.stage === k).map((x) => <li key={x.asks} className="max-w-[30em]">{x.asks.replace(" x ", " × ")}</li>)}</ul></Rise>)}</div></section>
  </>;
}
