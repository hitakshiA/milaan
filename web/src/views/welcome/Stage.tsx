import { useEffect, useRef, useState } from "react";
import { AnimatePresence, motion, useInView, useReducedMotion } from "motion/react";
import { cn } from "../../kit/cn";
import { SegmentedControl } from "../../kit/affectui/segmented-control";
import { add, amount, cmp } from "../../lib/format";
import { Glyph } from "../../ui/bits";
import { Rolling } from "../../ui/Money";
import { Thread } from "../../ui/Thread";
import { misread, picture, sizes, story, type At } from "./story";

export const spot = ([x, y, w, h]: At) => ({ left: `${x}%`, top: `${y}%`, width: `${w}%`, height: `${h}%` });
const { book, first: FIRST, agreed, billed, item, unit } = story, FROM: Record<string, string> = FIRST ? { [FIRST.id]: FIRST.text } : {};

/** One real item, live: the figures on the page, the sum that proves them, and what happens to it when one of them is misread. */
export function Stage() {
  const room = useRef<HTMLDivElement>(null), seen = useInView(room, { once: true, amount: 0.35 }), still = useReducedMotion();
  const [wrong, setWrong] = useState(FROM), [lead, setLead] = useState<string | null>(null), touched = useRef(false);
  useEffect(() => { if (!seen) return; const t = setTimeout(() => { if (!touched.current) setWrong({}); }, still ? 0 : 2600); return () => clearTimeout(t); }, [seen, still]);
  const read = (id: string, q: string) => wrong[id] ?? q, rows = add(book.before, ...book.rows.map((r) => read(r.id, r.quantity))), ok = cmp(rows, book.total.text) === 0, off = book.rows.filter((r) => wrong[r.id]), one = off.length === 1 ? off[0]! : null, first = one && one.id === FIRST?.id && wrong[one.id] === FIRST.text;
  const play = (w: Record<string, string>) => { touched.current = true; setWrong(w); }, flip = (id: string, q: string) => play(wrong[id] ? Object.fromEntries(Object.entries(wrong).filter(([k]) => k !== id)) : { ...wrong, [id]: FROM[id] ?? misread(q) });
  return (
    <div ref={room} className="relative grid grid-cols-[minmax(0,1.62fr)_minmax(380px,1fr)] overflow-hidden rounded-[18px] bg-panel shadow-paper max-[1080px]:grid-cols-1" data-testid="stage">
      <div className="pane relative overflow-hidden bg-white">
        <img src={picture(book)} alt={`Page of a handwritten measurement book: ${book.rows.length} rows with their sizes and the total ${book.total.text}`} className="block w-full select-none" draggable={false} width={book.w} height={book.h} />
        {book.rows.map((r) => <button key={r.id} type="button" data-fig={r.id} aria-label={`${r.name}, ${read(r.id, r.quantity)}`} aria-pressed={!!wrong[r.id]} onClick={() => flip(r.id, r.quantity)} onPointerEnter={() => setLead(r.id)} onPointerLeave={() => setLead(null)} className={cn("ink-spot", wrong[r.id] ? "bad" : "good", lead === r.id && "on")} style={spot(r.at)} />)}
        <span data-fig="total" className={cn("ink-spot", ok ? "good" : "bad")} style={spot(book.total.at)} />{book.open.map((o) => <span key={o.name} className="ink-spot wait" style={spot(o.at)} />)}
      </div>
      <div className="relative flex flex-col gap-4 border-l border-line bg-panel px-8 py-7 max-[1080px]:border-t max-[1080px]:border-l-0">
        <SegmentedControl size="sm" aria-label="Which reading" value={off.length ? "first" : "proved"} onChange={(v: string) => play(v === "first" ? FROM : {})} options={[{ value: "first", label: "First look" }, { value: "proved", label: "After the proof" }]} />
        <table className="w-full border-separate border-spacing-0 text-[14.5px]"><caption className="sr-only">The rows of item {item} and their sum</caption><tbody>
          {cmp(book.before, "0") > 0 && <tr className="text-ink-3"><td className="py-[5px]">Page before</td><td /><td className="num py-[5px] text-right">{book.before}</td></tr>}
          {book.rows.map((r) => <tr key={r.id} onPointerEnter={() => setLead(r.id)} onPointerLeave={() => setLead(null)} className={cn("transition-colors", lead === r.id && "bg-hover")}><td className="rounded-l-md py-[5px]">{r.name}</td><td className="num py-[5px] text-right text-ink-3">{sizes(r)}</td>
            <td className="rounded-r-md py-0 text-right"><button type="button" onClick={() => flip(r.id, r.quantity)} aria-label={wrong[r.id] ? `Put ${r.name} right` : `Misread ${r.name}`} className={cn("num -mr-2 rounded-md px-2 py-[5px] font-medium transition-colors hover:bg-press", wrong[r.id] && "text-hold")}><Rolling>{read(r.id, r.quantity)}</Rolling></button></td></tr>)}
          <tr className="font-semibold"><td className="border-t border-line-2 pt-2.5">Rows come to</td><td className="border-t border-line-2" /><td className={cn("num border-t border-line-2 pt-2.5 text-right", !ok && "text-hold")}><Rolling>{rows}</Rolling></td></tr>
        </tbody></table>
        <div className="-mt-1 flex items-center gap-2.5" data-knot-line><span data-knot className="absolute left-5 h-5 w-px" /><Glyph result={ok ? "pass" : "hold"} size={19} /><p className="text-[15px] font-medium" aria-live="polite">{ok ? `The page says ${book.total.text} too` : `The page says ${book.total.text}`}</p></div>
        <div className="relative min-h-[132px]"><AnimatePresence mode="popLayout" initial={false}>{ok ? (
          <motion.div key="ok" initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }} transition={{ duration: 0.25 }}><dl className="grid grid-cols-[1fr_auto] gap-y-1.5 text-[14.5px]">
            <dt className="text-ink-2">Agreed quantity</dt><dd className="num text-right font-medium">{agreed.figures[0]!.text} {unit}</dd><dt className="text-ink-2">Agreed rate</dt><dd className="num text-right font-medium">{amount(agreed.figures[1]!.text)}</dd>
            <dt className="mt-1 border-t border-line pt-2.5 font-semibold">On the bill</dt><dd className="num mt-1 border-t border-line pt-2.5 text-right text-[19px] font-semibold tracking-[-0.02em]">Rs {amount(billed.figures.at(-1)!.text)}</dd></dl>
            {!!book.open.length && <p className="mt-3 flex items-baseline gap-2.5 text-[14px]/[20px] text-ink-2"><i className="size-2 shrink-0 rounded-full bg-wait-line" aria-hidden="true" />No sum covers {book.open.length === 1 ? "one figure" : `${book.open.length} figures`} further down the page. A person is asked.</p>}</motion.div>
        ) : (
          <motion.p key="bad" initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }} transition={{ duration: 0.25 }} className="text-[14.5px]/[22px] text-ink-2">
            {first ? <>On its first look the model read {one.quantity} as <b className="num font-semibold text-hold">{FIRST!.text}</b>, and was {Math.round(FIRST!.sure * 100)}% sure. But {sizes(one)} is not {FIRST!.text}, and the rows no longer meet the total. So the ink was looked at again, closer.</> : <>{one ? `${sizes(one)} is not ${wrong[one.id]}` : `${off.length} rows do not fit their own sizes`}, and the total does not follow. Nothing on this page would be accepted until it does.</>}</motion.p>
        )}</AnimatePresence></div>
      </div>
      <Thread room={room} result={ok ? "pass" : "hold"} ids={[...book.rows.map((r) => r.id), "total"]} lead={lead} />
    </div>
  );
}
