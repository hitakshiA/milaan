import type { Check, Figure, Page, Project, Row } from "../types";
import { cn } from "../kit/cn";
import { fieldName, SIZES } from "../lib/words";
import { Cut } from "./bits";
import { pageShort, reading } from "./file";

/** The tally line: the ink itself, joined by x, = or a not-equal sign. */
export function Tally({ check, figures, pages, rows, project, pick, active }: { check: Check; figures: Figure[]; pages: Record<string, Page>; rows: Row[]; project: Project; pick?: (id: string) => void; active?: string | null }) {
  const used = figures.filter((f) => f.box && pages[f.box.page_id]), bad = rows.find((r) => (r.slip === "product_wrong" || r.slip === "factor_mismatch") && Object.values(r.figures).some((f) => check.figures.includes(f.id)));
  // A wrongly multiplied row is always shown whole, also when the check names only its quantity.
  const whole = bad && check.result === "hold" ? [...SIZES, "quantity", "rate", "amount"].flatMap((k) => (bad.figures[k]?.box && pages[bad.figures[k].box.page_id] ? [bad.figures[k]] : [])) : [], cut = whole.length > 2 ? whole : used, rowOf = (f: Figure) => rows.find((r) => Object.values(r.figures).some((g) => g.id === f.id));
  if (!cut.length) return null;
  // One row of the book with its sizes reads as a sum. Otherwise the first two figures are set against each other.
  const first = rowOf(cut[0]!), inRow = cut.filter((f) => first && rowOf(f)?.id === first.id), sizes = inRow.filter((f) => SIZES.includes(f.field)), result = inRow.find((f) => f.field === "quantity" || f.field === "amount");
  const bill = inRow.find((f) => f.field === "quantity"), rate = inRow.find((f) => f.field === "rate"), isAmount = result?.field === "amount" || (!!rate && inRow.some((f) => f.field === "amount"));
  let parts: [string, Figure][];
  if (isAmount && bill && rate) { const a = inRow.find((f) => f.field === "amount")!; parts = [["", bill], ["×", rate], [check.result === "hold" ? "≠" : "=", a]]; }
  else if (sizes.length > 1 && result) { const open = inRow.some((f) => f.state !== "accept"); parts = [...sizes.map((f, i): [string, Figure] => [i ? "×" : "", f]), [open ? "?" : first!.slip === "product_wrong" || first!.slip === "factor_mismatch" ? "≠" : "=", result]]; }
  else { const same = cut.length === 2 && cut.every((f) => f.state === "accept"); parts = cut.slice(0, cut.length > 2 && !same ? 4 : 2).map((f, i) => [i === 1 ? (same && check.result === "hold" ? (/limit/.test(check.rule) ? "<" : "≠") : same && check.result === "pass" ? "=" : "") : "", f]); if (cut.length > 2 && check.result === "ask") parts = parts.slice(0, 1); }
  const n = parts.length, max = n > 4 ? 54 : n > 3 ? 74 : n === 3 ? 104 : 150, broken = check.result === "hold";
  return (
    <div className={cn("tally flex flex-wrap items-start gap-y-3", parts.some(([op], i) => i > 0 && !op) && "-ml-3")} data-terms={n}>{parts.map(([op, f]) => (
      <span className={cn("flex items-start", !op && parts.some(([o], k) => k > 0 && !o) && "ml-3")} key={f.id}>{op && <b className={cn("grid h-[52px] place-items-center font-medium", n > 3 ? "w-[18px] text-[15px]" : "w-8 text-[19px]", op === "≠" || op === "<" ? "text-hold" : op === "?" ? "text-wait" : op === "=" ? "text-tie" : "text-ink-3")} data-op={op} role="img" aria-label={({ "≠": "is not", "<": "is less than", "=": "is", "×": "times", "?": "may be" })[op]}>{op}</b>}
        <button type="button" disabled={!pick} data-term={f.id} onClick={() => pick?.(f.id)} className={cn("flex flex-col items-start rounded-[9px] text-left transition-colors", pick && "hover:bg-hover")}>
          <span className={cn("grid h-[52px] place-items-center rounded-[9px] bg-white p-[3px] shadow-card transition-shadow", f.id === active && (broken ? "shadow-[0_0_0_2px_var(--hold-line)]" : "shadow-[0_0_0_2px_var(--tie-line)]"))}><Cut page={pages[f.box!.page_id]!} box={f.box!} height={46} maxWidth={max} label={`Ink of ${fieldName(f.field)}`} /></span>
          <span className="num mt-1.5 px-1 text-[15px] font-semibold">{reading(f) ?? <span className="text-wait">open</span>}</span><small className="px-1 pb-1 text-[12.5px]/[16px] text-ink-3">{n > 2 ? fieldName(f.field) : `${pageShort(project, pages[f.box!.page_id])}, ${fieldName(f.field).toLowerCase()}`}</small></button></span>
    ))}</div>
  );
}
