/** Small look-ups inside a project file. */
import type { Box, Figure, Page, Paper, PaperKind, Project, Row } from "../types";
import { PAPER_SHORT } from "../lib/words";

export const BILL: PaperKind[] = ["running_bill", "freight_bill"];
export const freight = (p: Project | undefined) => p?.pack === "freight";
export const paperOf = (p: Project | undefined, pageId: string): Paper | undefined => p?.papers.find((x) => x.page_ids.includes(pageId));
/** The number printed on the page. A paper without printed numbers counts its own pages. */
export const pageNo = (x: Paper, id: string, given?: number) => { const i = x.page_ids.indexOf(id); return x.page_numbers?.[i] ?? (x.page_numbers?.length ? i + 1 : given ?? i + 1); };
export const pageTitle = (p: Project | undefined, page: Pick<Page, "id" | "number">) => { const x = paperOf(p, page.id); return !x ? `Page ${page.number}` : x.page_ids.length > 1 ? `${x.title.replace(/, pages .*$/, "")}, page ${pageNo(x, page.id, page.number)}` : x.title; };
export const pageShort = (p: Project | undefined, page: Pick<Page, "id" | "number"> | undefined) => { if (!page) return ""; const x = paperOf(p, page.id); return x ? `${PAPER_SHORT[x.kind]}${x.page_ids.length > 1 ? ` p. ${pageNo(x, page.id, page.number)}` : x.number ? ` ${x.number}` : ""}` : `Page ${page.number}`; };
export const rowBox = (r: Row): Box | null => { const bs = Object.values(r.figures).flatMap((f) => (f.box ? [f.box] : [])); return bs.length ? bs.reduce((a, b) => ({ ...a, x0: Math.min(a.x0, b.x0), y0: Math.min(a.y0, b.y0), x1: Math.max(a.x1, b.x1), y1: Math.max(a.y1, b.y1) })) : null; };
/** An open figure never shows a reading, so nobody is led by our guess. */
export const reading = (f: Figure) => (f.state === "accept" ? f.text ?? "" : null);
/** Where a question's figure is, in words. Uses the server's own words when it sends them. */
export const whereOf = (p: Project, q: { figure_id: string; where?: string }) => {
  if (q.where) return q.where;
  for (const x of p.papers) for (const r of x.rows) if (Object.values(r.figures).some((f) => f.id === q.figure_id)) return [x.title.replace(/, pages .*$/, ""), r.item_no && `item ${r.item_no}`, r.description].filter(Boolean).join(", ");
  return "The row around it";
};
export const itemWord = (p: Project | undefined) => (freight(p) ? "Line" : "Item");
/** The same place for a narrow list: "Book p. 42, row 1". */
export const whereShort = (p: Project, q: { figure_id: string; where?: string }) => whereOf(p, q).replace(/^Measurement book, page /, "Book p. ").replace(/^Agreement[^,]*, page /, "Agreement p. ");
