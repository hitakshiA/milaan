import type { Answer, BillLine, Check, Event as Entry, Figure, Page, PageStory, Paper, Project, Progress, Question, Row, Quality } from "../types";

export const MOCK: boolean = __MOCK__;

export interface ProjectSummary { id: string; name: string; pack: string; claimed: string; payable: string; held: string; waiting: string; waiting_paper: string; progress: Progress; questions?: number; pages?: number; cover?: string[] }
/** One page while the file is being read. "reading" means a model is looking at it this moment. */
export interface LivePage { id: string; number: number; name: string; state: "waiting" | "reading" | "read" | "failed" | "aside"; image_url: string; width: number; height: number }
export interface Bill { lines: BillLine[]; checks: Check[] }
export interface LineProof { line: BillLine | null; checks: Check[]; figures: Record<string, Figure>; pages: Record<string, Page> }
export type QuestionPlus = Question;
/** pending: the answer is saved, the bill is still being checked again. */
export interface AnswerResult { settled: string[]; next: Question | null; changed_lines: BillLine[]; second_person?: boolean; pending?: boolean }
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
export interface Session { login: string; name: string; role: "clerk" | "engineer" }

/** Papers that are already on the server and open with one click. ready is false when they still have to be fetched. */
export interface Sample { id: string; name: string; pack: string; about: string; real: boolean; credit?: string | null; source?: string | null; pages: number; ready: boolean }

export class ApiError extends Error {
  constructor(message: string, readonly code: string, readonly status: number) { super(message); }
}

/** Demo: a name the server believes; the server says which ones there are. Real login: an access code, kept only until the browser tab closes. */
let people: Session[] = [];
let token = sessionStorage.getItem("milaan.token");
let person: Session = (token ? JSON.parse(sessionStorage.getItem("milaan.session") ?? "null") as Session | null : null) ?? { login: localStorage.getItem("milaan.person") ?? "", name: "", role: "clerk" };
/** Asked once, before the first screen. */
export async function meet(): Promise<void> {
  if (token) return;
  people = await (await send("/people")).json() as Session[];
  person = people.find((p) => p.login === person.login) ?? people[0] ?? person;
}
export const getPeople = () => people;
export const getPerson = () => person;
export const signedIn = () => !!token;
export const setPerson = (login: string) => { person = people.find((p) => p.login === login) ?? person; localStorage.setItem("milaan.person", login); };
export async function signIn(code: string): Promise<Session> {
  token = code;
  try { person = await (await send("/session", { method: "POST" })).json() as Session; } catch (e) { token = null; throw e; }
  sessionStorage.setItem("milaan.token", code); sessionStorage.setItem("milaan.session", JSON.stringify(person));
  return person;
}
export const signOut = async () => { await send("/session", { method: "DELETE" }).catch(() => null); token = null; sessionStorage.removeItem("milaan.token"); sessionStorage.removeItem("milaan.session"); location.reload(); };

/** No cookies: the screens send who is asking with every request, and never store or send the server's sign-in cookie. */
export async function send(path: string, init: RequestInit = {}): Promise<Response> {
  const headers = new Headers(init.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`); else headers.set("X-Person", person.login);
  let res: Response;
  try {
    res = __MOCK__ ? await (await import("../mock/server")).handle(path, { ...init, headers }) : await fetch(`/api${path}`, { ...init, headers, credentials: "omit" });
  } catch (e) {
    if (e instanceof DOMException && e.name === "AbortError") throw e;
    throw new ApiError("The Milaan server did not answer. Check that it is running, then try again.", "no_server", 0);
  }
  if (!res.ok) {
    const body = await res.json().catch(() => null) as { error?: string; code?: string } | null;
    throw new ApiError(body?.error ?? `The server answered with error ${res.status}.`, body?.code ?? "error", res.status);
  }
  return res;
}
const get = async <T,>(path: string) => (await send(path)).json() as Promise<T>;
const post = async <T,>(path: string, body: unknown) => (await send(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })).json() as Promise<T>;
const e = encodeURIComponent;

export const api = {
  projects: () => get<ProjectSummary[]>("/projects"),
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
  decide: (id: string, decision: "paid" | "held" | "accepted_with_reason", reason: string) => post<BillLine>(`/lines/${e(id)}/decision`, { decision, reason }),
  questions: (id: string) => get<QuestionPlus[]>(`/projects/${e(id)}/questions`),
  answer: (id: string, body: { text: string } | { cannot_read: true }) => post<AnswerResult>(`/questions/${e(id)}/answer`, body),
  paper: (id: string) => get<Paper>(`/papers/${e(id)}`),
  page: (id: string) => get<PageDetail>(`/pages/${e(id)}`),
  openPage: (id: string) => post<{ id: string; state: string }>(`/pages/${e(id)}/open`, {}),
  reading: (id: string) => get<PageStory>(`/pages/${e(id)}/reading`),
  ask: (id: string, question: string) => post<Answer>(`/projects/${e(id)}/ask`, { question }),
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
  if (__MOCK__) { let off = () => {}; void import("../mock/server").then((m) => { off = m.subscribe(onChange); }); return () => off(); }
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
