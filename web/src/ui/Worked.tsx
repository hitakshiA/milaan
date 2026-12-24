import { useState } from "react";
import type { Page, Project, Worked as Sum } from "../types";
import { cn } from "../kit/cn";
import { amount } from "../lib/format";
import { Cut, Glyph } from "./bits";
import { pageShort } from "./file";

const FEW = 12;

/** An answer that was worked out: the figure first, then every row that went into it. A row opens its place on the page. */
export function Worked({ sum, text, pages, project, on, pick }: { sum: Sum; text: string; pages: Record<string, Page> | undefined; project: Project; on: number; pick: (i: number) => void }) {
  const [all, setAll] = useState(false), rows = all ? sum.rows : sum.rows.slice(0, FEW), left = sum.rows.length - rows.length, counted = !sum.rows.some((r) => r.figure_id);
  const rest = sum.shown && text.startsWith(`${sum.shown}, `) ? text.slice(sum.shown.length + 2) : sum.shown && text.startsWith(`${sum.shown} `) ? text.slice(sum.shown.length + 1) : text, words = rest.charAt(0).toUpperCase() + rest.slice(1);      // the figure stands above in large type already
  return (
    <div className="mt-3">
      {sum.shown && <p className="num text-[34px]/[42px] font-semibold tracking-[-0.028em] whitespace-normal" data-testid="worked">{sum.shown}</p>}
      <p className={cn("text-[15px]/[23px] text-ink-2", sum.shown && "mt-1")}>{words}</p>
      {!!sum.rows.length && <>
        {!counted && <p className="mt-3 flex items-center gap-4 text-[14px] font-medium"><span className="inline-flex items-center gap-1.5 text-tie"><Glyph result="pass" />{sum.proven} proven</span>{sum.open > 0 && <span className="inline-flex items-center gap-1.5 text-wait"><Glyph result="ask" />{sum.open} open</span>}</p>}
        <ol className="mt-3 border-t border-line">{rows.map((r, i) => { const page = pages?.[r.page_id], sure = r.state === "accept"; return (
          <li key={i} data-on={i === on} className={cn("relative grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-4 border-b border-line py-2.5 transition-colors", i === on ? "bg-sunk" : "hover:bg-hover")}>
            <div className="min-w-0 pl-2"><button type="button" className="cover block w-full truncate text-left text-[14px]" aria-pressed={i === on} title={r.label} onClick={() => pick(i)}>{r.label}</button><small className="text-[13px] text-ink-3">{page ? pageShort(project, page) : ""}{sure ? "" : ", not proven yet"}</small></div>
            {r.text && <div className="flex items-center gap-3 pr-2">{page && r.box && <Cut page={page} box={r.box} height={26} maxWidth={96} label={`Ink: ${r.text}`} />}<b className={cn("num min-w-[84px] text-right font-medium", !sure && "text-wait")}>{sum.unit === "Rs" && r.value != null ? amount(r.value) : r.text}</b></div>}
          </li>); })}</ol>
        {left > 0 && <button type="button" className="link -ml-2 mt-2 rounded-lg px-2 py-1.5 text-[14px] font-medium text-ink-2 hover:bg-hover hover:text-ink" onClick={() => setAll(true)}>Show all {sum.rows.length} rows</button>}
      </>}
    </div>
  );
}
