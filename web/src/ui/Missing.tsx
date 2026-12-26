import { useMemo, useRef, useState, type FormEvent } from "react";
import type { PaperKind, Project, Row, TypedRow } from "../types";
import { fieldName } from "../lib/words";
import { Button, Problem, say } from "./bits";
import { itemWord, nameOf } from "./file";
import { setRight, setRightNow } from "./right";

/** The rows that can be typed on each kind of paper, as milaan/by_person.py takes them: the kind of row, the columns to start with, and every other column such a paper may have. */
const PLAIN = ["quantity", "rate", "amount"], TYPED: Partial<Record<PaperKind, [string, string[], string[]]>> = {
  running_bill: ["bill_line", PLAIN, ["qty_agreement", "agreed_rate", "agreed_amount", "qty_last_bill", "previous_rate", "previous_amount", "qty_this_bill", "qty_upto_date", "upto_rate", "upto_amount", "previous_quantity", "upto_quantity"]],
  last_bill: ["bill_line", PLAIN, ["qty_upto_date", "upto_amount", "upto_quantity"]], agreement: ["rate_line", PLAIN, []], invoice: ["invoice_line", PLAIN, []],
  measurement_book: ["measurement", ["number", "length", "breadth", "depth", "quantity", "total"], []], freight_bill: ["bill_line", ["lr_no", "weight", "rate", "amount"], []],
};
export const canType = (kind?: PaperKind) => !!kind && kind in TYPED;
const LABEL: Record<string, string> = { lr_no: "Receipt no.", total: "Total of the item" };

/** Milaan can't know what it did not see. A person who compares the list with the page says that a row is missing, and types it. The typed row goes through the same checks as any other, with the name of whoever typed it. */
export function Missing({ project, page, kind, rows, flagged, typed, box, marking, mark, clear }: {
  project: Project; page: string; kind?: PaperKind; rows: Row[]; flagged: boolean; typed: TypedRow[];
  /** The place somebody marked on the page, and whether they are doing it now. */ box: number[] | null; marking: boolean; mark: () => void; clear: () => void;
}) {
  const [open, setOpen] = useState(false), [text, setText] = useState<Record<string, string>>({}), [error, setError] = useState(""), [busy, setBusy] = useState(false), first = useRef<HTMLInputElement>(null);
  const [sort, plain, more] = TYPED[kind!] ?? ["", [], []], word = itemWord(project);
  // The columns of this very page, in their order, so that the form looks like the row beside it. Rows somebody typed don't count, or the fields would change places after the first one.
  const cols = useMemo(() => {
    const at = new Map<string, number>(); for (const r of rows) if (r.kind === sort && !typed.some((t) => t.id === r.id)) for (const [k, f] of Object.entries(r.figures)) if ([...plain, ...more].includes(k) && f.box) at.set(k, Math.min(at.get(k) ?? 2, f.box.x0));
    const here = [...at].sort((a, b) => a[1] - b[1]).map(([k]) => k); return [...new Set(here.length > 1 ? [...here, ...(sort === "measurement" ? ["total"] : [])] : plain)];
  }, [rows, typed, kind]);
  const field = (k: string, label: string, wide = false, num = true) => <label key={k} className={wide ? "col-span-full" : undefined}><span className="mb-1 block text-[13px] text-ink-3">{label}</span><input ref={k === "item_no" ? first : undefined} className={`field h-9 w-full text-[14.5px] ${num ? "num" : ""}`} autoComplete="off" spellCheck={false} inputMode={num && k !== "item_no" && k !== "lr_no" ? "decimal" : undefined} value={text[k] ?? ""} onChange={(e) => { setText((t) => ({ ...t, [k]: e.target.value })); setError(""); }} /></label>;
  const save = async (e: FormEvent) => {
    e.preventDefault();
    const figures = Object.fromEntries(cols.flatMap((k) => (text[k]?.trim() ? [[k, text[k]!.trim()]] : [])));
    if (!Object.keys(figures).some((k) => k !== "lr_no")) return setError("Type at least one number of the row, as it is written on the page.");
    setBusy(true); setError("");
    try { await setRight(project.id, page, { add_row: { item_no: text.item_no ?? "", description: text.description ?? "", unit: text.unit ?? "", figures, box } }, "Added. The bill is checked again."); setText({}); clear(); first.current?.focus(); } catch (x) { setError((x as Error).message); }
    setBusy(false);
  };
  const told = (r: TypedRow) => [r.item_no && `${word} ${r.item_no}`, r.description, Object.entries(r.figures).map(([k, v]) => `${(LABEL[k] ?? fieldName(k)).toLowerCase()} ${v}`).join(", ")].filter(Boolean).join(". ");
  return (
    <section className="border-t border-line px-5 py-4 narrow:px-4" aria-label="Missing rows" data-testid="missing-rows">
      <h2 className="text-[14.5px] font-semibold">{flagged ? "A row is missing in this list" : "Is every row of the page in this list?"}</h2>
      <p className="mt-0.5 max-w-[46ch] text-[14px]/[20px] text-ink-2">{flagged ? "Nothing is held for what this page lacks, and what goes out is a draft until the row is here." : "If Milaan left one out, say so, or type it from the page."}</p>
      {!!typed.length && <ul className="mt-3 flex flex-col gap-2">{typed.map((r) => <li key={r.id} className="flex items-start justify-between gap-3 rounded-[10px] bg-hover px-3 py-2 text-[14px]/[20px]"><span className="min-w-0 [overflow-wrap:anywhere]">{told(r)}<small className="block text-[13px] text-ink-3">Typed by {nameOf(r.who).replace(/^You$/, "you")}</small></span><Button size="sm" onClick={() => setRightNow(project.id, page, { drop_row: r.id }, "Taken out. The bill is checked again.")}>Take it out</Button></li>)}</ul>}
      {open ? <form onSubmit={save} className="mt-3.5" onKeyDown={(e) => { if (e.key === "Escape") { e.stopPropagation(); setOpen(false); clear(); } }}>
        <div className="grid grid-cols-[repeat(auto-fill,minmax(104px,1fr))] gap-x-3 gap-y-3">{sort !== "invoice_line" && kind !== "freight_bill" && field("item_no", `${word} no.`)}{kind !== "freight_bill" && field("unit", "Unit", false, false)}{field("description", "The words of the row", true, false)}{cols.map((k) => field(k, LABEL[k] ?? fieldName(k)))}</div>
        <p className="mt-3 flex flex-wrap items-center gap-x-3 gap-y-2 text-[14px] text-ink-2"><Button size="sm" onClick={mark} aria-pressed={marking}>{box ? "Mark it again" : "Mark it on the page"}</Button>{marking ? "Drag a box around the row." : box ? "Marked. The proof will show this place." : "So that others see where it stands."}</p>
        <Problem>{error}</Problem>
        <div className="mt-1 flex flex-wrap gap-2"><Button variant="primary" type="submit" disabled={busy}>{busy ? "Adding" : "Add this row"}</Button><Button onClick={() => { setOpen(false); clear(); }}>{typed.length ? "Done" : "Cancel"}</Button></div>
      </form> : <div className="mt-3.5 flex flex-wrap gap-2">
        {canType(kind) && <Button variant={flagged ? "primary" : "secondary"} onClick={() => { setOpen(true); setTimeout(() => first.current?.focus(), 30); }}>Type the missing row</Button>}
        {flagged ? <Button onClick={() => setRightNow(project.id, page, { rows_missing: false }, "Saved in the history")}>Every row is there now</Button> : <Button onClick={() => { setRightNow(project.id, page, { rows_missing: true }, "Saved. The bill is checked again."); if (!canType(kind)) say("Saved. Say which paper this is, and you can type the row."); }}>A row is missing</Button>}</div>}
    </section>
  );
}
