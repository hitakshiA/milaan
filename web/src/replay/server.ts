/** Stands in for the server in the online copy (VITE_REPLAY=1): no machine is running behind it. Every page, figure, answer and step of the bill was recorded from a real Milaan by samples/record.py.
 *  What a person does here (read a figure, decide, send) goes on from that recording and stays in this browser tab. */
import type { Answer, BillLine, Check, Event as Entry, Figure, Page, PageStory, Project, Quality, Question, Row } from "../types";
import { FOLDER } from "./picture";
import type { Bill, Costs, LivePage, ProjectSummary, RecordList, Release, Sample, Session, SitePlan, Spot, SpotStatus } from "../lib/api";

export type Change = { "=": unknown } | { o: Record<string, Change>; x?: string[]; i?: string[]; l?: number };
interface State { project: Project; bill: Bill; questions: Question[]; record: RecordList; note: { html: string; text: string }; "site-plan": SitePlan; costs: Costs }
interface Moment { t: number; progress: Project["progress"]; pages: Record<string, LivePage["state"]>; money: Record<string, string>; papers: number; checklist: Project["checklist"] }
interface Base extends State { people: Session[]; sample: Sample; summary: ProjectSummary; film: Moment[]; pages: Record<string, Page>; names: Record<string, string>; release: Release; quality: Quality; spots: Spot[]; spot: SpotStatus }
interface Step { q: string; text: string; who: string; settled: string[]; second: boolean; lines: string[]; change: Partial<Record<keyof State, Change>> }
type Did = { do: "answer"; q: string; text: string | null; who: string } | { do: "decide"; line: string; decision: string; reason: string | null; who: string; at: string } | { do: "sent"; what: string; who: string; at: string } | { do: "spot"; id: string; text: string | null; who: string };

const fetched = new Map<string, Promise<unknown>>();
const file = <T,>(name: string) => { if (!fetched.has(name)) fetched.set(name, fetch(`${FOLDER}${name}?${__BUILD__}`).then((r) => r.json())); return fetched.get(name) as Promise<T>; };

/** Does what samples/record.py change() wrote down. The old value is left as it was. */
export function apply<T>(was: T, c: Change): T {
  if ("=" in c) return c["="] as T;
  if (c.i) { const by = new Map((was as { id: string }[]).map((x) => [x.id, x])); return c.i.map((id) => (c.o[id] ? apply(by.get(id), c.o[id]!) : by.get(id))) as T; }
  if (c.l !== undefined) return Array.from({ length: c.l }, (_, i) => (c.o[i] ? apply((was as unknown[])[i], c.o[i]!) : (was as unknown[])[i])) as T;
  const out = { ...(was as Record<string, unknown>) };
  for (const k of c.x ?? []) delete out[k];
  for (const [k, v] of Object.entries(c.o)) out[k] = apply(out[k], v);
  return out as T;
}

const listeners = new Set<() => void>();
export const subscribe = (f: () => void) => { listeners.add(f); return () => { listeners.delete(f); }; };
const changed = () => listeners.forEach((f) => f());
const KEY = "milaan.replay";
let B: Base, S: State, steps: Step[], n = 0, did: Did[] = [], events: Entry[] = [], playing: number | null = null;
const first = new Map<string, { who: string; text: string }>(), early = new Set<string>(), aside = new Set<string>(), decided = new Map<string, Partial<BillLine>>(), spotted = new Map<string, { who: string; text: string | null }[]>();

class No extends Error { constructor(readonly status: number, readonly code: string, text: string) { super(text); } }
const same = (a: string, b: string) => { const N = (s: string) => s.replace(/[,\s₹]|^rs\.?/gi, ""); return /^\d*\.?\d+$/.test(N(a)) && /^\d*\.?\d+$/.test(N(b)) ? Number(N(a)) === Number(N(b)) : N(a).toLowerCase() === N(b).toLowerCase(); };
const NO_CARD = "This online copy runs without a graphics card, so it can't read new papers. The same program reads them on your own machine.";
const at = () => new Date().toISOString();
const log = (who: string, what: string, about: string, before: string | null, after: string | null, when = at()) => { events = [...events, { at: when, who, what, about, before, after, release: B.release.id, seal: events.at(-1)?.seal ?? "" }]; };
const lineOf = (l: BillLine): BillLine => ({ ...l, ...decided.get(l.id) });
const openQuestions = () => S.questions.filter((q) => !aside.has(q.id) && !early.has(q.id)).map((q) => { const f = first.get(q.id); return f ? { ...q, second_person: true, first_answer_by: f.who } : q; });

/** Goes to the next recorded state of the file. */
function forward(who: string): Step {
  const s = steps[n++]!, old = S.record.events.length;
  S = Object.fromEntries((Object.keys(S) as (keyof State)[]).map((k) => [k, s.change[k] ? apply(S[k], s.change[k]!) : S[k]])) as unknown as State;
  events = [...events, ...S.record.events.slice(old).map((e) => ({ ...e, at: at(), who: e.who === s.who ? who : e.who }))];
  return s;
}
function answer(id: string, who: string, text: string | null) {
  const q = openQuestions().find((x) => x.id === id), engineer = B.people.find((p) => p.login === who)?.role === "engineer";
  if (!q) throw new No(409, "question_closed", "This question is no longer open.");
  if (q.second_person && q.first_answer_by === who && !engineer) throw new No(409, "needs_other_person", "You answered this one already. A second person must look at it.");
  const mine = steps.findIndex((s, i) => i >= n && s.q === id), done = (more: object) => ({ settled: [], changed_lines: [], next: openQuestions().find((x) => x.first_answer_by !== who) ?? null, ...more });
  if (text === null) { aside.add(id); log(who, "answered", `figure ${q.figure_id}`, null, "(can't read)"); return done({}); }
  if (mine < 0) { aside.add(id); return done({ said: "Saved. The recording behind this online copy has no result for this figure, so the bill stays as it is." }); }
  if (!same(text, steps[mine]!.text)) {
    const f = first.get(id);
    if (f || engineer) throw new No(409, "not_recorded", `This online copy only knows what happens after the right reading. The paper says ${steps[mine]!.text}.`);
    first.set(id, { who, text }); log(who, "answered", `figure ${q.figure_id}, does not match the ink, a second person is asked`, null, text); return done({ second_person: true });
  }
  if (mine !== n) { early.add(id); return done({ said: "Saved. This online copy goes through the bill in one order, so the result shows once the questions above it are answered." }); }
  let s = forward(who); const settled = [...s.settled], lines = new Set(s.lines);
  if (s.second && !engineer && !first.has(id)) { first.set(id, { who, text }); return done({ second_person: true }); }
  while (n < steps.length && (steps[n]!.q === id || early.has(steps[n]!.q))) { s = forward(who); settled.push(...s.settled); s.lines.forEach((l) => lines.add(l)); }
  first.delete(id);
  return done({ settled, changed_lines: S.bill.lines.filter((l) => lines.has(l.id)).map(lineOf) });
}
function decide(id: string, who: string, decision: string, reason: string | null, when: string): BillLine {
  const l = S.bill.lines.find((x) => x.id === id);
  if (!l) throw new No(404, "not_found", "This line is no longer on the bill.");
  if (B.people.find((p) => p.login === who)?.role !== "engineer") throw new No(403, "engineer_only", "Only an engineer can decide about money.");
  if (decision === "accepted_with_reason" && !reason?.trim()) throw new No(422, "reason_needed", "Write a reason to accept a held line.");
  log(who, "decided", `line ${id}`, lineOf(l).decision ?? l.result, decision + (reason ? `: ${reason}` : ""), when);
  decided.set(id, { decision, decided_by: who, decision_reason: reason || null } as Partial<BillLine>); return lineOf(l);
}
function spotAnswer(id: string, who: string, text: string | null): SpotStatus {
  const L = spotted.get(id) ?? []; if (L.some((x) => x.who === who)) throw new No(409, "already_answered", "You have already checked this one. The second look must be another person's.");
  spotted.set(id, [...L, { who, text }]); return spotStatus();
}
function spotStatus(): SpotStatus {
  const s = { ...B.spot };
  for (const [id, L] of spotted) if (L.length > 1) { const f = figure(B.spots.find((x) => x.id === id)!.crop_url.split("/")[3]!)?.text ?? "", ok = L.some((x) => x.text !== null && same(x.text, f)), a = L[0]!.text, b = L[1]!.text; s.checked++; if (!ok) { if (a !== null && b !== null && same(a, b)) s.wrong++; else s.unclear++; } }
  return s;
}

function redo(d: Did) {
  try {
    if (d.do === "answer") return answer(d.q, d.who, d.text);
    if (d.do === "decide") return decide(d.line, d.who, d.decision, d.reason, d.at);
    if (d.do === "spot") return spotAnswer(d.id, d.who, d.text);
    log(d.who, "exported", "result", null, d.what, d.at);
  } catch (e) { if (!(e instanceof No)) throw e; }
}
function clean() { S = { project: B.project, bill: B.bill, questions: B.questions, record: B.record, note: B.note, "site-plan": B["site-plan"], costs: B.costs }; events = [...B.record.events]; n = 0; for (const m of [first, early, aside, decided, spotted]) m.clear(); }
const keep = (d: Did) => { did = [...did, d]; sessionStorage.setItem(KEY, JSON.stringify(did)); };
/** Loaded once. After a reload of the tab the same steps are taken again. */
const loaded = (async () => { [B, steps] = await Promise.all([file<Base>("base.json"), file<Step[]>("steps.json")]); clean(); did = JSON.parse(sessionStorage.getItem(KEY) ?? "[]") as Did[]; did.forEach(redo); })();

/* the file being read, played back from the recording, a little faster than it was */
const FASTER = 1.6;
function play() {
  clean(); did = []; sessionStorage.removeItem(KEY); playing = performance.now();
  B.film.forEach((m, i) => setTimeout(() => { if (i === B.film.length - 1) playing = null; changed(); }, (m.t * 1000) / FASTER + 20));
}
const moment = () => (playing === null ? null : [...B.film].reverse().find((m) => (m.t * 1000) / FASTER <= performance.now() - playing!) ?? B.film[0]!);
function project(): Project {
  const m = moment(); if (!m) return S.project;
  return { ...B.project, papers: m.papers ? B.project.papers : [], checklist: m.checklist, progress: m.progress, ...m.money };
}
const figure = (id: string): Figure | undefined => { for (const p of S.project.papers) { for (const f of Object.values(p.fields)) if (f.id === id) return f; for (const r of p.rows) for (const f of Object.values(r.figures)) if (f.id === id) return f; } };
function proof(line: BillLine | null, checks: Check[]) {
  const want = new Set(checks.flatMap((c) => c.figures)), figures = Object.fromEntries(S.project.papers.flatMap((p) => [...Object.values(p.fields), ...p.rows.flatMap((r) => Object.values(r.figures))]).filter((f) => want.has(f.id)).map((f) => [f.id, f]));
  return { line, checks, figures, pages: Object.fromEntries([...new Set(Object.values(figures).flatMap((f) => (f.box ? [f.box.page_id] : [])))].map((id) => [id, B.pages[id]])) };
}

/* questions about the file */
const plain = (s: string) => s.toLowerCase().normalize("NFKC").replace(/[^\p{L}\p{M}\p{N}]+/gu, " ").trim();
async function ask(question: string): Promise<Answer> {
  const L = await file<(Answer & { lang: string })[]>("asks.json"), want = plain(question), hit = L.find((a) => plain(a.question) === want);
  if (hit) { await new Promise((ok) => setTimeout(ok, 420)); return { ...hit, question }; }
  const W = new Set(want.split(" ")), near = L.map((a) => { const w = new Set(plain(a.question).split(" ")), both = [...w].filter((x) => W.has(x)).length; return [both / (w.size + W.size - both), a] as const; }).sort((a, b) => b[0] - a[0])[0]!;
  throw new No(404, "not_recorded", `This online copy has no graphics card behind it, so it answers saved questions only.${near[0] > 0.34 ? ` The nearest one is: ${near[1].question}` : " Pick one from the list."}`);
}

const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
export async function handle(path: string, init: RequestInit): Promise<Response> {
  try { return await route(path, init); } catch (e) { if (e instanceof No) return json({ error: e.message, code: e.code }, e.status); throw e; }
}
async function route(path: string, init: RequestInit): Promise<Response> {
  await loaded;
  const [, a = "", b = "", c = "", d = ""] = path.split("?")[0]!.split("/").map(decodeURIComponent), post = init.method === "POST", who = new Headers(init.headers).get("X-Person") ?? "", body = post && typeof init.body === "string" ? JSON.parse(init.body) as Record<string, string | boolean | null> : {};
  const text = body.cannot_read ? null : String(body.text ?? ""), pid = B.project.id;
  if (a === "people") return json(B.people);
  if (a === "release") return json(B.release);
  if (a === "quality") return json(B.quality);
  if (a === "saved") return json((await file<(Answer & { lang: string; means: string | null })[]>("asks.json")).map(({ question, lang, means }) => ({ question, lang, means: means ?? null })));
  if (a === "samples") { if (!post) return json([{ ...B.sample, name: `Watch Milaan read these ${B.sample.pages} pages`, ready: true }]); play(); return json(project(), 201); }
  if (a === "projects" && !b) { if (post) throw new No(409, "online_copy", NO_CARD); const { name, progress, claimed, payable, held, waiting, waiting_paper } = project(); return json([{ ...B.summary, name, progress, claimed, payable, held, waiting, waiting_paper, questions: playing === null ? openQuestions().length : 0 }]); }
  if (a === "spot-checks") {
    if (b === "status") return json(spotStatus());
    if (!b) return json(B.spots.filter((x) => !(spotted.get(x.id) ?? []).some((y) => y.who === who)));
    const r = spotAnswer(b, who, text); keep({ do: "spot", id: b, text, who }); return json(r);
  }
  if (a === "projects") {
    if (b !== pid) throw new No(404, "not_found", "This file is not in the online copy.");
    const m = moment();
    if (!c) return json(project());
    if (c === "pages") return json(Object.values(B.pages).map((g): LivePage => ({ id: g.id, number: g.number, name: B.names[g.id]!, state: m ? m.pages[g.id] ?? "waiting" : "read", image_url: g.image_url, width: g.width, height: g.height })));
    if (c === "files") throw new No(409, "online_copy", NO_CARD);
    if (c === "bill") return json(m ? { lines: [], checks: [] } : { lines: S.bill.lines.map(lineOf), checks: S.bill.checks });
    if (c === "questions") return json(m ? [] : openQuestions().sort((x, y) => (x.id === steps[n]?.q ? -1 : y.id === steps[n]?.q ? 1 : 0)));
    if (c === "ask") return json(await ask(String(body.question)));
    if (c === "record") return json({ ...S.record, events });
    if (c === "note") { if (d === "sent") { log(who, "exported", "result", null, "note to the contractor"); keep({ do: "sent", what: "note to the contractor", who, at: at() }); } return json(S.note); }
    if (c === "site-plan" || c === "costs") return json(S[c]);
    if (c === "export.xlsx") { log(who, "exported", "result", null, "Excel file"); keep({ do: "sent", what: "Excel file", who, at: at() }); return fetch(`${FOLDER}bill.xlsx`); }
  }
  if (a === "lines") {
    if (c === "decision") { const when = at(), r = decide(b, who, String(body.decision), body.reason as string | null, when); keep({ do: "decide", line: b, decision: String(body.decision), reason: body.reason as string | null, who, at: when }); return json(r); }
    const l = S.bill.lines.find((x) => x.id === b); if (!l) throw new No(404, "not_found", "This line is no longer on the bill.");
    return json(proof(lineOf(l), S.bill.checks.filter((x) => x.line_id === b)));
  }
  if (a === "checks") { const x = S.bill.checks.find((k) => k.id === b), l = S.bill.lines.find((y) => y.id === x?.line_id); if (!x) throw new No(404, "not_found", "This check is no longer on the bill."); return json(proof(l ? lineOf(l) : null, [x])); }
  if (a === "questions" && c === "answer") { const r = answer(b, who, text); keep({ do: "answer", q: b, text, who }); return json(r); }
  if (a === "papers") { const p = S.project.papers.find((x) => x.id === b); if (!p) throw new No(404, "not_found", "This paper is not in the file."); return json({ ...p, pages: p.page_ids.map((id) => B.pages[id]) }); }
  if (a === "pages") {
    if (c === "reading") return json((await file<Record<string, PageStory>>("reading.json"))[b]);
    const g = B.pages[b]; if (!g) throw new No(404, "not_found", "There is no such page.");
    if (c === "open") throw new No(409, "online_copy", NO_CARD);
    return json({ page: g, rows: S.project.papers.flatMap((p): Row[] => p.rows.filter((r) => r.page_id === b)) });
  }
  throw new No(404, "not_found", "This address does not exist in the online copy.");
}
