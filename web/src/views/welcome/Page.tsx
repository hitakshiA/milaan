import { AnimatePresence, motion } from "motion/react";
import { cn } from "../../kit/cn";
import { CheckCircle } from "../../ui/icons";
import { spot } from "./Stage";
import { picture, sizes, story, type At } from "./story";

const { book, first } = story, { x: X, y: Y, head } = book.grid, L = X[0]!, W = X.at(-1)! - L;

/** A piece of the book page, cut out by its place. */
export function Snip({ at: [x, y, w, h], height = 40, src = picture(book), ratio = book.w / book.h }: { at: At; height?: number; src?: string; ratio?: number }) {
  const width = (height * w * ratio) / h;
  return <span className="block shrink-0 overflow-hidden rounded-[6px] bg-white" style={{ width, height }}><img src={src} alt="" draggable={false} className="block max-w-none" style={{ width: (width * 100) / w, height: (height * 100) / h, transform: `translate(${-x}%, ${-y}%)` }} /></span>;
}

const Shown = ({ children, id }: { children: React.ReactNode; id: string }) => <motion.div key={id} className="absolute inset-0" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.35 }}>{children}</motion.div>;

/** The same real page in the three steps that turn it into figures one can trust. */
export function BookPage({ step }: { step: number }) {
  return (
    <figure className="relative overflow-hidden rounded-[16px] bg-white shadow-paper">
      <img src={picture(book)} alt="The same page of the measurement book" width={book.w} height={book.h} draggable={false} className={cn("block w-full transition-[opacity,filter] duration-500", step === 1 && "opacity-25 saturate-0")} />
      <AnimatePresence>
        {step === 0 && <Shown id="lines"><svg className="traces" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
          {Y.map(([a, b], i) => <rect key={a} className={i < head ? "head" : undefined} x={L} y={a} width={W} height={b - a} style={{ animationDelay: `${120 + i * 70}ms` }} />)}{X.map((x) => <line key={x} x1={x} x2={x} y1={Y[0]![0]} y2={Y.at(-1)![1]} />)}</svg></Shown>}
        {step === 1 && <Shown id="alone">{book.rows.flatMap((r, i) => [...r.sizes, { text: r.quantity, at: r.at }].map((c, n, all) => ({ key: `${r.id}${n}`, b: c.at, i, n, text: c.text, bad: r.id === first?.id && n === all.length - 1 }))).map(({ key, b, i, n, text, bad }) => (
          <motion.span key={key} className="absolute flex -translate-1/2 items-center gap-2 rounded-[9px] bg-white p-1 pr-2 shadow-[0_0_0_0.5px_rgb(0_0_0/0.14),0_4px_14px_rgb(0_0_0/0.1)]" style={{ left: `${[37, 61.5, 84][n]}%`, top: `${13 + i * 14.4}%` }} initial={{ opacity: 0, scale: 0.92 }} animate={{ opacity: 1, scale: 1 }} transition={{ delay: 0.05 * (i * 3 + n), duration: 0.28 }}>
            <Snip at={b} height={34} /><span className={cn("num text-[14px] font-semibold", bad ? "text-[#b92f14]" : "text-[#171717]")}>{bad ? first!.text : text}</span></motion.span>))}</Shown>}
        {step === 2 && <Shown id="proof">{book.rows.map((r, i) => <motion.span key={r.id} className="ink-tag" style={{ top: `${r.at[1] - 0.2}%`, left: "14.6%", width: "66%" }} initial={{ opacity: 0, x: -8 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.07 * i }}><span className="num">{sizes(r)} = {r.quantity}</span><CheckCircle size={16} weight="fill" /></motion.span>)}
          {book.rows.map((r) => <span key={r.id} className="ink-spot good" style={spot(r.at)} />)}<span className="ink-spot good" style={spot(book.total.at)} />
          <motion.span className="ink-tag strong" style={{ top: `${book.total.at[1] - 0.2}%`, left: "14.6%", width: "66%" }} initial={{ opacity: 0, x: -8 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.5 }}><span>All rows of the item</span><span className="num ml-auto mr-2">{book.total.text}</span><CheckCircle size={16} weight="fill" /></motion.span></Shown>}
      </AnimatePresence>
    </figure>
  );
}
