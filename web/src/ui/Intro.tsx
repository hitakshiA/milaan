import { useEffect, type ReactNode } from "react";
import { animate, motion, useMotionValue, useReducedMotion, useTransform } from "motion/react";
import { checks } from "../assets/story/story.json";
import type { PageStory, PaperKind, Project } from "../types";
import type { Sample } from "../lib/api";
import { cn } from "../kit/cn";
import { PAPER, PAPER_HELP } from "../lib/words";
import { Thumb } from "./bits";

/** What the pipeline did with one file, counted from its own record. */
export interface Run { pages: number; marks: number; looks: number; proved: number; numbers: number; lines: number; open: number }
export function count(p: Project, stories: PageStory[], lines: number, open: number): Run {
  const F = p.papers.flatMap((x) => [...Object.values(x.fields), ...x.rows.flatMap((r) => Object.values(r.figures))]);
  return { pages: stories.length, marks: stories.reduce((n, s) => n + s.marks.length, 0), looks: stories.reduce((n, s) => n + s.stages.reduce((m, t) => m + (t.looks ?? 0), 0), 0), proved: F.filter((f) => f.state === "accept" && f.proofs.length > 0).length, numbers: F.length, lines, open };
}
const many = (n: number) => n.toLocaleString("en-IN");

const ORDER: PaperKind[] = ["running_bill", "measurement_book", "agreement", "test_report", "invoice", "last_bill", "rate_contract", "lorry_receipt", "freight_bill"];
/** Where the papers come from, and what each kind says. Every picture is a whole page of the file. */
export function Papers({ p, sample }: { p: Project; sample: Sample }) {
  const by = new Map<PaperKind, string[]>(); for (const x of p.papers) by.set(x.kind, [...(by.get(x.kind) ?? []), ...x.page_ids]);
  const kinds = ORDER.filter((k) => by.has(k)).slice(0, 4), rest = sample.pages - kinds.reduce((n, k) => n + by.get(k)!.length, 0);
  return <>
    <p className="mt-3 max-w-[70ch] text-[16px]/[25px] text-ink-2">A contractor did building work at a government school in Bengaluru and asked the city for the money. These are photos of the papers behind that bill, {sample.pages} pages, as the city published them on its own website. Nothing in them is made up. Names, signatures and stamps are covered.</p>
    <ul className="mt-6 grid grid-cols-4 gap-5 @max-[700px]:grid-cols-2 @max-[700px]:gap-3">{kinds.map((k, i) => { const pages = by.get(k)!; return <motion.li key={k} initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.12 + i * 0.09, duration: 0.45, ease: [0.16, 1, 0.3, 1] }}>
      <span className="relative block h-[132px] rounded-[12px] bg-desk @max-[700px]:h-[92px]">{pages.slice(0, 3).reverse().map((id, n, all) => { const top = all.length - 1 - n; return <Thumb key={id} url={`/api/pages/${id}/image`} width={420} className="absolute top-1/2 left-1/2 max-h-[104px] max-w-[72%] rounded-[4px] shadow-paper @max-[700px]:max-h-[72px]" style={{ transform: `translate(-50%,-50%) translate(${top * 9 - 6}px,${top * -5 + 3}px) rotate(${top * 2.4 - 1.2}deg)` }} />; })}</span>
      <span className="mt-3 block text-[15px] font-semibold tracking-[-0.012em]">{PAPER[k]}</span><span className="mt-0.5 block text-[14px]/[20px] text-ink-2">{PAPER_HELP[k]}</span><span className="num mt-1 block text-[13.5px] text-ink-3">{pages.length} {pages.length === 1 ? "page" : "pages"}</span></motion.li>; })}</ul>
    {sample.credit && <p className="mt-5 text-[13.5px]/[20px] text-ink-3">{rest > 0 && `${rest} more ${rest === 1 ? "page is" : "pages are"} of another kind. `}Source: {sample.credit}{sample.source && <>, <a href={sample.source} target="_blank" rel="noreferrer" className="underline underline-offset-2 hover:text-ink">accounts.bbmp.gov.in</a></>}</p>}
  </>;
}

/** A number that counts up once, when its step is reached. */
function Up({ to, at }: { to: number; at: number }) {
  const still = useReducedMotion(), v = useMotionValue(still ? to : 0), text = useTransform(v, (x) => many(Math.round(x)));
  useEffect(() => { if (still) return; const a = animate(v, to, { delay: at, duration: 0.7, ease: [0.16, 1, 0.3, 1] }); return () => a.stop(); }, [to, at, still, v]);
  return <><span className="sr-only">{many(to)}</span><motion.span aria-hidden="true">{text}</motion.span></>;
}
/** The way of the file through the pipeline, one step after the other, with what each step did here. */
export function Steps({ run, saved }: { run: Run; saved: boolean }) {
  const STEPS: { name: string; by: string; n: number; what: string; text: ReactNode }[] = [
    { name: "Straighten", by: "Patram and plain code", n: run.pages, what: "photos", text: "Turned upright, flattened and sorted by kind of paper." },
    { name: "Find", by: "Milaan finder, tuned by us", n: run.marks, what: "marks", text: "Every number, tick, stamp and crossed-out word gets a box." },
    { name: "Read", by: "Patram 1.5 7B, tuned by us", n: run.looks, what: "looks", text: "Patram reads each number several times: alone, in its row, on the whole page." },
    { name: "Prove", by: "Exact arithmetic", n: run.proved, what: `of ${many(run.numbers)} numbers`, text: "Confirmed by a sum on the paper or a second paper. A typed number can also rest on several equal readings, but money can't." },
    { name: "Compare", by: `${checks.length} written checks`, n: run.lines, what: "lines of the bill", text: "Held against what was measured and what was agreed." },
    { name: "Ask", by: "A person", n: run.open, what: "questions", text: "What no sum could settle. Milaan never fills it in by itself." },
  ];
  const gap = 0.42;
  return <>
    <p className="mt-3 max-w-[72ch] text-[16px]/[25px] text-ink-2">The papers went through six steps, each with its own model or method. These are the counts for this file, for every number found on its pages. The accuracy tables count only the numbers of a typed answer key, so their totals differ.{saved && " It ran once, in about seven minutes, on one graphics card in our own cloud account. The result was saved, so this website needs no graphics card."}</p>
    <ol className="mt-7 grid grid-cols-6 gap-x-4 gap-y-7 @max-[880px]:grid-cols-3 @max-[520px]:mt-4 @max-[520px]:grid-cols-1 @max-[520px]:gap-y-3">{STEPS.map((s, i) => <li key={s.name}>
      <span className="block h-1.5 overflow-hidden rounded-full bg-press"><motion.span className="block h-full origin-left rounded-full bg-tie-line" initial={{ scaleX: 0 }} animate={{ scaleX: 1 }} transition={{ delay: 0.2 + i * gap, duration: gap, ease: "linear" }} /></span>
      <motion.div className="@max-[520px]:grid @max-[520px]:grid-cols-[1fr_auto] @max-[520px]:items-baseline @max-[520px]:gap-x-3 @max-[520px]:pt-1.5" initial={{ opacity: 0.28 }} animate={{ opacity: 1 }} transition={{ delay: 0.2 + i * gap, duration: 0.35 }}>
        <span className="mt-3 block text-[17px] @max-[520px]:mt-0 font-semibold tracking-[-0.018em]">{s.name}</span><span className="block min-h-[38px] text-[13.5px]/[19px] text-ink-3 @max-[520px]:order-3 @max-[520px]:min-h-0">{s.by}</span>
        <span className={cn("num mt-2 block text-[27px]/[30px] font-semibold tracking-[-0.03em] @max-[520px]:mt-0 @max-[520px]:text-right @max-[520px]:text-[21px]/[24px]", i === 5 && "text-wait")}><Up to={s.n} at={0.2 + i * gap} /></span><span className="block text-[13.5px]/[19px] text-ink-2 @max-[520px]:order-4 @max-[520px]:text-right">{s.what}</span>
        <span className="mt-2.5 block text-[14px]/[20px] text-ink-2 @max-[520px]:hidden">{s.text}</span></motion.div></li>)}</ol>
  </>;
}
