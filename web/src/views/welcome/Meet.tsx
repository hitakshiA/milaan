import { useMotionValue } from "motion/react";
import { cn } from "../../kit/cn";
import { startTour } from "../../ui/Tour";
import { Runs } from "./clock";
import { FromTo } from "./Ours";
import { fig, jump, Magnet, Paper, Ring, Tick } from "./parts";
import { called, rupees, story, unit } from "./story";

const { book, bill, line } = story.agree, built = fig(book, "total"), billed = fig(bill, "qty_this_bill"), U = unit(line.unit), ALL = [0, 1] as const;
const Said = ({ k, v, className }: { k: string; v: string; className: string }) => <p className={cn("max-[900px]:flex max-[900px]:items-center max-[900px]:justify-between", className)}><span className="block text-[17px]/[1.3] font-medium">{k}</span><span className="num ring-said mt-1.5 inline-block max-[900px]:mt-0 text-[clamp(22px,1.9vw,30px)]/[1.1] font-semibold tracking-[-0.03em] whitespace-nowrap">{v} {U}</span></p>;

/** What it is, in one look: the site engineer's page, the contractor's page, the same number ringed on both, and what follows from it. There is no scroll before it that could play it, so it is finished from the first moment. */
export function Meet() {
  const done = useMotionValue(1);
  return (
    <section aria-labelledby="meet-h" className="meet">
      <div className="room flex flex-col justify-center gap-9 py-12 max-[900px]:gap-6 max-[900px]:pt-7 max-[900px]:pb-8"><h1 id="meet-h" className="big !text-[clamp(44px,4.8vw,100px)]">{["Pay only what ", "the papers prove, "].map((l) => <span key={l} className="block">{l}</span>)}<span className="mt-[0.12em] block text-[0.633em] tracking-[-0.022em] whitespace-nowrap">even the handwritten ones</span></h1>
        <p className="max-w-[29em] text-[clamp(18px,1.35vw,23px)]/[1.45]">Give Milaan a bill and the papers behind it. It reads them all and compares them line by line. You see what to pay, what to stop and what needs a closer look.</p>
        <button type="button" onClick={() => jump("models")} className="group flex w-fit max-w-full items-center gap-[clamp(14px,1.4vw,24px)] bg-[var(--sun)] px-[clamp(14px,1.3vw,22px)] py-3 text-left"><FromTo size={34} className="text-[clamp(36px,3.1vw,58px)]/[1] [&_svg]:size-[0.5em]" /><span className="max-w-[19em] text-[clamp(16px,1.15vw,20px)]/[1.3] font-medium text-balance">of 100 handwritten numbers read right, since <span className="underline-offset-4 group-hover:underline">we <span className="whitespace-nowrap">fine-tuned</span> BharatGen's Patram&nbsp;1.5</span></span></button>
        <div className="flex flex-wrap items-center gap-3"><Magnet><button type="button" className="go" onClick={startTour}>Enter the demo</button></Magnet><button type="button" className="go plain" onClick={() => jump("how")}>See how it works</button></div></div>
      <div className="desk"><Runs by={done}>
        <div className="site"><Paper first wide="31vw" of={book} name="measurement book" alt={`A page of the site engineer's measurement book, written by hand. For the windows it says ${built.text} ${U} in total.`}><Ring at={built.at} when={ALL} /><i className="wire" style={{ left: `${built.at[0] + built.at[2] * 1.2}%`, width: `calc(${103 - built.at[0] - built.at[2] * 1.2}% + 1.5vw)`, top: `${built.at[1] + built.at[3] / 2}%` }} /></Paper></div>
        <Said k="Measured on site" v={built.text} className="said-site" />
        <div className="claim"><Paper first wide="31vw" of={bill} name="contractor's bill" alt={`The contractor's printed bill. For the same windows it claims ${line.claimed_qty} ${U}.`}><Ring at={billed.at} when={ALL} by={0.6} />
          <i className="wire up" style={{ left: `${billed.at[0] + billed.at[2] / 2}%`, top: "57.6%", height: "4.6%" }} /><i className="wire" style={{ left: `${billed.at[0] + billed.at[2] / 2}%`, width: `${103 - billed.at[0] - billed.at[2] / 2}%`, top: "62.2%" }} /></Paper></div>
        <Said k="On the bill" v={line.claimed_qty} className="said-claim" />
        <div className="verdict"><p className="text-[17px]/[1.3] font-medium">{called(line)}</p><p className="mt-2 flex items-center gap-3 text-[clamp(24px,2vw,32px)]/[1.1] font-semibold tracking-[-0.035em] whitespace-nowrap"><Tick when={ALL} size={32} />They match</p><p className="num mt-1 text-[clamp(24px,2vw,32px)]/[1.1] font-semibold tracking-[-0.035em] whitespace-nowrap">Rs {rupees(line.payable_amount)}</p><p className="mt-0.5 text-[17px]/[1.3] font-medium">backed by the papers</p></div>
      </Runs></div>
    </section>
  );
}
