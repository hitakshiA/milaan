import { expect, test } from "@playwright/test";
import { createServer, type ViteDevServer } from "vite";
import type * as Lib from "../src/lib/api";

// The online copy has no server: src/replay/server.ts answers from a recording that is not in the repository. Here a small recording is made from the stand-in server's drawn sample.
const PID = "w12", LINE = "w12-1";
/** Only the installed product has screens for these. */
const HIDDEN = ["change", "bin", "binForGood", "restore", "notes", "addNote", "bundle", "fixPage", "office", "changeOffice", "people", "addPerson", "changePerson", "keys", "addKey", "dropKey", "endOthers", "system", "canRead"];
/** The online copy says in words that it cannot read new papers. */
const REFUSED: Record<string, unknown[]> = { create: ["A bill", "civil_works"], upload: [PID, [], false], openPage: ["mb48"] };

let vite: ViteDevServer, files: Record<string, unknown>;
/** This file plays the browser. Another file can run in the same process afterwards, so all of it goes back at the end. */
const own = new Map(["fetch", "location", "localStorage", "sessionStorage"].map((k) => [k, Object.getOwnPropertyDescriptor(globalThis, k)]));
const room = () => { const m = new Map<string, string>(); return { getItem: (k: string) => m.get(k) ?? null, setItem: (k: string, v: string) => void m.set(k, v), removeItem: (k: string) => void m.delete(k) }; };
/** What the browser does when the tab is loaded: everything new, only the storage stays. */
const load = async () => { vite.moduleGraph.invalidateAll(); const lib = await vite.ssrLoadModule("/src/lib/api.ts") as typeof Lib; await lib.meet(); return lib; };

test.beforeAll(async () => {
  process.env.VITE_REPLAY = "1";
  vite = await createServer({ server: { middlewareMode: true, hmr: false, watch: null }, appType: "custom", logLevel: "error", cacheDir: "test-results/.vite", optimizeDeps: { noDiscovery: true } });
  delete process.env.VITE_REPLAY;
  Object.assign(globalThis, { location: { search: "" }, localStorage: room(), sessionStorage: room() });
  const { handle } = await vite.ssrLoadModule("/src/mock/server.ts") as { handle: (path: string, init: RequestInit) => Promise<Response> }, get = async (path: string) => (await handle(path, { headers: { "X-Person": "clerk@demo" } })).json();
  const at = `/projects/${PID}`, project = await get(at), questions = await get(`${at}/questions`), bill = await get(`${at}/bill`) as Lib.Bill, ids: string[] = project.papers.flatMap((p: { page_ids: string[] }) => p.page_ids), pages = await Promise.all(ids.map(async (id) => (await get(`/pages/${id}`)).page));
  files = {
    "base.json": { project, questions, people: await get("/people"), bill: { ...bill, lines: bill.lines.map((l) => ({ ...l, waiting_amount: l.waiting_amount ?? "0", waits_for: l.waits_for ?? null })) }, record: await get(`${at}/record`), note: await get(`${at}/note`), "site-plan": await get(`${at}/site-plan`), costs: await get(`${at}/costs`), release: await get("/release"), quality: await get("/quality"), spots: await get("/spot-checks"), spot: await get("/spot-checks/status"), summary: (await get("/projects")).find((p: { id: string }) => p.id === PID), sample: { id: "one", name: "One bill", pack: project.pack, about: "", real: false, pages: ids.length, ready: true }, film: [{ t: 0, progress: project.progress, pages: {}, money: {}, papers: 1, checklist: project.checklist }], pages: Object.fromEntries(pages.map((p) => [p.id, p])), names: Object.fromEntries(ids.map((id) => [id, id])) },
    "steps.json": [{ q: questions[0].id, text: "1", who: "clerk@demo", settled: [], second: false, lines: [], change: {} }],
    "asks.json": [{ ...await (await handle(`${at}/ask`, { method: "POST", body: JSON.stringify({ question: "What is held?" }) })).json(), question: "What is held?", lang: "English" }],
    "reading.json": Object.fromEntries(await Promise.all(ids.map(async (id) => [id, await get(`/pages/${id}/reading`)]))), "bill.xlsx": {},
  };
  globalThis.fetch = async (url) => { const name = /replay\/([\w.]+)/.exec(String(url))?.[1] ?? ""; return files[name] ? Response.json(files[name]) : new Response("", { status: 404 }); };
});
test.afterAll(async () => { for (const [k, was] of own) was ? Object.defineProperty(globalThis, k, was) : Reflect.deleteProperty(globalThis, k); await vite?.close(); });
test.describe.configure({ mode: "serial" });

test("the screen says when the saved Excel file is behind what the visitor did", async ({ page }) => {
  process.env.VITE_REPLAY = "1"; const web = await createServer({ server: { host: "127.0.0.1", port: 4186, hmr: false, watch: null }, logLevel: "error", cacheDir: "test-results/.vite-web" }); delete process.env.VITE_REPLAY;
  try {
    await web.listen(); await page.route(/\/replay\/\w+\.(json|xlsx)/, (r) => { const name = /replay\/([\w.]+)/.exec(r.request().url())![1]!; return files[name] ? r.fulfill({ json: files[name] }) : r.fulfill({ status: 404 }); });
    const sheet = async () => { await page.goto(`${web.resolvedUrls!.local[0]}#/p/${PID}/send`); await page.reload(); await page.getByRole("tab", { name: "Excel file" }).click(); await expect(page.getByRole("button", { name: "Save the Excel file" })).toBeEnabled(); }, behind = page.getByText("your answers and decisions are not in it");
    await sheet(); await expect(page.getByText("each line names the paper and the sheet that prove it")).toBeVisible(); await expect(behind).toHaveCount(0);
    const [file] = await Promise.all([page.waitForEvent("download"), page.getByRole("button", { name: "Save the Excel file" }).click()]); expect(file.suggestedFilename()).toMatch(/ \(draft\)\.xlsx$/);
    await sheet(); await expect(behind).toHaveCount(0);      // saving it is no change
    await page.evaluate((line) => { const did = JSON.parse(sessionStorage.getItem("milaan.replay") ?? "[]"); sessionStorage.setItem("milaan.replay", JSON.stringify([...did, { do: "decide", line, decision: "held", reason: null, who: "engineer@demo", at: new Date().toISOString() }])); }, LINE);
    await sheet(); await expect(behind).toBeVisible();
  } finally { await web.close(); }
});

test("the online copy answers every address the screens ask for", async () => {
  const lib = await load(), api = lib.api as unknown as Record<string, (...x: unknown[]) => Promise<unknown>>, bill = await lib.api.bill(PID), [q] = await lib.api.questions(PID), [spot] = await lib.api.spots();
  expect(lib.getPeople().map((p) => p.name)).toEqual(["Clerk", "Second clerk", "Engineer"]); expect(lib.getPerson().name).toBe("Clerk");
  const CALLS: Record<string, unknown[]> = { projects: [], samples: [], project: [PID], pages: [PID], bill: [PID], line: [LINE], check: [bill.checks[0]!.id], questions: [PID], paper: [bill.checks.flatMap((c) => c.papers)[0]], page: ["mb48"], reading: ["mb48"], ask: [PID, "What is held?"], saved: [PID], typed: [q!.figure_id], note: [PID], noteSent: [PID], record: [PID], sitePlan: [PID], costs: [PID], spots: [], spotStatus: [], spotAnswer: [spot!.id, "1"], unreadable: [PID], release: [], quality: [], excel: [PID], answer: [q!.id, { text: "1" }], openSample: ["one"] };
  for (const name of Object.keys(api).filter((k) => !HIDDEN.includes(k) && k !== "decide")) {
    if (REFUSED[name]) { await expect(api[name]!(...REFUSED[name]), name).rejects.toMatchObject({ code: "online_copy" }); continue; }
    expect(CALLS[name], `api.${name} is new: replay/server.ts has to answer it, or the online copy must not offer it`).toBeDefined(); await api[name]!(...CALLS[name]!);
  }
});

test("a decision in the online copy moves the money, the letter and the history, and stays after a reload", async () => {
  sessionStorage.removeItem("milaan.replay"); let { api, setPerson, getPeople } = await load(); const line = (await api.bill(PID)).lines.find((l) => l.result === "hold" && l.payable_amount !== null)!, off = Number(line.claimed_amount) - Number(line.payable_amount);
  await expect(api.decide(line.id, "held", "")).rejects.toMatchObject({ code: "engineer_only" }); setPerson(getPeople().find((p) => p.role === "engineer")!.login);
  const see = async () => { const { held, payable, claimed } = await api.project(PID), { text, html } = await api.note(PID), { events } = await api.record(PID); return { held, payable, claimed, text, html, events }; };
  await api.decide(line.id, "held", "Ask <b>him</b>"); const kept = await see(); expect(kept.text).toContain("An engineer has decided 1 of"); expect(kept.html).toContain("The office says: Ask &lt;b&gt;him&lt;/b&gt;");
  await api.decide(line.id, "accepted_with_reason", "Seen at the site"); const paid = await see(); expect(off).toBeGreaterThan(0); expect(Number(paid.payable) - Number(kept.payable)).toBeCloseTo(off, 2); expect(Number(kept.held) - Number(paid.held)).toBeCloseTo(off, 2); expect(paid.claimed).toBe(kept.claimed); expect(paid.text).not.toContain(line.description);
  expect(paid.events.at(-1)).toMatchObject({ who: "engineer@demo", what: "decided", about: `line ${line.id}`, before: "held", after: "accepted_with_reason: Seen at the site" }); expect(new Set(paid.events.map((e) => e.seal)).size).toBe(paid.events.length);
  await new Promise((ok) => setTimeout(ok, 20)); ({ api } = await load()); expect(await see()).toEqual(paid);
});
