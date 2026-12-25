import { motion } from "motion/react";
import type { Result } from "../types";
import { cn } from "../kit/cn";
import { add, amount, cmp, minus, share } from "../lib/format";

export interface Totals { claimed: string; payable: string; held: string; waiting: string; waiting_paper?: string }
type Part = [Result, string, string];
/** claimed = payable + held + waiting, and waiting is split: a figure somebody can read now, or a paper that is not in the file. If the server's totals leave something over, it is shown, never hidden. */
export function parts(of: Totals): Part[] {
  const left = minus(of.claimed, add(of.payable, of.held, of.waiting)), paper = add(of.waiting_paper ?? "0", cmp(left, "0") > 0 ? left : "0"), out: Part[] = [["pass", "Can be paid", of.payable], ["hold", "Held", of.held], ["ask", "Needs a reading", minus(of.waiting, of.waiting_paper ?? "0")]];
  if (cmp(paper, "0") > 0) out.push(["cannot_check", "Needs a paper", paper]);
  return out;
}

/** Digits roll to their new value, after Motion Primitives' Sliding Number. The strips are drawn by CSS, so the page text holds the plain figure once. */
export function Rolling({ children }: { children: string }) {
  const s = [...children];
  return (
    <span className="num inline-flex"><span className="sr-only">{children}</span>
      <span aria-hidden="true" className="roll inline-flex">{s.map((c, i) => { const key = s.length - i; return /\d/.test(c) ? <i key={key} className="col" style={{ "--d": Number(c), "--n": Math.min(key, 9) } as React.CSSProperties} /> : <i key={key} data-c={c} />; })}</span></span>
  );
}

const TONE: Record<Result, string> = { pass: "bg-tie-line", hold: "bg-hold-line", ask: "bg-wait-line", cannot_check: "bg-ink-3", note: "bg-tie-line" };
export function Line({ of, className }: { of: Totals; className?: string }) {
  return <div className={cn("flex h-[5px] w-full gap-[3px]", className)} aria-hidden="true">{parts(of).filter(([, , v]) => cmp(v, "0") > 0).map(([r, , v]) => <motion.i key={r} layout transition={{ type: "spring", bounce: 0, duration: 0.7 }} className={cn("block h-full min-w-[4px] rounded-full", TONE[r])} style={{ width: `${share(v, of.claimed)}%` }} />)}</div>;
}

/** The money of one file, in the bar above every screen of it. */
export function Money({ of }: { of: Totals }) {
  return (
    <dl className="flex shrink-0 items-start gap-9 max-[1180px]:gap-6" data-testid="money">
      <div className="flex flex-col items-end"><dt className="text-[13px]/[18px] text-ink-3">Claimed</dt><dd className="text-[15px] font-semibold"><Rolling>{amount(of.claimed)}</Rolling></dd></div>
      {parts(of).map(([r, word, v]) => <div key={r} data-part={r} className="flex flex-col items-end"><dt className="flex items-center gap-1.5 text-[13px]/[18px] whitespace-nowrap text-ink-3"><i className={cn("size-2 rounded-full", TONE[r])} />{word}</dt><dd className="text-[15px] font-semibold"><Rolling>{amount(v)}</Rolling></dd></div>)}
    </dl>
  );
}
