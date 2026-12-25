import { useState } from "react";
import { BorderBeam } from "border-beam";
import type { Measure } from "../../types";
import { cn } from "../../kit/cn";
import { TransitionPanel } from "../../kit/motion-primitives/transition-panel";

interface Node { id: string; x: number; y: number; w?: number; h?: number; name: string; by: string; more: string; tone?: "model" | "main" | "pay" | "hold" | "ask" }
const W = 164, H = 66;
const NODES: Node[] = [
  { id: "in", x: 0, y: 72, name: "Scans, photos, PDFs", by: "as they come", more: "Phone photos, scans and PDFs in any order. Text that another program left inside a scanned PDF is not trusted; the picture is read instead.", w: 172 },
  { id: "flat", x: 208, y: 72, name: "Straighten", by: "image processing", more: "Every page is turned upright, flattened and trimmed to the sheet. A page that is too blurred is sent back for a new photo, and nothing on it is used." },
  { id: "find", x: 408, y: 72, name: "Find the places", by: "RF-DETR Small, our training", more: "Our own code finds the ruled lines and cuts the boxes. A small detector finds figures, ticks, stamps, signatures and struck rows. If the cut does not fit what Patram saw on the page, the picture is mended and cut again.", tone: "model", w: 180 },
  { id: "patram", x: 624, y: 52, w: 188, h: 106, name: "Patram reads", by: "BharatGen Patram 1.5, tuned by us", more: "The only model that reads a page. It looks at every figure alone, again in a strip with its neighbours, and closer where two looks differ. All its likely readings are kept.", tone: "main" },
  { id: "prove", x: 848, y: 72, name: "Prove", by: "exact arithmetic", more: "Rows, columns, carried totals and second papers. A figure is accepted when every combination that fits gives it the same value. How sure the model was does not count." },
  { id: "rules", x: 1048, y: 72, name: "Check the bill", by: "written rules", more: "Rate against agreement, quantity against book, unit against unit, test against what the work needs, this bill against the last. A missing paper is named, not guessed." },
  { id: "pay", x: 1262, y: 14, w: 98, h: 46, name: "Pay", by: "", more: "Every figure of the line is proved and every rule passes.", tone: "pay" },
  { id: "hold", x: 1262, y: 82, w: 98, h: 46, name: "Hold", by: "", more: "Two papers disagree. The note to the contractor says which, with both places shown.", tone: "hold" },
  { id: "ask", x: 1262, y: 150, w: 98, h: 46, name: "Ask", by: "", more: "A figure is still open. The question that settles the most money comes first.", tone: "ask" },
  { id: "person", x: 1048, y: 214, name: "A person", by: "sees the ink, not our guess", more: "Whoever answers is never shown what the machine read. If the typed figure does not fit the ink, somebody else is asked too.", w: 176 },
  { id: "q", x: 0, y: 352, name: "A question", by: "English, हिन्दी, मराठी", more: "Trade words are known in three languages, also typed in English letters. A number that stands nowhere in the file is answered at once: not found.", w: 172 },
  { id: "words", x: 288, y: 306, name: "Same words", by: "BM25", more: "Every likely reading of a handwritten number is in the index, not only the best one." },
  { id: "mean", x: 288, y: 398, name: "Same meaning", by: "Nemotron Embed 1B", more: "Finds “flooring” when the paper says “vitrified tiles”, and the Marathi word for either.", tone: "model" },
  { id: "again", x: 528, y: 352, name: "Read with the question", by: "Nemotron Rerank 1B", more: "A second model reads the question together with each of the best pieces and scores how well it answers.", tone: "model", w: 190 },
  { id: "found", x: 794, y: 306, name: "Answer and its place", by: "the paper's own words", more: "No model writes the answer. It is put together from what stands on the paper, and opens the page at that place.", w: 184, tone: "pay" },
  { id: "none", x: 794, y: 398, name: "Not found", by: "no piece is good enough", more: "If the best piece stays under the bar, the file does not say it.", w: 184, tone: "ask" },
];
const at = Object.fromEntries(NODES.map((n) => [n.id, n]));
const EDGES: [string, string][] = [["in", "flat"], ["flat", "find"], ["find", "patram"], ["patram", "prove"], ["prove", "rules"], ["rules", "pay"], ["rules", "hold"], ["rules", "ask"], ["q", "words"], ["q", "mean"], ["words", "again"], ["mean", "again"], ["again", "found"], ["again", "none"]];
const TONE = { model: "text-ink", main: "", pay: "text-tie", hold: "text-hold", ask: "text-wait" };
const line = (a: Node, b: Node) => { const x0 = a.x + (a.w ?? W), y0 = a.y + (a.h ?? H) / 2, x1 = b.x, y1 = b.y + (b.h ?? H) / 2, m = (x0 + x1) / 2; return `M${x0} ${y0}C${m} ${y0} ${m} ${y1} ${x1} ${y1}`; };
const EXTRA = [`M1311 196V247H${1048 + 176}`, `M1048 247H930V138`, "M930 138V214C930 262 880 262 700 262H452C400 262 370 270 370 306"];

/** Everything between a photo and an answer. Point at a step to see what it does. */
export function Pipeline({ measured }: { measured: Measure[] }) {
  const [on, setOn] = useState("patram"), n = at[on]!, near = new Set(EDGES.filter((e) => e.includes(on)).flat());
  return (
    <div>
      <div className="-mx-2 overflow-x-auto px-2 py-2"><div className="relative h-[474px] w-[1360px]" role="group" aria-label="The pipeline">
        <svg className="absolute inset-0" width="1360" height="474" fill="none" aria-hidden="true">
          {EDGES.map(([a, b]) => <path key={a + b} d={line(at[a]!, at[b]!)} stroke={on === a || on === b ? "var(--tie-line)" : "var(--line-3)"} strokeWidth="1.5" className="transition-[stroke] duration-200" />)}
          {EXTRA.map((d) => <path key={d} d={d} stroke="var(--line-3)" strokeWidth="1.5" strokeDasharray="3 5" strokeLinecap="round" />)}
          {[["in", "flat"], ["flat", "find"], ["find", "patram"], ["patram", "prove"], ["prove", "rules"]].map(([a, b], i) => <circle key={a} r="3" opacity="0" fill="var(--tie-line)" className="motion-reduce:hidden"><animateMotion dur="5s" begin={`${i}s`} repeatCount="indefinite" keyPoints="0;1;1" keyTimes="0;0.2;1" calcMode="linear" path={line(at[a!]!, at[b!]!)} /><animate attributeName="opacity" dur="5s" begin={`${i}s`} repeatCount="indefinite" values="0;1;1;0;0" keyTimes="0;0.03;0.17;0.2;1" /></circle>)}
        </svg>
        {NODES.map((k) => { const box = (
          <button type="button" aria-pressed={on === k.id} onPointerEnter={() => setOn(k.id)} onFocus={() => setOn(k.id)} onClick={() => setOn(k.id)} style={{ width: k.w ?? W, height: k.h ?? H }}
            className={cn("flex flex-col justify-center rounded-[13px] px-3.5 text-left transition-[background,box-shadow] duration-200", k.tone === "main" ? "bg-[#0d5a40] text-white" : "bg-raised shadow-card hover:shadow-float", on === k.id && k.tone !== "main" && "shadow-[0_0_0_1.5px_var(--tie-line)]", near.has(k.id) && on !== k.id && k.tone !== "main" && "shadow-[0_0_0_1px_var(--line-3)]")}>
            <span className={cn("font-semibold tracking-[-0.01em]", k.tone === "main" ? "text-[18px]" : "text-[14.5px]", k.tone && TONE[k.tone])}>{k.name}</span>{k.by && <span className={cn("mt-0.5 text-[12.5px]/[16px]", k.tone === "main" ? "text-white/80" : "text-ink-3")}>{k.by}</span>}</button>);
          return <div key={k.id} className="absolute" style={{ left: k.x, top: k.y }}>{k.tone === "main" ? <BorderBeam size="md" colorVariant="ocean" strength={0.7} borderRadius={13}>{box}</BorderBeam> : box}</div>; })}
      </div></div>
      <div className="mt-2 min-h-[64px] max-w-[760px]" aria-live="polite"><TransitionPanel activeIndex={NODES.indexOf(n)} transition={{ duration: 0.18 }} variants={{ enter: { opacity: 0, y: 5 }, center: { opacity: 1, y: 0 }, exit: { opacity: 0 } }}>{NODES.map((k) => <p key={k.id} className="text-[16px]/[25px] text-ink-2"><b className="font-semibold text-ink">{k.name}. </b>{k.more}{measured.filter((m) => m.step === k.id).map((m) => <span key={m.text}> <b className="num font-semibold text-ink">{m.value}</b> {m.text}.</span>)}</p>)}</TransitionPanel></div>
    </div>
  );
}
