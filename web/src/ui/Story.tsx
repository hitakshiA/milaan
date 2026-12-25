import type { Figure, Page, PageStory } from "../types";
import { cn } from "../kit/cn";
import { Highlight, HighlightItem } from "../kit/animate-ui/highlight";
import { count } from "../lib/format";
import { fieldName } from "../lib/words";
import { Cut, IconButton, StateMark } from "./bits";
import { X } from "./icons";

/** Where a step looked, drawn on the page itself. It comes in from the top down, the way the page is read. */
export function Traces({ story, step }: { story: PageStory; step: string }) {
  const s = story.stages.find((x) => x.id === step);
  if (!s) return null;
  if (step === "layout") return (
    <svg className="traces" viewBox="0 0 1 1" preserveAspectRatio="none" aria-hidden="true">{(story.tables as { x: number[]; rows: [number, number][]; head: number }[]).map((t, n) => { const a = t.x[0]!, b = t.x.at(-1)!, top = t.rows[0]?.[0] ?? 0, end = t.rows.at(-1)?.[1] ?? 1; return (
      <g key={n}>{t.rows.map(([y0, y1], i) => <rect key={i} className={i < t.head ? "head" : undefined} x={a} y={y0} width={b - a} height={y1 - y0} style={{ animationDelay: `${y0 * 700}ms` }} />)}{t.x.map((x) => <line key={x} x1={x} x2={x} y1={top} y2={end} />)}</g>); })}</svg>);
  return <svg key={step} className="traces" viewBox="0 0 1 1" preserveAspectRatio="none" aria-hidden="true">{s.boxes.map(([x0, y0, x1, y1], i) => <rect key={i} x={x0} y={y0} width={x1! - x0!} height={y1! - y0!} style={{ animationDelay: `${y0! * 700}ms` }} />)}</svg>;
}

/** The way from the picture to the proof. Pick a step to see it on the page. */
export function Steps({ story, step, onStep }: { story: PageStory; step: string; onStep: (id: string) => void }) {
  const looks = story.stages.reduce((n, s) => n + s.looks, 0);
  return (
    <section aria-label="How this page was read" className="px-3 pb-6">
      <Highlight controlledItems value={step} click={false} className="inset-0 rounded-[12px] bg-press" transition={{ type: "spring", stiffness: 420, damping: 38 }}>
        <ol className="relative flex flex-col">{story.stages.map((s, i) => (
          <li key={s.id} className="relative"><HighlightItem value={s.id} className="rounded-[12px]">
            <button type="button" aria-pressed={s.id === step} onClick={() => onStep(s.id)} className="grid w-full grid-cols-[14px_minmax(0,1fr)_auto] items-baseline gap-x-3 rounded-[12px] px-3 py-2.5 text-left">
              <span aria-hidden="true" className={cn("mt-1 size-2.5 self-start justify-self-center rounded-full transition-colors", s.id === step ? "bg-tie" : "bg-line-2")} />
              <span className="font-medium">{s.title}</span><span className="num text-[13px] text-ink-3">{s.looks ? count(s.looks, "look") : ""}</span>
              <span className="col-start-2 col-end-4 mt-0.5 text-[13.5px]/[19px] text-ink-2">{s.text}</span>
            </button></HighlightItem>
            {i < story.stages.length - 1 && <span aria-hidden="true" className="pointer-events-none absolute top-[28px] -bottom-[8px] left-[18.5px] w-px bg-line-2" />}
          </li>))}</ol>
      </Highlight>
      <p className="mt-4 px-3 text-[13.5px] text-ink-3">{looks ? `In all, Patram looked at this page ${looks.toLocaleString("en-IN")} times.` : ""}</p>
    </section>
  );
}

/** One figure: its ink, every look at it, and what settles it. */
export function Looks({ page, figure, story, onClose }: { page: Page; figure: Figure; story: PageStory; onClose: () => void }) {
  const L = story.looks[figure.id] ?? [], open = figure.state !== "accept";
  return (
    <section aria-label={fieldName(figure.field)} className="border-b border-line px-6 pt-1 pb-5">
      <div className="flex items-center justify-between"><h2 className="font-semibold">{fieldName(figure.field)}</h2><IconButton label="Close this figure" onClick={onClose}><X size={16} /></IconButton></div>
      <div className="mt-1.5 flex items-center justify-between gap-5">{figure.box && <Cut page={page} box={figure.box} height={58} maxWidth={240} label="The place on the page" className="shadow-card" />}<span className="text-right"><span className="num block text-[22px]/[28px] font-semibold">{open ? "Not clear" : figure.text}</span><StateMark state={figure.state} /></span></div>
      {!!L.length && <ul className="mt-4 flex flex-col text-[14px]">{L.map((l, i) => <li key={i} className="flex items-baseline justify-between gap-6 border-t border-line py-1.5"><span className="text-ink-2">{l.how.charAt(0).toUpperCase() + l.how.slice(1)}</span><span className="num font-medium">{l.text === null ? "hidden from you" : l.text === "" ? "nothing" : l.text}</span></li>)}</ul>}
      <p className="mt-3 text-[13.5px]/[20px] text-ink-2">{open ? `${figure.blocker ? `${figure.blocker.charAt(0).toUpperCase()}${figure.blocker.slice(1)}. ` : ""}What Patram read stays hidden until a person has looked, so nobody is led by it.` : figure.proofs.map((p) => p.text).join(". ")}</p>
    </section>
  );
}
