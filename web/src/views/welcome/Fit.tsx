import { useRef } from "react";
import { Move, Runs, useOwn } from "./clock";
import { Art, Drift } from "./layers";
import { Head } from "./parts";
import { Pic } from "./pic";

const NEXT: [string, string, string][] = [["hospital", "Hospitals", "claim, file, price list"], ["grain", "Grain buying", "bill, weighing slip, price"], ["garage", "Garages", "bill, job card, parts"], ["invoice", "Suppliers", "invoice, order, delivery note"], ["grant", "Grants", "claim, receipts, budget"], ["register", "Village work", "pay sheet, daily register"]];
/** Who can use it: what works today, what could come next, and what a new kind of bill takes. */
export function Fit() {
  const at = useRef<HTMLUListElement>(null), c = useOwn(at, 0.95, 0.45);
  return (
    <section id="who" aria-labelledby="who-h" className="fit">
      <div className="fit-town"><Drift by={40}><Pic name="art-town" sizes="(max-width: 900px) 120vw, 62vw" alt="A small town: a lorry yard, a building site, a grain market, a clinic, a garage, a workshop, a records room and a village meeting around one desk" className="block h-auto w-full" /></Drift></div>
      <div className="room relative">
        <Head id="who-h" lines={["For any bill that", "comes with papers"]} />
        <div className="mt-[5svh] grid w-[min(100%,460px)] gap-3">
          <div className="card p-6"><h3 className="text-[clamp(22px,1.8vw,29px)]/[1.15] font-semibold tracking-[-0.035em]">Building and road work</h3><p className="mt-1.5">28 checks. Works today, tested on real bills of the city of Bengaluru.</p></div>
          <div className="card ml-8 p-6 max-[900px]:ml-4"><h3 className="text-[clamp(22px,1.8vw,29px)]/[1.15] font-semibold tracking-[-0.035em]">Transport</h3><p className="mt-1.5">4 checks. Works today, tested on practice papers.</p></div>
        </div>
        <h3 className="mt-[clamp(48px,13svh,150px)] text-[clamp(26px,2.6vw,44px)]/[1.08] font-semibold tracking-[-0.04em]">What it could check next</h3>
        <Runs by={c}><ul ref={at} className="next">{NEXT.map(([pic, k, v], i) => <li key={k}><Move when={[i * 0.1, i * 0.1 + 0.5]} y={70} turn={i % 2 ? 4 : -4} fade={false} className="card next-card"><Art name={`o-${pic}`} wide="180px" className="next-pic" /><b className="block text-[20px]/[1.15] font-semibold tracking-[-0.03em]">{k}</b><span className="mt-1 block text-[16px]/[1.35]">{v}</span></Move></li>)}</ul></Runs>
        <p className="lead mt-9 max-w-[34em]">A new kind of bill needs two things: a list of its papers, and its rules. Reading, checking and asking stay the same.</p>
      </div>
    </section>
  );
}
