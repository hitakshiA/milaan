/** Stands in for the server in sample mode (VITE_MOCK=1). Same routes and shapes as milaan/docs/API.md.
 *  To see other states: ?mockfail=bill makes every route holding "bill" fail, ?mockslow=1 answers slowly, ?mockempty=1 has no projects, ?mockodd=questions sends something no screen understands, ?mockstart=setup is a new installation, ?mockstart=token asks for a password. */
import type { Answer, BillLine, Check, Checklist, Event as Entry, Figure, Found, Gap, Page, PageStory, Quality, Paper, PaperKind, Project, Question, Result, Row } from "../types";
import { add, amount, cmp, fromInt, isZero, minus, rs, toInt } from "../lib/format";
import { workbook } from "./xlsx";
import type { Remark } from "../lib/api";
import raw from "../../mock/db.json";

type BaseLine = Omit<BillLine, "version" | "payable_amount" | "result" | "reason" | "check_ids" | "asks" | "link" | "link_hint" | "where"> & { project_id: string };
type Q = Question & { project_id: string; where: string; second_person: boolean; first_answer_by?: string | null; first_text?: string | null };
interface Effect { right: string; figures: string[]; line: string; checks: Record<string, Partial<Check>>; measured: Record<string, string> }
const db = structuredClone(raw) as unknown as { projects: Pick<Project, "id" | "name" | "pack" | "checklist">[]; papers: Paper[]; pages: Page[]; checks: Check[]; lines: BaseLine[]; questions: Q[]; effects: Record<string, Effect> };
const RELEASE = "r0007";
for (const p of db.papers) { p.page_numbers ??= []; for (const r of p.rows) r.said_item ??= null; }
for (const g of db.pages) { g.typed_rows ??= []; g.said_items ??= {}; g.rows_missing ??= false; }
for (const q of db.questions) { q.applies_to ??= []; q.labels ??= []; q.where ??= ""; q.field ??= q.figure_id.split(".").at(-1)!; q.unit ??= ""; q.given_up_by ??= null; }
const look = new URLSearchParams(location.search);
const progress: Record<string, Project["progress"]> = {};
const answered: Record<string, number> = {};
const listeners = new Set<() => void>();
export const subscribe = (f: () => void) => { listeners.add(f); return () => { listeners.delete(f); }; };
const changed = () => listeners.forEach((f) => f());

const figures = new Map<string, Figure>(db.papers.flatMap((p) => [...Object.values(p.fields), ...p.rows.flatMap((r) => Object.values(r.figures))]).map((f) => [f.id, f]));
// One object per figure, also when a header figure is used again inside a row.
for (const p of db.papers) { for (const k in p.fields) p.fields[k] = figures.get(p.fields[k]!.id)!; for (const r of p.rows) for (const k in r.figures) r.figures[k] = figures.get(r.figures[k]!.id)!; }

/* record */
const events: Record<string, Entry[]> = {};
async function log(project: string, who: string, what: string, about: string, before: string | null = null, after: string | null = null, at = new Date().toISOString()) {
  const list = (events[project] ??= []), base = { at, who, what, about, before, after, release: RELEASE };
  const bytes = new TextEncoder().encode((list.at(-1)?.seal ?? "") + JSON.stringify(base));
  const seal = [...new Uint8Array(await crypto.subtle.digest("SHA-256", bytes))].map((b) => b.toString(16).padStart(2, "0")).join("");
  list.push({ ...base, seal });
}
const seeded = (async () => {
  await log("w12", "clerk@demo", "uploaded", "26 pages in 13 files", null, null, "2026-12-23T10:12:00+05:30");
  await log("w12", "Milaan", "read", "26 pages", null, null, "2026-12-23T10:19:00+05:30");
  await log("w12", "Milaan", "solved", "Measurement book, pages 41 to 52", null, null, "2026-12-23T10:20:00+05:30");
  await log("w12", "clerk@demo", "answered", "Measurement book, page 52, row 7", null, "6923", "2026-12-23T11:02:00+05:30");
  await log("w12", "clerk@demo", "answered", "Measurement book, page 52, row 8", null, "6924", "2026-12-23T11:02:30+05:30");
  await log("w12", "Milaan", "checked", "RA Bill 3, 10 lines", null, null, "2026-12-23T11:03:00+05:30");
  await log("fr3", "clerk@demo", "uploaded", "8 pages in 8 files", null, null, "2026-12-23T15:40:00+05:30");
  await log("fr3", "Milaan", "checked", "Freight bill BR/318, 7 lines", null, null, "2026-12-23T15:44:00+05:30");
})();

/* results */
const order: Result[] = ["hold", "ask", "cannot_check", "note", "pass"];
const of = (line: string) => db.checks.filter((c) => c.line_id === line).sort((a, b) => order.indexOf(a.result) - order.indexOf(b.result) || cmp(b.rupees, a.rupees));
const total = (cs: Check[], ...rs: Result[]) => add(...cs.filter((c) => rs.includes(c.result)).map((c) => c.rupees));
function line(l: BaseLine): BillLine {
  const cs = of(l.id), top = cs[0], more = cs.filter((c) => c.result === top?.result).length - 1, open = top?.result === "ask" || top?.result === "cannot_check";
  const { project_id: _, ...rest } = l;
  return { ...rest, asks: !isZero(l.claimed_amount), link: false, link_hint: null, where: "", version: `${l.claimed_qty}/${l.measured_qty}/${cs.map((c) => c.result).join()}`, payable_amount: open && !l.decision ? null : l.decision === "accepted_with_reason" ? l.claimed_amount : minus(l.claimed_amount!, total(cs, "hold", "ask", "cannot_check")), result: top?.result ?? "pass", reason: !top || top.result === "pass" ? "All checks agree" : top.title + (more ? `, and ${more} more` : ""), check_ids: cs.map((c) => c.id) };
}
function money(project: string) {
  let claimed = "0", held = "0", waiting = "0", waiting_paper = "0", held_by_person = "0";
  for (const l of db.lines.filter((x) => x.project_id === project)) {
    const cs = of(l.id); claimed = add(claimed, l.claimed_amount);
    if (l.decision === "accepted_with_reason") continue;
    const h = total(cs, "hold");
    if (l.decision === "held" && isZero(h)) { held = add(held, l.claimed_amount); held_by_person = add(held_by_person, l.claimed_amount); continue; }
    held = add(held, h); waiting = add(waiting, total(cs, "ask", "cannot_check")); if (cs.some((c) => c.result === "cannot_check")) waiting_paper = add(waiting_paper, total(cs, "ask", "cannot_check"));
  }
  return { claimed: add(claimed), payable: minus(minus(claimed, held), waiting), held, waiting, waiting_paper, held_by_person };
}
/** The open points of a bill, in the words of jobs/flow.py. */
function gaps(id: string): Gap[] {
  const at = progressOf(id), g = (kind: string, text: string, draft: boolean, n: number, more: Partial<Gap> = {}): Gap => ({ kind, text, draft, n, page_id: null, line_id: null, ...more });
  if (at.stage !== "done" || !pagesOf(id)) return [g("reading", at.stage !== "done" ? "The papers are still being read, so there is no result yet." : "There are no papers in this bill yet, so there is no result.", true, at.total - at.done)];
  const L = db.lines.filter((l) => l.project_id === id), todo = L.filter((l) => !l.decision), short = db.papers.filter((p) => p.project_id === id).flatMap((p) => p.page_ids).filter((x) => db.pages.find((y) => y.id === x)?.rows_missing), q = queue(id).length, lost = gone.filter((x) => x.project_id === id).length;
  return [...(todo.length ? [g("undecided", `An engineer has decided ${L.length - todo.length || "none"} of ${L.length} lines.`, true, todo.length, { line_id: todo[0]!.id })] : []), ...short.map((x) => g("row_missing", "A row is missing in what was read on a page of the bill.", true, 1, { page_id: x })), ...(q ? [g("questions", `${q} figures are still unclear and wait for a person.`, false, q)] : []), ...(lost ? [g("unreadable", `${lost} figure${lost > 1 ? "s" : ""} could not be read by the person who looked. Somebody else can look again.`, false, lost)] : [])];
}
const gone: Q[] = [];
const done = { stage: "done", done: 0, total: 0 };
const front = (p: Paper) => p.kind === "measurement_book" || p.kind === "lorry_receipt";
const pagesOf = (project: string) => db.papers.filter((p) => p.project_id === project).flatMap((p) => p.page_ids).length;
const progressOf = (id: string) => progress[id] ?? { ...done, done: pagesOf(id), total: pagesOf(id) };
const project = (p: (typeof db.projects)[number]): Project => ({ ...p, release: RELEASE, papers: db.papers.filter((x) => x.project_id === p.id), progress: progressOf(p.id), done_at: state[p.id]?.done ?? null, gone_at: state[p.id]?.gone ?? null, unsure: "0", unsure_lines: 0, ...money(p.id), gaps: gaps(p.id), draft: gaps(p.id).some((g) => g.draft) });
const state: Record<string, { done?: string | null; gone?: string | null }> = {}, notes: Record<string, Remark[]> = {};
const queue = (id: string) => db.questions.filter((q) => q.project_id === id).sort((a, b) => Number(a.second_person) - Number(b.second_person) || cmp(b.rupees, a.rupees));
const publicQ = ({ project_id: _, first_text: __, ...q }: Q) => q;

/* answers */
async function answer(q: Q, who: string, text: string | null) {
  const effect = db.effects[q.id]!, target = db.lines.find((l) => l.id === effect.line)!, norm = (s: string) => (/^[\d.]+$/.test(s) ? fromInt(toInt(s), 4) : s.trim().toUpperCase());
  const right = text !== null && norm(text) === norm(effect.right), agreed = text !== null && q.first_text != null && norm(q.first_text) === norm(text);
  if (text !== null && !right && !agreed && !q.second_person) {
    Object.assign(q, { second_person: true, first_answer_by: who, first_text: text });
    await log(q.project_id, who, "answered", `${q.where}. Does not match the ink, second person asked`, null, text);
    return { settled: [], changed_lines: [], second_person: true };
  }
  db.questions = db.questions.filter((x) => x !== q); if (gone.includes(q)) gone.splice(gone.indexOf(q), 1); if (text === null) gone.push({ ...q, given_up_by: who });
  answered[q.project_id] = (answered[q.project_id] ?? 0) + 1;
  const settled: string[] = [], was = line(target);
  for (const id of effect.figures) {
    const f = figures.get(id)!, main = id === q.figure_id || !id.endsWith("quantity");
    if (text === null) { Object.assign(f, { state: "cannot_read", blocker: "A person could not read this figure either." }); continue; }
    const v = main ? text.trim() : f.candidates[0]!.text;
    Object.assign(f, { text: v, value: /^\d+(\.\d+)?$/.test(v) ? v : null, state: "accept", blocker: null, read_by: "person", proofs: [{ kind: "person", text: `${who} read this from the ink`, figures: [] }] });
    settled.push(id);
  }
  for (const [id, after] of Object.entries(effect.checks)) {
    const c = db.checks.find((x) => x.id === id)!;
    if (text === null) c.steps = [...c.steps.slice(0, 1), "A person looked and could not read it either", "The money stays open until the contractor or the engineer clears it"];
    else if (right) Object.assign(c, after);
    else Object.assign(c, { result: "hold", title: "Two people read a figure that does not fit the other papers", steps: [`${q.where}: read as ${text} by two people`, "It does not match the other papers in the file"] });
  }
  if (right) for (const [id, m] of Object.entries(effect.measured)) db.lines.find((l) => l.id === id)!.measured_qty = m;
  await log(q.project_id, who, "answered", q.where, null, text ?? "can't read");
  const now = line(target);
  if (now.result !== was.result) await log(q.project_id, "Milaan", "checked", `Item ${target.item_no}`, was.result, now.result);
  return { settled, changed_lines: [now] };
}

/* ask the file */
const STOP = new Set("where else is are the a an of in on for which what who when does did do any this that to and or with all show find me item page paper papers file mention mentions covers cover it was were has have there my".split(" "));
function found(r: Row, why: string, only?: Figure): Found | null {
  const f = only ?? Object.values(r.figures).at(-1);
  if (!f?.box || f.state !== "accept") return null;
  const box = only ? f.box : Object.values(r.figures).reduce((b, x) => (x.box ? { ...b, x0: Math.min(b.x0, x.box.x0), y0: Math.min(b.y0, x.box.y0), x1: Math.max(b.x1, x.box.x1), y1: Math.max(b.y1, x.box.y1) } : b), f.box);
  const quote = f.field === "note" ? f.text! : [r.description, ...Object.values(r.figures).filter((x) => x.state === "accept" && x.text).map((x) => x.text)].filter(Boolean).join(", ");
  return { page_id: f.box.page_id, paper_id: r.paper_id, box, quote, p: 0.97, why };
}
/** The server works totals out in find/worked.py; the stand-in knows this one question. */
function addUp(papers: Paper[], question: string): Answer | null {
  if (!/(total|in all).*bill/i.test(question)) return null;
  const bill = papers.find((p) => p.kind === "running_bill"), L = bill?.rows.filter((r) => r.kind === "bill_line" && r.figures.amount) ?? [];
  if (!bill || !L.length) return null;
  const sum = add(...L.map((r) => r.figures.amount!.value ?? "0")), rows = L.map((r) => { const f = r.figures.amount!; return { page_id: r.page_id, paper_id: bill.id, figure_id: f.id, box: f.box, label: `Item ${r.item_no}, ${r.description}`, text: f.text ?? "", value: f.value, state: f.state }; });
  const open = rows.filter((r) => r.state !== "accept").length, shown = `Rs ${Number(sum).toLocaleString("en-IN", { minimumFractionDigits: 2 })}`;
  return { question, found: rows.map((r) => ({ page_id: r.page_id, paper_id: r.paper_id, box: r.box, quote: `${r.label}: ${r.text}`, p: 0.95, why: "used in the sum" })), not_found: false, text: `${shown}, from ${rows.length} lines${open ? "" : ", every figure proven"}.`, linked: [bill.id], best: null, needed: null,
    steps: [{ name: "Understood", text: "Add up every amount in the bill." }, { name: "Worked out", text: `${rows.length} figures added up by plain arithmetic, to the last paisa` }], worked: { status: open ? "partly" : "proven", value: sum, unit: "Rs", shown, proven: rows.length - open, open, rows, part: "" } };
}
function ask(id: string, question: string): Answer {
  const papers = db.papers.filter((p) => p.project_id === id), rows = papers.flatMap((p) => p.rows), hits: Found[] = [];
  const sum = addUp(papers, question);
  if (sum) return sum;
  const item = /\bitem\s+(\d+)/i.exec(question)?.[1], wantsInvoice = /invoice/i.test(question);
  const words = question.toLowerCase().replace(/[?"',]/g, " ").split(/\s+/).filter((w) => w && !STOP.has(w));
  const ids = words.filter((w) => /\d/.test(w) && (w.length > 2));
  if (item && wantsInvoice) for (const r of rows.filter((x) => x.item_no === item && papers.find((p) => p.id === x.paper_id)!.kind === "invoice" && x.figures.quantity)) { const h = found(r, `Linked to item ${item}`, r.figures.quantity); if (h) hits.push(h); }
  else if (ids.length) for (const r of rows) for (const f of Object.values(r.figures)) { if (f.text && ids.includes(f.text.toLowerCase())) { const h = found(r, f.field === "pipe_no" ? "Same pipe number" : f.field === "invoice_no" ? "Same invoice number" : "Same figure", f); if (h) hits.push(h); } }
  else if (words.length) for (const r of rows) { const text = `${r.description} ${Object.values(r.figures).map((f) => f.text ?? "").join(" ")}`.toLowerCase(); if (words.every((w) => text.includes(w.replace(/s$/, "")))) { const h = found(r, "Same words", r.figures.note); if (h) hits.push(h); } }
  const seen = new Set<string>(), few = hits.filter((h) => { const k = `${h.page_id}${JSON.stringify(h.box)}`; return !seen.has(k) && !!seen.add(k); }).slice(0, 12);
  const best = few.length ? 3.4 : 0.31, steps = [...(ids.length ? [{ name: "Same number", text: `${ids[0]!.toUpperCase()} stands on ${few.length} of ${rows.length} pieces of these papers` }] : []), { name: "Same words", text: `${few.length} of ${rows.length} pieces share words with the question` }];
  if (!few.length) return { question, found: [], not_found: true, text: "", linked: [], steps, best, needed: 1.55, worked: null };
  const names = [...new Set(few.map((h) => { const p = papers.find((x) => x.id === h.paper_id)!; return p.page_ids.length > 1 ? `${p.title.replace(/, pages.*/, "")} page ${db.pages.find((g) => g.id === h.page_id)!.number}` : p.title; }))];
  return { question, found: few, not_found: false, text: `Found in ${few.length === 1 ? "one place" : `${few.length} places`}: ${names.join("; ")}.`, linked: [...new Set(few.map((h) => h.paper_id))], steps, best, needed: 1.55, worked: null };
}
function story(id: string): PageStory {
  const F = db.papers.flatMap((p) => p.rows).flatMap((r) => Object.values(r.figures)).filter((f) => f.box?.page_id === id), boxes = F.map((f) => [f.box!.x0, f.box!.y0, f.box!.x1, f.box!.y1]), proved = F.filter((f) => f.state === "accept").length;
  const s = (sid: string, title: string, text: string, looks = 0, b: number[][] = []) => ({ id: sid, title, text, looks, tokens: looks * 6, seconds: looks ? 1.2 : 0, boxes: b });
  return { page_id: id, release: RELEASE, seconds: 9.1, tables: [], marks: [], looks: Object.fromEntries(F.map((f) => [f.id, ["alone in its box", "closer"].map((how) => ({ how, text: f.state === "accept" ? f.text : null, first: null, sure: 0.98 }))])),
    stages: [s("picture", "Picture", "Upright already; flattened"), s("layout", "Lines, boxes and marks", "1 table, 12 rows"), s("page", "The whole page", "One look at everything: words, headings, order", 1), s("boxes", "Every figure alone", `${F.length} boxes, each cut out so that nothing beside it can be guessed from`, F.length, boxes), s("proof", "Proof", `${proved} of ${F.length} figures proved`)] };
}

/* what goes out */
const safe = (s: string) => s.replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" })[c]!);
function note(id: string) {
  const p = db.projects.find((x) => x.id === id)!, mine = db.papers.filter((x) => x.project_id === id), b = mine.find((x) => x.kind === "running_bill" || x.kind === "freight_bill")!;
  const rows = db.lines.filter((l) => l.project_id === id && l.decision !== "accepted_with_reason").flatMap((l) => of(l.id).filter((c) => c.result === "hold" || c.result === "cannot_check").map((c) => ({ l, c })));
  const whole = db.checks.filter((c) => c.id.startsWith(`${id}-bill-`) && c.result === "hold"), held = money(id).held;
  const text = [`To: ${b.party}`, `Subject: ${b.title}, dated ${b.date!.split("-").reverse().join("-")}`, `Work: ${p.name}`, "", `The bill was checked against the papers in the file. Rs ${amount(held)} is held for the reasons below.`, "", ...rows.map(({ l, c }) => `${id === "fr3" ? "Line" : "Item"} ${l.item_no}, ${l.description}: ${c.title}. ${c.steps.slice(0, 2).join(". ")}. ${c.result === "hold" ? `Held: ${rs(c.rupees)}` : "Please send this paper."}`), ...whole.map((c) => `Whole bill: ${c.title}. ${c.steps.at(-1)}.`), "", "Please correct the bill or send the missing papers.", "This checks the papers, not the work at site."].join("\n");
  const html = `<!doctype html><meta charset="utf-8"><style>body{font:15px/1.5 Georgia,serif;color:#222;background:#fdfdfb;margin:36px 44px;max-width:720px}table{border-collapse:collapse;width:100%;margin:18px 0}td,th{border-top:1px solid #bbb;padding:8px 10px 8px 0;text-align:left;vertical-align:top}td.n,th.n{text-align:right;white-space:nowrap;padding-right:0}small{color:#555}</style><p>To: ${safe(b.party!)}<br>Subject: <b>${safe(b.title)}</b>, dated ${b.date!.split("-").reverse().join("-")}<br>Work: ${safe(p.name)}</p><p>The bill was checked against the papers in the file. <b>Rs ${amount(held)}</b> is held for the reasons below.</p><table><tr><th>${id === "fr3" ? "Line" : "Item"}</th><th>Reason</th><th class="n">Held Rs</th></tr>${rows.map(({ l, c }) => `<tr><td>${l.item_no}</td><td><b>${safe(c.title)}</b><br><small>${safe(l.description)}. ${safe(c.steps.slice(0, 2).join(". "))}.</small></td><td class="n">${c.result === "hold" ? amount(c.rupees) : "Paper needed"}</td></tr>`).join("")}${whole.map((c) => `<tr><td>Bill</td><td><b>${safe(c.title)}</b><br><small>${safe(c.steps.at(-1)!)}.</small></td><td class="n">Paper needed</td></tr>`).join("")}</table><p>Please correct the bill or send the missing papers.</p><p><small>This checks the papers, not the work at site.</small></p>`;
  return { html, text };
}
function excel(id: string) {
  const ls = db.lines.filter((l) => l.project_id === id).map(line), n = (s: string | null) => (s === null ? "" : { n: s });
  const rows = ls.map((l, i) => { const r = i + 2, pg = figures.get(of(l.id)[0]?.figures[0] ?? "")?.box?.page_id; return [l.item_no, l.description, l.unit, n(l.claimed_qty), n(l.measured_qty), n(l.claimed_rate), n(l.agreed_rate), n(l.claimed_amount), l.measured_qty === null ? "" : { f: `ROUND(E${r}*G${r},2)` }, l.measured_qty === null ? "" : { f: `H${r}-I${r}` }, l.result, l.reason, pg ? { link: `${location.origin}${location.pathname}#/p/${id}/page/${pg}`, text: "Open page" } : ""]; });
  return workbook("Bill", [["Item", "Work", "Unit", "Claimed qty", "Measured qty", "Bill rate", "Agreement rate", "Claimed Rs", "Measured x agreed Rs", "Difference Rs", "Result", "Reason", "Page"], ...rows, ["", "Total (sample data)", "", "", "", "", "", { f: `SUM(H2:H${rows.length + 1})` }]], [7, 36, 8, 13, 13, 12, 14, 15, 20, 14, 13, 48, 12]);
}
const release = {
  id: "r0007", number: 7, numbered: true, made_at: "2026-12-23T09:00:00+05:30", hash: "sample", step_ids: {},
  parts: { weights: { "reading model": "Patram, tuned", "second look": "Patram, plain" }, rules: ["construction", "freight"], prompts: "sample", tables: "sample" },
  tests: [
    { test: "Handwritten rows closed with no person", result: "726 of about 1,020", note: "0 wrong. 130 answers settled the rest. These pages are no longer blind, so a fresh test comes first." },
    { test: "Handwritten numbers missed by search", result: "Fewer than 1 in 100", note: "Normal search on the best text missed 12 in 100" },
    { test: "Reads lost when the machine is killed mid-job", result: "0 of 1,200" }, { test: "Urgent page while a big file is loading", result: "6 seconds" }, { test: "Fresh handwritten pages, blind", result: "Not run yet" },
  ],
};

const bend = (from: number, to: number, a: number, b: number) => Array.from({ length: 24 }, (_, i) => { const t = i / 23; return [from + (to - from) * t, a + (b - a) * t ** 2.6]; });
const quality: Quality = {
  measured: "a day in the sample", reader: "Drawn numbers for tests", blind: [{ name: "First test", bills: 4, pages: 8, figures: 200, right: 120, accepted: 80, all_accepted: 96, wrong: 2, unseen: 60 }, { name: "Second test, after repairs", bills: 2, pages: 4, figures: 100, right: 78, accepted: 46, all_accepted: 57, wrong: 0, unseen: 11 }], asked: 9, unseen: 24, damage_figures: 100, real_file: { name: "A drawn file", about: "Papers drawn for tests", pages: 26 }, real: [{ name: "Rows of the book", figures: 388, right: 378, accepted: 338, wrong: 0 }, { name: "Totals", figures: 41, right: 30, accepted: 25, wrong: 0 }, { name: "Lines of the bill", figures: 81, right: 81, accepted: 81, wrong: 0 }],
  trade: { papers: 200, figures: 1700, practice: 800, promise: 0.01, proof: { share: 0.52, error: 0.0011, accepted: 890, wrong: 1 }, chosen: { share: 0.8, error: 0.003, accepted: 1360, wrong: 4 }, curves: [{ id: "look", name: "How sure one look is", points: bend(0.02, 1, 0.005, 0.034) }, { id: "agree", name: "All looks agree", points: bend(0.02, 0.93, 0, 0.0195) }, { id: "proof", name: "Proof, or all looks agree", points: bend(0.52, 0.947, 0.0011, 0.0187) }] },
  damage: ["Copy of a copy", "Stains"].flatMap((name) => [1, 2, 3].map((level) => ({ name, level, right: 0.95 - level * 0.1, accepted: 0.8 - level * 0.12, wrong: 0 }))),
  languages: [{ name: "English", pictures: 299, plain: 95.3, tuned: 95.9 }, { name: "Hindi", pictures: 228, plain: 75.6, tuned: 74.2 }], search: [{ value: "98.6%", text: "The right page is among the first five", note: "", step: null }], speed: [{ value: "9 s", text: "A page, from picture to proof", note: "", step: null }],
};

/* new uploads */
const GUESS: [RegExp, PaperKind][] = [[/agree|contract/i, "agreement"], [/mb|measure|book/i, "measurement_book"], [/inv/i, "invoice"], [/test|cube|cert/i, "test_report"], [/last|prev|ra.?bill.?[12]\b/i, "last_bill"], [/bill/i, "running_bill"]];
const NEED: Record<string, [PaperKind, string[]][]> = Object.fromEntries(db.projects.map((p) => [p.pack, p.checklist.map((c) => [c.kind, c.needed_for])]));
async function upload(id: string, files: File[], who: string) {
  const p = db.projects.find((x) => x.id === id)!, k = db.papers.length;
  if (files.some((f) => !/\.(pdf|jpe?g|png|tiff?|webp|heic)$/i.test(f.name))) return fail(415, "wrong_type", "Milaan reads PDF, JPG, PNG, TIFF, WEBP and HEIC files. No file was added.");
  await log(id, who, "uploaded", `${files.length} ${files.length === 1 ? "file" : "files"}`);
  const stages = ["prepare", "read", "solve", "check"];
  let s = 0, d = 0;
  const step = () => {
    if (d < files.length) d++; else { s++; d = 0; }
    if (s < stages.length) { progress[id] = { stage: stages[s]!, done: d, total: files.length }; changed(); setTimeout(step, 350); return; }
    files.forEach((f, i) => {
      const kind = GUESS.find(([re]) => re.test(f.name))?.[1] ?? "other", pid = `up${k + i}`;
      const kindHere: PaperKind = p.pack === "freight" ? (({ agreement: "rate_contract", measurement_book: "lorry_receipt", running_bill: "freight_bill" }) as Partial<Record<PaperKind, PaperKind>>)[kind] ?? "other" : kind;
      db.papers.push({ id: pid, project_id: id, kind: kindHere, title: f.name, number: null, date: null, party: null, page_ids: [], page_numbers: [], fields: {}, rows: [], short_pages: [] });
      p.checklist = p.checklist.map((c) => (c.kind === kindHere ? { ...c, state: "present", paper_ids: [...c.paper_ids, pid] } : c));
    });
    delete progress[id]; changed();
  };
  progress[id] = { stage: "prepare", done: 0, total: files.length }; setTimeout(step, 350);
  return json({ job_id: `job-${k}`, pages: files.length });
}

const shown = (path: string) => { const q = new URLSearchParams(path.split("?")[1] ?? ""), show = q.get("show") ?? "open", words = (q.get("q") ?? "").toLowerCase().split(/\s+/).filter(Boolean); return db.projects.filter((p) => { const s = state[p.id]; return (show === "bin" ? !!s?.gone : !s?.gone && (show === "done") === !!s?.done) && words.every((w) => p.name.toLowerCase().includes(w)); }); };
const machine = () => ({ bills: db.projects.length, pages: db.pages.length, read: db.pages.length, waiting: 0, failed: 0, bytes: 48e6, seconds_per_page: 9.1, version: "0.9.0", database_bytes: 31e6, database: "Sample", disk_free: 210e9, disk_total: 500e9, up_since: "2026-12-23T09:00:00+05:30", last_backup: null, release: RELEASE, auth: "demo", engine: "sample", health: { status: "ok", database: true, can_read: true, readers: 1, waiting_seconds: null, last_read: null, models: [], queue: {} } });

/* spot check and site list, in the server's shapes */
const seen: Record<string, string[]> = {};
const spots = db.questions.map((q) => ({ id: `spot-${q.id}`, crop_url: q.crop_url, context_url: q.context_url }));
const spotState = () => ({ auto_accept: true, checked: 41 + Object.values(seen).filter((x) => x.length > 1).length, wrong: 0, unclear: 1, stop_reason: null });
function sitePlan(id: string) {
  const rate = (r: Row) => db.lines.find((l) => l.project_id === id && l.item_no === r.item_no)?.agreed_rate;
  const rows = db.papers.filter((p) => p.kind === "measurement_book" && db.projects.some((x) => x.id === id && project(x).papers.some((y) => y.id === p.id))).flatMap((p) => p.rows.map((r) => ({ p, r, q: r.figures.quantity?.text, rate: rate(r) }))).filter((x) => x.q && x.rate);
  const picks = rows.map(({ p, r, q, rate }, i) => ({ row_id: r.id, paper_id: p.id, page_id: r.page_id, where: `row ${i % 9 + 1}, page ${p.page_numbers?.[p.page_ids.indexOf(r.page_id)] ?? p.page_ids.indexOf(r.page_id) + 1}`, item_no: r.item_no ?? "", description: r.description, value: fromInt((toInt(q!) * toInt(rate!)) / 1000000n), why: i % 3 ? "random" : "risk: high value" })).sort((a, b) => cmp(b.value, a.value));
  const all = add(...picks.map((x) => x.value)), list = (officer: string, wanted: string, n: number) => { const mine = picks.slice(0, n), v = add(...mine.map((x) => x.value)); return { officer, percent_wanted: wanted, percent_covered: isZero(all) ? "0" : fromInt((toInt(v) * 100000000n) / toInt(all), 1), value_covered: v, picks: mine }; };
  return { value: all, lists: [list("assistant_engineer", "50", Math.ceil(picks.length / 3)), list("engineer_in_charge", "10", Math.ceil(picks.length / 10))], not_priced: [], text: "This plan says where to look. It does not say the work was done." };
}

const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
const fail = (status: number, code: string, error: string) => json({ error, code }, status);

export async function handle(path: string, init: RequestInit): Promise<Response> {
  await seeded;
  await new Promise((ok) => setTimeout(ok, look.has("mockslow") ? 60000 : 90));
  const bad = look.get("mockfail");
  if (look.has("mockodd") && path.endsWith(look.get("mockodd")!)) return json([{}]);
  if (bad && path.includes(bad)) return fail(503, "sample_failure", "The database did not answer. Your work so far is saved.");
  const [, a = "", b = "", c = ""] = path.split("?")[0]!.split("/").map(decodeURIComponent), post = init.method === "POST", who = new Headers(init.headers).get("X-Person") ?? "";
  const body = post && typeof init.body === "string" ? JSON.parse(init.body) as Record<string, string | boolean> : {};
  if (a === "release") return json(release);
  const start = look.get("mockstart");
  if (a === "start") return json({ auth: start ? "token" : "demo", setup: start === "setup" });
  if (start) return fail(401, "sign_in", "Sign in first.");
  if (a === "system") return json(machine());
  if (a === "office") return json({ id: "demo", name: "Demo office", mode: "shadow", auto_cap: "0", auto_accept: false, why: null, bin_days: 30, public_url: "", inbox: "", counts: { open: db.projects.length, done: 0, bin: 0 } });
  if (a === "keys") return json([]);
  if (a === "people") return json([{ login: "clerk@demo", name: "Clerk", role: "clerk" }, { login: "clerk2@demo", name: "Second clerk", role: "clerk" }, { login: "engineer@demo", name: "Engineer", role: "engineer" }]);
  if (a === "samples") return json([]);
  if (a === "quality") return json(quality);
  if (a === "pages" && c === "open") return fail(409, "not_set_aside", "This page is not set aside.");
  if (a === "pages" && c === "reading") return json(story(b));
  if (a === "projects" && !b) {
    if (!post) return json(look.has("mockempty") ? [] : shown(path).map((p) => { const { papers, checklist: _, release: __, ...rest } = project(p), first = [...papers].sort((a, b) => Number(front(b)) - Number(front(a))).flatMap((x) => x.page_ids); return { ...rest, open_points: rest.gaps.map((g) => g.text), questions: queue(p.id).length, undecided: 0, pages: first.length, cover: first.slice(0, 3).map((g) => db.pages.find((x) => x.id === g)!.image_url) }; }));
    const id = `new-${db.projects.length}`, pack = String(body.pack);
    db.projects.push({ id, name: String(body.name), pack, checklist: NEED[pack]!.map(([kind, needed_for]): Checklist => ({ kind, needed_for, state: "paper_missing", paper_ids: [] })) });
    await log(id, who, "created", String(body.name));
    return json(project(db.projects.at(-1)!), 201);
  }
  if (a === "spot-checks") {
    const mine = spots.filter((x) => !(seen[x.id] ?? []).includes(who));
    if (b === "status") return json(spotState());
    if (!b) return json(mine.map(({ id, crop_url, context_url }) => ({ id, crop_url, context_url, text: "What is written in the ring?" })));
    if (!mine.some((x) => x.id === b)) return fail(409, "already_answered", "You have already checked this one. The second look must be another person's.");
    (seen[b] ??= []).push(who); return json(spotState());
  }
  if (a === "projects") {
    const p = db.projects.find((x) => x.id === b);
    if (!p) return fail(404, "no_project", "This project file does not exist.");
    const now = new Date().toISOString();
    if (init.method === "DELETE") { (state[b] ??= {}).gone = now; await log(b, who, "put_in_bin", "project", null, null); changed(); return json({ id: b, days: 30 }); }
    if (!c && post) { if (body.name) { await log(b, who, "renamed", "project", p.name, String(body.name)); p.name = String(body.name); } if (body.done && gaps(b).length && !String(body.why ?? "").trim()) return fail(409, "still_open", `${gaps(b).map((g) => g.text).join(" ")} To finish this bill anyway, write down why.`); if (typeof body.done === "boolean") { (state[b] ??= {}).done = body.done ? now : null; await log(b, who, body.done ? "finished" : "taken_up_again", "project"); } changed(); return json(project(p)); }
    if (c === "restore") { (state[b] ??= {}).gone = null; await log(b, who, "taken_from_bin", "project"); changed(); return json({ id: b }); }
    if (c === "notes" && !post) return json(notes[b] ?? []);
    if (c === "notes") { const n: Remark = { id: `n${now}`, line_id: (body.line_id as string) || null, page_id: (body.page_id as string) || null, text: String(body.text), who, at: now }; (notes[b] ??= []).push(n); await log(b, who, "noted", n.line_id ? `line ${n.line_id}` : "project", null, n.text); return json(n, 201); }
    if (c === "bundle.zip") { await log(b, who, "exported", "everything as one zip"); return new Response(new Blob(["PK"])); }
    if (!c) return json(project(p));
    if (c === "pages") return json(project(p).papers.flatMap((x) => x.page_ids.map((g) => { const y = db.pages.find((z) => z.id === g)!; return { id: g, number: y.number, name: x.title, state: "read", image_url: y.image_url, width: y.width, height: y.height, rows_missing: y.rows_missing, typed_rows: y.typed_rows }; })));
    if (c === "files") return upload(b, (init.body as FormData).getAll("files") as File[], who);
    if (c === "bill") return json({ lines: db.lines.filter((l) => l.project_id === b).map(line), checks: db.checks.filter((x) => x.id.startsWith(`${b}-`)) });
    if (c === "questions") return json(queue(b).map(publicQ));
    if (c === "unreadable") return json(gone.filter((x) => x.project_id === b).map(publicQ));
    if (c === "ask") return json(ask(b, String(body.question)));
    if (c === "site-plan") return json(sitePlan(b));
    if (c === "costs") return json({ pages: db.pages.filter((g) => db.papers.some((x) => x.page_ids.includes(g.id) && project(p).papers.some((y) => y.id === x.id))).length, pages_reused: 0, machine_seconds_per_page: 2.4, tokens_per_page: 2100, cost_per_page: 0.0022, currency: "USD" });
    if (c === "record") return json({ events: events[b] ?? [], sealed: true, problem: null });
    if (c === "note" && path.split("?")[0]!.endsWith("/sent")) { await log(b, who, "exported", "Note to the contractor"); return json(note(b)); }
    if (c === "note" || c === "export.xlsx") {
      if (!db.lines.some((l) => l.project_id === b)) return fail(409, "paper_missing", "There is no bill in this file yet, so there is nothing to send.");
      if (c === "note") return json(note(b));
      await log(b, who, "exported", "Excel workbook"); return new Response(excel(b));
    }
  }
  if (a === "lines") {
    const l = db.lines.find((x) => x.id === b);
    if (!l) return fail(404, "no_line", "This bill line does not exist.");
    if (c === "decision") {
      if (!who.startsWith("engineer")) return fail(403, "engineer_only", "Only an engineer can decide money.");
      if (body.decision === "accepted_with_reason" && !String(body.reason ?? "").trim()) return fail(422, "reason_needed", "Write a reason to accept a held line.");
      const before = l.decision; Object.assign(l, { decision: body.decision, decided_by: who, decision_reason: body.reason || null });
      await log(l.project_id, who, "decided", `Item ${l.item_no}${body.reason ? `. Reason: ${String(body.reason)}` : ""}`, before, String(body.decision)); return json(line(l));
    }
    const checks = of(b), figs = Object.fromEntries([...new Set(checks.flatMap((x) => x.figures))].map((id) => [id, figures.get(id)!])), ids = new Set(Object.values(figs).flatMap((f) => (f.box ? [f.box.page_id] : [])));
    return json({ line: line(l), checks, figures: figs, pages: Object.fromEntries(db.pages.filter((g) => ids.has(g.id)).map((g) => [g.id, g])) });
  }
  if (a === "checks") {
    const x = db.checks.find((k) => k.id === b);
    if (!x) return fail(404, "no_check", "This check is not on the bill.");
    const figs = Object.fromEntries(x.figures.map((id) => [id, figures.get(id)!])), ids = new Set(Object.values(figs).flatMap((f) => (f?.box ? [f.box.page_id] : []))), l = db.lines.find((y) => y.id === x.line_id);
    return json({ line: l ? line(l) : null, checks: [x], figures: figs, pages: Object.fromEntries(db.pages.filter((g) => ids.has(g.id)).map((g) => [g.id, g])) });
  }
  if (a === "questions" && c === "answer") {
    const q = db.questions.find((x) => x.id === b) ?? gone.find((x) => x.id === b);
    if (!q) return fail(409, "already_answered", "Someone has already answered this question.");
    if (q.second_person && q.first_answer_by === who) return fail(409, "needs_other_person", "You answered this one already. A second person must look at it.");
    const r = await answer(q, who, body.cannot_read ? null : String(body.text));
    const next = queue(q.project_id).find((x) => x.first_answer_by !== who); return json({ ...r, next: next ? publicQ(next) : null });
  }
  if (a === "pages" && post && !c) {
    const g = db.pages.find((x) => x.id === b), paper = db.papers.find((p) => p.id === g?.paper_id), change = body as unknown as { rows_missing?: boolean; add_row?: { item_no: string; description: string; unit: string; figures: Record<string, string>; box: number[] | null }; drop_row?: string };
    if (!g || !paper) return fail(404, "not_found", "There is no such page.");
    const name = `page ${b}`;
    if (typeof change.rows_missing === "boolean") { g.rows_missing = change.rows_missing; await log(paper.project_id, who, change.rows_missing ? "row_missing" : "rows_complete", name); }
    if (change.add_row) {
      const { box, figures: typed, ...rest } = change.add_row, id = `${b}.p${g.typed_rows.length + 1}`, wrong = Object.entries(typed).find(([, v]) => !/^[\d.,]+$/.test(v)); if (wrong) return fail(422, "not_a_number", `Type a number for ${wrong[0].replace(/_/g, " ")}, as it is written on the page.`);
      const row: Row = { id, paper_id: paper.id, page_id: b, order: paper.rows.length, basis: null, kind: "bill_line", item_no: rest.item_no || null, said_item: null, description: rest.description, slip: "none", slip_text: null, should_be: null, figures: Object.fromEntries(Object.entries(typed).map(([k, v]) => [k, { id: `${id}.${k}`, field: k, text: v, value: v.replace(/,/g, ""), unit: rest.unit || null, state: "accept", read_by: "person", candidates: [], proofs: [{ kind: "person", text: `${who} typed it from the page`, figures: [] }], blocker: null, box: box ? { page_id: b, x0: box[0]!, y0: box[1]!, x1: box[2]!, y1: box[3]! } : null } as unknown as Figure])) };
      paper.rows.push(row); g.typed_rows.push({ id, kind: "bill_line", ...rest, figures: typed, box, who, at: new Date().toISOString() }); await log(paper.project_id, who, "row_typed", name, null, Object.values(typed).join(" "));
    }
    if (change.drop_row) { g.typed_rows = g.typed_rows.filter((r) => r.id !== change.drop_row); paper.rows = paper.rows.filter((r) => r.id !== change.drop_row); await log(paper.project_id, who, "row_taken_out", name); }
    changed(); return json({ pending: false, read_again: false });
  }
  if (a === "papers") { const p = db.papers.find((x) => x.id === b); return p ? json(p) : fail(404, "no_paper", "This paper is not in the file."); }
  if (a === "pages") { const g = db.pages.find((x) => x.id === b); return g ? json({ page: g, rows: db.papers.find((p) => p.id === g.paper_id)!.rows.filter((r) => r.page_id === b) }) : fail(404, "no_page", "This page is not in the file."); }
  return fail(404, "no_route", "This address does not exist.");
}
