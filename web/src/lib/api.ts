import type { Answer, BillLine, Check, Event as Entry, Figure, Page, PageStory, Paper, Project, Progress, Question, Row, Quality, TypedRow } from "../types";

export const MOCK: boolean = __MOCK__;
/** The online copy: no server, everything recorded from a real run (samples/record.py). */
export const REPLAY: boolean = __REPLAY__;
const stand = () => (__REPLAY__ ? import("../replay/server") : __MOCK__ ? import("../mock/server") : Promise.reject(new Error("This is the product. It talks to its own server.")));

export interface ProjectSummary { id: string; name: string; pack: string; claimed: string; payable: string; held: string; held_by_person?: string; waiting: string; waiting_paper: string; unsure?: string; unsure_lines?: number; draft?: boolean; open_points?: string[]; progress: Progress; questions?: number; pages?: number; cover?: string[]; lines?: number; at?: string; done_at?: string | null; gone_at?: string | null }
/** One page while the file is being read. "reading" means a model is looking at it this moment. */
export interface LivePage { id: string; number: number; name: string; state: "waiting" | "reading" | "read" | "failed" | "aside" | "out"; image_url: string; width: number; height: number; said_kind?: string | null; rows_missing?: boolean | null; typed_rows?: TypedRow[] | null; problem?: string | null }
export interface Bill { lines: BillLine[]; checks: Check[] }
export interface LineProof { line: BillLine | null; checks: Check[]; figures: Record<string, Figure>; pages: Record<string, Page> }
export type QuestionPlus = Question;
/** pending: the answer is saved, the bill is still being checked again. */
export interface AnswerResult { settled: string[]; next: Question | null; changed_lines: BillLine[]; second_person?: boolean; pending?: boolean; said?: string }
export interface PageDetail { page: Page; rows: Row[] }
export interface RecordList { events: Entry[]; sealed: boolean; problem?: string | null }
/** parts and tests come from the engine and may be any plain data, so the screen shows whatever is there. */
export interface Release { id: string; number: number | null; numbered: boolean; made_at: string | null; hash: string; parts: Record<string, unknown>; tests: unknown }
export interface SitePick { row_id: string; paper_id: string; page_id: string; where: string; item_no: string; description: string; value: string; why: string }
export interface SiteList { officer: string; percent_wanted: string; percent_covered: string; value_covered: string; picks: SitePick[] }
export interface SitePlan { value: string; lists: SiteList[]; not_priced: string[]; text: string }
/** Pages found in the store cost nothing, so a file read only from there has no cost per page. */
export interface Costs { pages: number; pages_reused: number; machine_seconds_per_page: number | null; tokens_per_page: number | null; cost_per_page: number | null; currency: string }
export interface Spot { id: string; text: string; crop_url: string; context_url: string }
export interface SpotStatus { auto_accept: boolean; checked: number; wrong: number; unclear: number; stop_reason: string | null }
export interface Session { login: string; name: string; role: "clerk" | "engineer"; is_admin?: boolean; must_change?: boolean }
export interface Person extends Session { is_admin: boolean; must_change: boolean; active: boolean; at: string; seen_at: string | null }
export interface Office { id: string; name: string; mode: "shadow" | "live"; auto_cap: string; auto_accept: boolean; why: string | null; bin_days: number; public_url: string; inbox: string; inbox_problem?: string | null; counts: { open: number; done: number; bin: number } }
export interface AccessKey { id: string; login: string; name: string; at: string; seen_at: string | null }
export interface Remark { id: string; line_id: string | null; page_id: string | null; text: string; who: string; at: string }
export interface Machine { version: string; bills: number; pages: number; read: number; waiting: number; failed: number; bytes: number; seconds_per_page: number | null; database_bytes: number; database: string; disk_free: number; disk_total: number; up_since: string; last_backup: string | null; release: string; auth: string; engine: string; health: { status: string; database: boolean; can_read: boolean; readers: number; waiting_seconds: number | null; last_read: string | null; models: { name: string; ok: boolean }[]; queue: Record<string, number> } }
export type Show = "open" | "done" | "bin";
/** What a bill waits for: a person who reads, a paper that is not here, or an engineer who decides. */
export type Needs = "" | "person" | "paper" | "engineer";
export type Order = "new" | "old" | "name" | "money" | "questions";

/** Papers that are already on the server and open with one click. ready is false when they still have to be fetched. */
export interface Sample { id: string; name: string; pack: string; about: string; real: boolean; credit?: string | null; source?: string | null; pages: number; ready: boolean }

export class ApiError extends Error {
  constructor(message: string, readonly code: string, readonly status: number) { super(message); }
}

/** Demo: a name the server believes; the server says which ones there are. Real sign-in: a token, kept until the tab closes, or on this computer when the person asked to stay signed in. */
let people: Session[] = [];
const kept = () => (localStorage.getItem("milaan.token") ? localStorage : sessionStorage);
let token = kept().getItem("milaan.token");
let person: Session = (token ? JSON.parse(kept().getItem("milaan.session") ?? "null") as Session | null : null) ?? { login: localStorage.getItem("milaan.person") ?? "", name: "", role: "clerk" };
let start_: { auth: string; setup: boolean; /** The edition for a machine without a graphics card: it plays readings that were saved, and reads nothing new. */ saved?: boolean } = { auth: "demo", setup: false };
/** Asked once, before the first screen. */
export async function meet(): Promise<void> {
  if (token && !REPLAY && !MOCK) { await Promise.all([fetchMe().catch(() => null), send("/start").then(async (r) => { start_ = { ...(await r.json() as typeof start_), setup: false }; }).catch(() => null)]); return; }
  if (token) return void (await fetchMe().catch(() => null));
  start_ = await (await send("/start")).json() as typeof start_;
  if (start_.auth !== "demo") return;
  people = await (await send("/people")).json() as Session[];
  person = people.find((p) => p.login === person.login) ?? people[0] ?? person;
}
const fetchMe = async () => { person = await (await send("/me")).json() as Session; kept().setItem("milaan.session", JSON.stringify(person)); };
export const getPeople = () => people;
export const getPerson = () => person;
export const signedIn = () => !!token;
export const playsSaved = () => !!start_.saved;
/** A new installation: nobody has made the first account yet. */
export const isNew = () => start_.setup && !token;
export const setPerson = (login: string) => { person = people.find((p) => p.login === login) ?? person; localStorage.setItem("milaan.person", login); };
function keep(code: string, who: Session, stay: boolean): Session {
  drop(); token = code; person = who; start_ = { ...start_, auth: "token", setup: false }; const room = stay ? localStorage : sessionStorage;
  room.setItem("milaan.token", code); room.setItem("milaan.session", JSON.stringify(who)); return who;
}
const drop = () => { token = null; for (const room of [localStorage, sessionStorage]) for (const k of ["milaan.token", "milaan.session"]) room.removeItem(k); };
const fresh = async (path: string, body: unknown) => { token = null; return await (await send(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })).json() as Session & { token: string }; };
export const setUp = async (b: { office: string; name: string; login: string; password: string }) => { const { token: t, ...who } = await fresh("/setup", b); return keep(t, who, false); };
export const signInWith = async (login: string, password: string, stay: boolean) => { const { token: t, ...who } = await fresh("/sign-in", { login, password, keep: stay }); return keep(t, who, stay); };
/** An access code or a key, as `milaan person` prints it. */
export async function signIn(code: string): Promise<Session> {
  token = code;
  try { return keep(code, await (await send("/session", { method: "POST" })).json() as Session, false); } catch (e) { token = null; throw e; }
}
export const changePassword = async (old: string, now: string) => { person = await post<Session>("/me/password", { old, new: now }); kept().setItem("milaan.session", JSON.stringify(person)); return person; };
export const signOut = async () => { await send("/session", { method: "DELETE" }).catch(() => null); drop(); location.reload(); };

/** No cookies: the screens send who is asking with every request, and never store or send the server's sign-in cookie. */
export async function send(path: string, init: RequestInit = {}): Promise<Response> {
  const headers = new Headers(init.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`); else headers.set("X-Person", person.login);
  let res: Response, body = null as { error?: string; code?: string } | null;
  for (let turn = 0; ; turn++) {
    try {
      res = __MOCK__ || __REPLAY__ ? await (await stand()).handle(path, { ...init, headers }) : await fetch(`/api${path}`, { ...init, headers, credentials: "omit" });
    } catch (e) {
      if (e instanceof DOMException && e.name === "AbortError") throw e;
      throw new ApiError("The Milaan server did not answer. Check that it is running, then try again.", "no_server", 0);
    }
    if (res.ok) break;
    body = await res.json().catch(() => null) as { error?: string; code?: string } | null;
    // The gate in front answers for a server that is just starting again. What only reads is asked once more, and what changes something is left to the person.
    if (body?.code || ![502, 503, 504].includes(res.status)) break;
    if (init.method && init.method !== "GET" || turn > 2) throw new ApiError("Milaan is starting again after a change on this machine. Wait a few seconds, then do this once more.", "starting", res.status);
    await new Promise((ok) => setTimeout(ok, 700 * 2 ** turn));
  }
  if (!res.ok) {
    throw new ApiError(body?.error ?? `The server answered with error ${res.status}.`, body?.code ?? "error", res.status);
  }
  return res;
}
const get = async <T,>(path: string) => (await send(path)).json() as Promise<T>;
const post = async <T,>(path: string, body: unknown) => (await send(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })).json() as Promise<T>;
const del = async <T,>(path: string) => (await send(path, { method: "DELETE" })).json() as Promise<T>;
const e = encodeURIComponent;

export const api = {
  projects: (show: Show = "open", q = "", order: Order = "new", needs: Needs = "", most = 200) => get<ProjectSummary[]>(`/projects?${new URLSearchParams({ show, order, most: String(most), ...(q ? { q } : {}), ...(needs ? { needs } : {}) })}`),
  change: (id: string, body: { name?: string; done?: boolean; why?: string }) => post<Project>(`/projects/${e(id)}`, body),
  bin: (id: string) => del<{ days: number }>(`/projects/${e(id)}`),
  binForGood: (id: string) => del<unknown>(`/projects/${e(id)}?for_good=true`),
  restore: (id: string) => post<unknown>(`/projects/${e(id)}/restore`, {}),
  notes: (id: string) => get<Remark[]>(`/projects/${e(id)}/notes`),
  addNote: (id: string, text: string, line_id?: string, page_id?: string) => post<Remark>(`/projects/${e(id)}/notes`, { text, line_id: line_id ?? null, page_id: page_id ?? null }),
  bundle: async (id: string, covered = false) => (await send(`/projects/${e(id)}/bundle.zip${covered ? "?covered=true" : ""}`)).blob(),
  fixPage: (id: string, body: { turn?: 90 | 180 | 270; kind?: string; out?: boolean; whole_paper?: boolean; rows_missing?: boolean; add_row?: { item_no?: string; description?: string; unit?: string; figures: Record<string, string>; box?: number[] | null }; drop_row?: string; item?: { row_id: string; item_no: string } }) => post<{ pending: boolean; read_again: boolean }>(`/pages/${e(id)}`, body),
  office: () => get<Office>("/office"),
  changeOffice: (body: { name?: string; mode?: string; auto_cap?: string; auto_accept?: boolean; why?: string }) => post<Office>("/office", body),
  people: () => get<Person[]>("/office/people"),
  addPerson: (body: { login: string; name: string; role: string; is_admin: boolean }) => post<{ login: string; first_password: string }>("/office/people", body),
  changePerson: (login: string, body: { name?: string; role?: string; is_admin?: boolean; active?: boolean; new_password?: boolean }) => post<{ login: string; first_password: string | null }>(`/office/people/${e(login)}`, body),
  keys: () => get<AccessKey[]>("/keys"),
  addKey: (name: string) => post<{ id: string; name: string; key: string }>("/keys", { name }),
  dropKey: async (id: string) => void (await send(`/keys/${e(id)}`, { method: "DELETE" })),
  endOthers: () => del<{ ended: number }>("/me/sessions"),
  system: () => get<Machine>("/system"),
  /** Is there a model that reads right now? Anybody may ask, also before the first account. */
  canRead: async () => { try { return (await get<{ can_read: boolean }>("/health")).can_read; } catch { return false; } },
  create: (name: string, pack: string) => post<Project>("/projects", { name, pack }),
  samples: () => get<Sample[]>("/samples"),
  openSample: (id: string) => post<Project>(`/samples/${e(id)}`, {}),
  project: (id: string) => get<Project>(`/projects/${e(id)}`),
  pages: (id: string) => get<LivePage[]>(`/projects/${e(id)}/pages`),
  upload: async (id: string, files: File[], urgent: boolean) => {
    const form = new FormData();
    for (const f of files) form.append("files", f);
    return (await send(`/projects/${e(id)}/files${urgent ? "?lane=urgent" : ""}`, { method: "POST", body: form })).json() as Promise<{ job_id: string; pages: number }>;
  },
  bill: (id: string) => get<Bill>(`/projects/${e(id)}/bill`),
  line: (id: string) => get<LineProof>(`/lines/${e(id)}`),
  decide: (id: string, decision: "paid" | "held" | "accepted_with_reason", reason: string, seen?: string) => post<BillLine>(`/lines/${e(id)}/decision`, { decision, reason, seen: seen || null }),
  questions: (id: string) => get<QuestionPlus[]>(`/projects/${e(id)}/questions`),
  /** Figures that the person who looked could not read. The same answer route takes them. */
  unreadable: (id: string) => get<QuestionPlus[]>(`/projects/${e(id)}/unreadable`),
  answer: (id: string, body: { text: string } | { cannot_read: true }) => post<AnswerResult>(`/questions/${e(id)}/answer`, body),
  paper: (id: string) => get<Paper>(`/papers/${e(id)}`),
  page: (id: string) => get<PageDetail>(`/pages/${e(id)}`),
  openPage: (id: string) => post<{ id: string; state: string }>(`/pages/${e(id)}/open`, {}),
  reading: (id: string) => get<PageStory>(`/pages/${e(id)}/reading`),
  ask: (id: string, question: string) => post<Answer>(`/projects/${e(id)}/ask`, { question }),
  /** Only the online copy has these: the questions whose answers were recorded, and what a person typed for the first figure in doubt. */
  saved: (id: string) => get<{ question: string; lang: string; means: string | null }[]>(`/saved?of=${e(id)}`),
  typed: (figure: string) => get<{ text: string | null }>(`/saved/${e(figure)}`),
  check: (id: string) => get<LineProof>(`/checks/${e(id)}`),
  note: (id: string) => get<{ html: string; text: string }>(`/projects/${e(id)}/note`),
  noteSent: (id: string) => post<unknown>(`/projects/${e(id)}/note/sent`, {}),
  record: async (id: string): Promise<RecordList> => { const r = await get<RecordList | Entry[]>(`/projects/${e(id)}/record`); return Array.isArray(r) ? { events: r, sealed: r.length > 0 } : r; },
  sitePlan: (id: string) => get<SitePlan>(`/projects/${e(id)}/site-plan`),
  costs: (id: string) => get<Costs>(`/projects/${e(id)}/costs`),
  spots: () => get<Spot[]>("/spot-checks"),
  spotStatus: () => get<SpotStatus>("/spot-checks/status"),
  spotAnswer: (id: string, text: string | null) => post<SpotStatus>(`/spot-checks/${e(id)}/answer`, text === null ? { cannot_read: true } : { text }),
  release: () => get<Release>("/release"),
  quality: () => get<Quality>("/quality"),
  excel: async (id: string) => (await send(`/projects/${e(id)}/export.xlsx`)).blob(),
};

/** Server-sent events, read with fetch because EventSource can't send the X-Person header. */
export function follow(id: string, onChange: () => void, onProblem: (text: string) => void): () => void {
  if (__MOCK__ || __REPLAY__) { let off = () => {}; void stand().then((m) => { off = m.subscribe(onChange); }); return () => off(); }
  const stop = new AbortController();
  void (async () => {
    while (!stop.signal.aborted) {
      try {
        const res = await send(`/projects/${e(id)}/events`, { signal: stop.signal, headers: { Accept: "text/event-stream" } });
        const reader = res.body!.pipeThrough(new TextDecoderStream()).getReader();
        let rest = "";
        for (let r = await reader.read(); !r.done; r = await reader.read()) {
          const parts = (rest + r.value).split("\n\n"); rest = parts.pop()!;
          const said = parts.filter((x) => /^data:/m.test(x));
          if (said.length) onChange();
          for (const x of said) if (/^event: problem$/m.test(x)) onProblem((JSON.parse(/^data: (.*)$/m.exec(x)![1]!) as { text: string }).text);
        }
      } catch { /* dropped line: wait, then listen again */ }
      await new Promise((ok) => setTimeout(ok, 4000));
    }
  })();
  return () => stop.abort();
}
