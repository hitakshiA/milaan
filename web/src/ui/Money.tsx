import { motion } from "motion/react";
import type { Result } from "../types";
import { cn } from "../kit/cn";
import { add, amount, cmp, minus, share } from "../lib/format";
import { KEPT } from "../lib/words";

export interface Totals { claimed: string; payable: string; held: string; held_by_person?: string; waiting: string; waiting_paper?: string }
/** "kept" is what an engineer holds although no paper contradicts it. Whoever sent the bill has made no mistake there. */
export type PartKey = Result | "kept";
type Part = [PartKey, string, string];
/** claimed = payable + held + waiting. Held is split: the papers disagree, or an engineer keeps it back. Waiting is split: a figure somebody can read now, or proof that was not found in the file. If the server's totals leave something over, it is shown, never hidden. */
export function parts(of: Totals): Part[] {
  const left = minus(of.claimed, add(of.payable, of.held, of.waiting)), kept = of.held_by_person ?? "0", paper = add(of.waiting_paper ?? "0", cmp(left, "0") > 0 ? left : "0"), out: Part[] = [["pass", "Backed by the papers", of.payable], ["hold", "On hold", minus(of.held, kept)], ...(cmp(kept, "0") > 0 ? [["kept", KEPT[0], kept] as Part] : []), ["ask", "Needs a person", minus(of.waiting, of.waiting_paper ?? "0")]];
  if (cmp(paper, "0") > 0) out.push(["cannot_check", "No proof found", paper]);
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

/** The amount without ".00". Paise that are there are shown, so that a sum reads the same on every screen. */
export const whole = (s: string | null | undefined) => amount(s).replace(/\.00$/, "");
export const TONE: Record<PartKey, string> = { pass: "bg-tie-line", hold: "bg-hold-line", kept: "bg-hold-line/50", ask: "bg-wait-line", cannot_check: "bg-ink-3", note: "bg-tie-line" };
export function Line({ of, className }: { of: Totals; className?: string }) {
  return <div className={cn("flex h-[5px] w-full gap-[3px]", className)} aria-hidden="true">{parts(of).filter(([, , v]) => cmp(v, "0") > 0).map(([r, , v]) => <motion.i key={r} layout transition={{ type: "spring", bounce: 0, duration: 0.7 }} className={cn("block h-full min-w-[4px] rounded-full", TONE[r])} style={{ width: `${share(v, of.claimed)}%` }} />)}</div>;
}

/** The money of one bill, above every screen of it: one figure that grows, and the bar. The parts are explained on the result itself. */
export function Money({ of, short }: { of: Totals; short?: boolean }) {
  if (short) return <p className="num text-[14px]/[18px] text-ink-2" data-testid="money"><b className="font-semibold text-ink">Rs {whole(of.payable)}</b> backed, of Rs {whole(of.claimed)}</p>;
  return <p className="flex shrink-0 items-baseline gap-1.5 text-[14px] text-ink-2" data-testid="money"><span className="text-[17px] font-semibold tracking-[-0.015em] text-ink">Rs <Rolling>{whole(of.payable)}</Rolling></span>backed by the papers, of Rs {whole(of.claimed)}</p>;
}
