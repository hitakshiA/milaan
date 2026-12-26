import { cn } from "../../kit/cn";
import { amount } from "../../lib/format";
import { Top, Up } from "./charts";
import { called, rupees, story, unit, WORD } from "./story";

const TOLD = { pay: "Backed by the papers", hold: "On hold", ask: "Needs a person" }, TINT = { pay: "bg-[var(--mint)]", hold: "bg-[var(--pink)]", ask: "bg-[var(--sun)]" };
const SHOWN = ["9", "19", "20", "22", "26"].map((n) => story.lines.find((l) => l.item_no === n)!).filter(Boolean);
const ALSO = [
  ["Every decision is on record", "The record shows who read each number, who approved a payment and why. If somebody changes it later, that is noticed."],
  ["A clerk answers, an engineer decides", "Each person has their own role. Only an engineer can release money that is on hold."],
  ["It checks itself", "Two people read a few accepted numbers again, picked by chance. If too many are wrong, Milaan stops accepting numbers by itself."],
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
        <div className="col-span-5 max-[1200px]:col-span-12"><Up i={1}><h3 className="text-[clamp(24px,2vw,32px)]/[1.15] font-semibold tracking-[-0.035em]">A letter to whoever sent the bill</h3><p className="mt-2 max-w-[34em]">It explains every amount that is on hold. You read it and send it yourself.</p></Up>
          <Up i={3} y={60} className="mt-6"><div data-ui className="bg-[var(--pink)] p-7 max-[900px]:p-5"><p className="font-semibold">Item {story.clash.line.item_no}, {called(story.clash.line)}: {story.clash.held.replace(/\.00$/, "").replace("Rs ", "Rs\u00a0")} on hold</p><p className="mt-3">{story.clash.why.replace(/\b(Cum|Sqm)\b/g, (u) => unit(u))}</p><p className="mt-3">{story.clash.ends.replace(", for each line above", "")}</p></div></Up></div></div>
      <dl className="mt-[9svh] grid grid-cols-3 gap-x-10 gap-y-10 max-[1000px]:grid-cols-2 max-[900px]:mt-10 max-[900px]:gap-y-5 max-[600px]:grid-cols-1">{ALSO.map(([k, v], i) => <Up key={k} i={i % 3}><dt className="text-[clamp(22px,1.8vw,28px)]/[1.15] font-semibold tracking-[-0.035em]">{k}</dt><dd className="mt-2 max-w-[28em] max-[900px]:mt-1">{v}</dd></Up>)}</dl></div>
    </section>
  );
}
