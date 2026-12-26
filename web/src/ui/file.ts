/** Small look-ups inside a project file. */
import type { BillLine, Box, Figure, Gap, Page, PageStory, Paper, PaperKind, Project, Result, Row } from "../types";
import { getPeople, getPerson } from "../lib/api";
import { isZero } from "../lib/format";
import { brief, PAPER_SHORT } from "../lib/words";

export const BILL: PaperKind[] = ["running_bill", "freight_bill"];
export const freight = (p: Project | undefined) => p?.pack === "freight";
export const paperOf = (p: Project | undefined, pageId: string): Paper | undefined => p?.papers.find((x) => x.page_ids.includes(pageId));
/** The number printed on the page. A paper without printed numbers counts its own pages. */
export const pageNo = (x: Paper, id: string) => { const i = x.page_ids.indexOf(id); return x.page_numbers?.[i] ?? i + 1; };
/** An agreement often comes as two papers, the list of prices and the letter that gives out the work, and the server calls both by one title. Only the one with prices on it keeps that. */
const priced = (x: Paper) => x.rows.some((r) => r.kind === "rate_line");
export const paperTitle = (p: Project | undefined, x: Paper) => (x.kind === "agreement" && !priced(x) && p?.papers.some((y) => y.kind === "agreement" && y.title === x.title && priced(y)) ? (/\bW\.?O\b/i.test(x.number ?? "") ? "Work order" : "Agreement, without prices") : x.title);
export const pageTitle = (p: Project | undefined, page: Pick<Page, "id" | "number">) => { const x = paperOf(p, page.id); return !x ? `Page ${page.number}` : x.page_ids.length > 1 ? `${paperTitle(p, x).replace(/, pages .*$/, "")}, page ${pageNo(x, page.id)}` : paperTitle(p, x); };
export const pageShort = (p: Project | undefined, page: Pick<Page, "id" | "number"> | undefined) => { if (!page) return ""; const x = paperOf(p, page.id); return x ? `${PAPER_SHORT[x.kind]}${x.page_ids.length > 1 ? ` p. ${pageNo(x, page.id)}` : x.number ? ` ${x.number}` : ""}` : `Page ${page.number}`; };
/** The server counts the sheets of a book. On the screen a page has the number that is printed on it. */
export const byPage = (p: Project, pageId: string, where: string) => { const x = paperOf(p, pageId); return x ? where.replace(/\bsheet \d+/, `page ${pageNo(x, pageId)}`) : where; };
export const rowBox = (r: Row): Box | null => { const bs = Object.values(r.figures).flatMap((f) => (f.box ? [f.box] : [])); return bs.length ? bs.reduce((a, b) => ({ ...a, x0: Math.min(a.x0, b.x0), y0: Math.min(a.y0, b.y0), x1: Math.max(a.x1, b.x1), y1: Math.max(a.y1, b.y1) })) : null; };
/** Where a unit is written. No figure holds that place. On the recorded pages it is the narrow box of the row just before its first number; without one the whole row is marked. */
const unitBox = (r: Row, story?: PageStory | null): Box => {
  const head = Object.values(r.figures).flatMap((f) => f.box ?? []).reduce((a, b) => (b.x0 < a.x0 ? b : a)), h = head.y1 - head.y0, off = (b: number[]) => Math.abs(b[1]! + b[3]! - head.y0 - head.y1) / 2;
  const [b] = (story?.stages ?? []).flatMap((s) => s.boxes).filter((b) => b[2]! <= head.x0 && head.x0 - b[2]! < 0.15 && b[2]! - b[0]! < 1.5 * (head.x1 - head.x0) && b[3]! - b[1]! < 2 * h && off(b) < 1.2 * h).sort((a, b) => off(a) - off(b));
  return b ? { page_id: r.page_id, x0: b[0]!, y0: b[1]!, x1: b[2]!, y1: b[3]! } : rowBox(r)!;
};
/** Two papers that count in different units differ in a word. So the words are ringed, one on each page, and not the quantities beside them. */
export const unitWords = (figures: Figure[], rows: Row[], stories?: PageStory[] | null) => [...new Set(figures.flatMap((f) => f.box?.page_id ?? []))].flatMap((id): Figure[] => { const f = figures.find((x) => x.unit && x.box?.page_id === id), row = f && rows.find((r) => Object.values(r.figures).some((g) => g.id === f.id)); return row ? [{ ...f, id: `${f.id}.unit`, field: "unit", text: f.unit, state: "accept", box: unitBox(row, stories?.find((s) => s.page_id === id)) }] : []; });
/** An open figure never shows a reading, so nobody is led by our guess. A list of names can end in the brackets of the reader's own answer; they are not on the paper. */
export const reading = (f: Figure) => (f.state === "accept" ? (f.text ?? "").replace(/\s*\}, \{\s*$/, "") : null);
/** Where a question's figure is, in words. Uses the server's own words when it sends them. */
export const whereOf = (p: Project, q: { figure_id: string; where?: string }) => {
  if (q.where) return byPage(p, q.figure_id.split(".")[0]!, q.where);
  for (const x of p.papers) for (const r of x.rows) if (Object.values(r.figures).some((f) => f.id === q.figure_id)) return [x.title.replace(/, pages .*$/, ""), r.item_no && `item ${r.item_no}`, r.description].filter(Boolean).join(", ");
  return "The row around it";
};
export const itemWord = (p: Project | undefined) => (freight(p) ? "Line" : "Item");
/** What a line of the bill is known by when its words are not: its number, or the place where it stands. */
export const lineTag = (p: Project | undefined, l: BillLine) => (l.item_no ? `${itemWord(p)} ${l.item_no}` : l.where ? l.where.replace(/^./, (c) => c.toUpperCase()) : "A line of the bill");
export const lineName = (p: Project | undefined, l: BillLine) => brief(l.description) || lineTag(p, l);
/** Does the bill ask for money here? A row without an amount and without a quantity needs no decision. Recordings made before the server said so count such a row as unused. */
export const asksMoney = (l: BillLine) => (l.claimed_amount !== null ? !isZero(l.claimed_amount) : l.asks ?? false);
/** The word a line stands under. "No proof found" is said only when no page or row was found: a line that waits for somebody who knows which item it is waits for a person. */
export const resultOf = (l: BillLine): Result => (l.result === "cannot_check" && l.waits_for === "person" ? "ask" : l.result);
/** Held by an engineer, although no paper contradicts it. */
export const keptBack = (l: BillLine) => l.decision === "held" && l.result !== "hold";
/** What is still open, whatever was decided about the lines. */
export const gapsOf = (p: Project): Gap[] => p.gaps ?? [];
/** The same place for a narrow list: "Book p. 42, row 1". */
export const whereShort = (p: Project, q: { figure_id: string; where?: string }) => whereOf(p, q).replace(/^Measurement book, page /, "Book p. ").replace(/^Agreement[^,]*, page /, "Agreement p. ");
/** A person by name, as far as this screen knows it. The demo names its people clerk@demo. */
export const nameOf = (login: string) => { const bare = login.replace(/@demo$/, ""); return getPeople().find((p) => p.login === login)?.name || (getPerson().login === login && getPerson().name) || (!login ? "You" : bare.includes("@") ? bare : bare.replace(/^[a-z]/, (c) => c.toUpperCase())); };
