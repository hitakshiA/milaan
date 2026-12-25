import { motion } from "motion/react";
import { cn } from "../../kit/cn";
import { amount } from "../../lib/format";
import { spot } from "./Stage";
import { Snip } from "./Page";
import { picture, story, type At, type Sheet } from "./story";

const Strip = ({ name, what, children }: { name: string; what: string; children: React.ReactNode }) => (
  <li className="grid grid-cols-[232px_minmax(0,1fr)] items-center gap-x-8 border-t border-line py-7 max-[1080px]:grid-cols-1 max-[1080px]:gap-y-4"><div><h3 className="text-[16px] font-semibold tracking-[-0.012em]">{name}</h3><p className="mt-0.5 text-[14.5px] text-ink-2">{what}</p></div>{children}</li>
);
/** A little air around a printed figure, so that the mark does not touch it. */
export const loose = ([x, y, w, h]: At): At => [x - 0.35, y - h * 0.22, w + 0.7, h * 1.44];
const Picture = ({ of }: { of: Sheet }) => (
  <div className="relative overflow-hidden rounded-[10px] bg-white shadow-card"><img src={picture(of)} alt={`Item ${story.item} on the paper: ${of.figures.map((f) => f.text).join(", ")}`} width={of.w} height={of.h} loading="lazy" draggable={false} className="block w-full" />{of.figures.map((f, i) => <motion.span key={i} className="ink-spot good" style={spot(loose(f.at))} initial={{ opacity: 0 }} whileInView={{ opacity: 1 }} viewport={{ once: true, amount: 1 }} transition={{ delay: 0.25 + i * 0.12 }} />)}</div>
);
const { book, agreed, billed, unit } = story, [q, rate] = agreed.figures, [bq, brate, sum] = billed.figures;
const wide = ([x, y, w, h]: At, left: number, up: number): At => { const l = Math.max(0, x - left); return [l, y - up, Math.min(100, x + w + 1.2) - l, h + 2 * up]; };

/** One item in three papers. */
export const Papers = ({ className }: { className?: string }) => (
  <ul className={cn("flex flex-col border-b border-line", className)}>
    <Strip name={agreed.title} what={`${q!.text} ${unit} at ${amount(rate!.text)}`}><Picture of={agreed} /></Strip>
    <Strip name={book.title} what={`${book.total.text} ${unit} measured`}><div className="flex flex-wrap items-center gap-5 rounded-[10px] bg-white px-5 py-3 shadow-card">{[book.total.at, ...book.open.map((o) => o.at)].map((p, i) => <Snip key={i} at={wide(p, i > 1 ? 14 : 20, 1.1)} height={56} />)}</div></Strip>
    <Strip name={billed.title} what={`${bq!.text} × ${amount(brate!.text)} = ${amount(sum!.text)}`}><Picture of={billed} /></Strip>
  </ul>
);
