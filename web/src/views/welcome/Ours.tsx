import type { ReactNode } from "react";
import { ArrowRight, ArrowUpRight } from "../../ui/icons";
import { cn } from "../../kit/cn";
import { Full, Top } from "./charts";
import { Grow, Move, Passing } from "./clock";
import { BIG_PAGES, TESTS, TONGUES, TUNED } from "./facts";
import { jump } from "./parts";

const { plain, tuned } = TUNED[0]!, receipts = TESTS.find((t) => t.name.includes("receipts"))!, n0 = (n: number) => n.toLocaleString("en-IN");
/** Out of 100 handwritten numbers: how many the released model reads right, and how many ours. */
export const BEFORE = Math.round(plain), AFTER = Math.round(tuned);
export const FromTo = ({ className, size }: { className?: string; size: number }) => <span className={cn("num inline-flex items-center gap-[0.18em] font-semibold tracking-[-0.06em]", className)}><span>{BEFORE}</span><ArrowRight size={size} weight="bold" className="shrink-0" aria-label="to" /><span>{AFTER}</span></span>;

const Line = ({ name, of, tone }: { name: string; of: number; tone: string }) => <li><p className="mb-1.5 flex justify-between gap-6 font-medium"><span>{name}</span><Full className="num font-semibold">{of}%</Full></p><span className="relative block h-[clamp(20px,3.6svh,34px)] bg-black/8"><Grow when={[0, 1]} className="absolute inset-y-0 left-0" style={{ width: `${of}%`, background: tone }} /></span></li>;
function Field({ big, title, look, i, children }: { big: string; title: string; look: string; i: number; children: ReactNode }) {
  return <Move late={i * 0.05} fade={false} y={40} className={cn("grid grid-cols-[minmax(0,5fr)_minmax(0,8fr)] items-center gap-x-6 gap-y-2 px-[clamp(20px,2.6vw,44px)] py-[clamp(20px,3.4svh,36px)] max-[640px]:grid-cols-1", look)}><p className="num text-[clamp(34px,3.5vw,64px)]/[1] font-semibold tracking-[-0.055em] whitespace-nowrap">{big}</p><div><h3 className="text-[clamp(21px,1.75vw,30px)]/[1.12] font-semibold tracking-[-0.035em]">{title}</h3><p className="mt-1.5 max-w-[34em]">{children}</p></div></Move>;
}
/** What Patram gives and what is ours: the tuning first, then the proof, the search and the product, each with the track it answers. */
export function Ours() {
  return (
    <section id="ours" aria-labelledby="ours-h" className="bg-[var(--paper)]"><div className="room grid grid-cols-12 items-end gap-x-6 gap-y-5 pt-[clamp(56px,10svh,112px)] pb-[clamp(28px,5svh,56px)] max-[900px]:pt-11"><div className="col-span-7 max-[900px]:col-span-12"><Top id="ours-h" lines={["What we built", "around Patram"]} className="!text-[clamp(41px,min(5.6vw,10.5svh),104px)]" /></div><p className="lead col-span-5 font-medium max-[900px]:col-span-12">BharatGen's Patram 1.5 reads the pages. The tuning, the proof, the search and the product around it are ours.</p></div>
      <div className="grid grid-cols-2 gap-1.5 max-[900px]:grid-cols-1"><Passing from={0.9} to={0.35} className="flex flex-col justify-between gap-[4svh] bg-[var(--mint)] px-[var(--edge)] py-[clamp(28px,5svh,56px)]">
          <div><p className="text-[clamp(76px,11vw,196px)]/[0.86]"><FromTo size={72} className="[&_svg]:size-[0.42em]" /></p><h3 className="mt-[2.4svh] text-[clamp(25px,2.4vw,42px)]/[1.08] font-semibold tracking-[-0.045em]">of 100 handwritten numbers read right, after our fine-tuning</h3><p className="mt-3 max-w-[36em]">We trained Patram 1.5 further on handwritten numbers and tables, and published the weights, the LoRA and two smaller copies for anybody to use. The test pages were kept out of training.</p></div>
          <ul className="grid gap-[2svh]"><Line name="Patram 1.5 as released" of={plain} tone="rgb(13 13 13 / 0.34)" /><Line name="Fine-tuned by us" of={tuned} tone="var(--go)" /></ul>
          <button type="button" className="go w-fit" onClick={() => jump("models")}>See our models</button></Passing>
        <div className="grid gap-1.5">
          <Field i={0} look="bg-[var(--sun)]" big={`${receipts.wrong} in ${n0(receipts.all)}`} title="accepted numbers were wrong">On public receipts, {Math.round((100 * receipts.accepted) / receipts.figures)}% of all numbers needed no person. A sum has to prove a number, or separate readings have to agree. The rest goes to a person. This is our Track 3.</Field>
          <Field i={1} look="bg-white" big={BIG_PAGES} title="pages searched at once">Ask in any of {TONGUES.length} languages and get the passage with the page it stands on. Totals are added up by plain code. This is our Track 2.</Field>
          <Field i={2} look="dark bg-[var(--pine)] text-white" big="One card" title="runs the whole product">With 24 GB it takes an office from the pile of papers to the letter and the Excel file, and no page leaves the building. This is our entry, in Track 4.</Field></div></div>
    </section>
  );
}

const AUDIT = "https://cag.gov.in/uploads/download_audit_report/2025/Report-no.-02-MP-English-CAR---17.06.2025--signed-069243efdd322f6.94453088.pdf#page=154";
/** The reasons as the auditor's table 7.8 has them, and the checks in rules/construction that look for them. */
const REASONS: [string, string][] = [
  ["Double measurements", "Finds the same work measured a second time, on any page of the book."],
  ["Quantities added without a detailed measurement", "Asks for the missing page. The money stays open until it is there."],
  ["Incorrect items", "Looks up every item, its unit and its rate in the agreement."],
  ["Mistakes in the arithmetic", "Works out every row, every page total and every line of the bill again."],
];
/** Why this is worth a product: what the national auditor finds after the money is gone. */
export function Audit() {
  return (
    <section aria-labelledby="audit-h" className="room grid grid-cols-12 items-center gap-x-6 gap-y-9 bg-white py-[clamp(64px,11svh,128px)] max-[900px]:gap-y-7 max-[900px]:py-11"><div className="col-span-5 max-[900px]:col-span-12"><Top id="audit-h" lines={["Auditors find it", "after it is paid"]} className="!text-[clamp(41px,min(5vw,10svh),92px)]" />
        <p className="lead mt-[min(28px,3.4svh)] max-w-[24em] font-medium">In 30 building works in Madhya Pradesh, India's national auditor found Rs 2.55 crore paid too much. Milaan looks for the same mistakes before the money goes out.</p>
        <p className="small mt-5 max-w-[34em]"><a href={AUDIT} className="inline-flex items-center gap-1 underline underline-offset-3">Comptroller and Auditor General, Report 2 of 2025, page 120<ArrowUpRight size={15} weight="bold" className="shrink-0" /></a><br />The state disputes part of this.</p></div>
      <div className="col-span-7 max-[900px]:col-span-12"><div className="mb-3 grid grid-cols-2 gap-1.5 font-medium"><p>What the auditor found</p><p>What Milaan does</p></div><ul className="grid gap-1.5">{REASONS.map(([found, does], i) => <li key={found} className="grid grid-cols-2 gap-1.5"><p className="flex items-center bg-[var(--pink)] px-[clamp(14px,1.8vw,30px)] py-[clamp(16px,2.9svh,30px)] text-[clamp(19px,1.75vw,30px)]/[1.12] font-semibold tracking-[-0.035em]">{found}</p><Move late={i * 0.02} fade={false} x={-46} y={0} className="flex items-center bg-[var(--mint)] px-[clamp(14px,1.8vw,30px)] py-[clamp(16px,2.9svh,30px)]"><p>{does}</p></Move></li>)}</ul></div>
    </section>
  );
}
