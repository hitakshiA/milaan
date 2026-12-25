import { test, type APIRequestContext, type Page } from "@playwright/test";

// Not a test of right and wrong: it opens every screen on the real sample file and takes a picture of it, to be looked at.
test.skip(!process.env.LOOK, "LOOK is the address of a running Milaan");
const W = +(process.env.WIDTH ?? 1600), THEME = process.env.THEME ?? "light", NAME = process.env.SAMPLE ?? "school";
interface P { id: string; name: string; papers: { id: string; kind: string; page_ids: string[] }[] }
const projects = async (r: APIRequestContext) => (await (await r.get("/api/projects", { headers: { "X-Person": "engineer@demo" } })).json()) as P[];
const wait = (p: Page, ms = 700) => p.waitForTimeout(ms);
const BOOK = process.env.KIND ?? "measurement_book", AT = +(process.env.AT ?? 8);
const page = (kind: string, n: number) => (p: P) => `p/${p.id}/page/${p.papers.find((x) => x.kind === kind)!.page_ids[n]}`;
const LIST: [string, (p: P) => string, ((p: Page) => Promise<unknown>)?][] = [
  ["home", () => ""], ["file", (p) => `p/${p.id}/file`], ["bill", (p) => `p/${p.id}/bill`], ["questions", (p) => `p/${p.id}/questions`], ["send", (p) => `p/${p.id}/send`], ["site", (p) => `p/${p.id}/site`], ["record", (p) => `p/${p.id}/record`], ["quality", () => "quality"], ["spot", () => "spot"],
  ["quality-hover", () => "quality", async (p) => { const b = (await p.locator("svg[role=img]").first().boundingBox())!; await p.mouse.move(b.x + b.width * 0.55, b.y + 120); }],
  ["proof", (p) => `p/${p.id}/bill`, async (p) => { await p.locator("tbody tr button, tbody tr a").nth(3).click(); await wait(p, 2600); }],
  ["page-what", page(BOOK, AT)],
  ...["Picture", "Lines, boxes and marks", "Every figure alone", "Proof"].map((s): [string, (p: P) => string, (p: Page) => Promise<unknown>] => [`page-how-${s.split(" ")[0]!.toLowerCase()}`, page(BOOK, AT), async (p) => { await p.getByRole("button", { name: "How it was read" }).or(p.getByRole("radio", { name: "How it was read" })).first().click(); await p.getByRole("button", { name: new RegExp(`^${s}`) }).click(); await wait(p, 1500); }]),
  ["ask", (p) => `p/${p.id}/ask`, async (p) => { await p.getByRole("textbox").first().fill(process.env.Q ?? "What is the rate for item 15?"); await p.keyboard.press("Enter"); await p.getByText("How it was searched").first().click({ timeout: 30_000 }); await wait(p); }],
  ["ask-none", (p) => `p/${p.id}/ask`, async (p) => { await p.getByRole("textbox").first().fill("What is the warranty period of the lift?"); await p.keyboard.press("Enter"); await p.getByText("How it was searched").first().click({ timeout: 30_000 }); await wait(p); }],
  ["welcome", () => "welcome"],
];
for (const [name, hash, act] of LIST) test(name, async ({ page: p, request }) => {
  await p.addInitScript((t) => { localStorage.setItem("milaan.theme", t); localStorage.setItem("milaan.person", "engineer@demo"); }, THEME);
  await p.setViewportSize({ width: W, height: W > 1500 ? 900 : 768 }); const all = await projects(request), it = all.find((x) => x.name.toLowerCase().includes(NAME)) ?? all[0]!;
  const full = (await (await request.get(`/api/projects/${it.id}`, { headers: { "X-Person": "engineer@demo" } })).json()) as P;
  await p.goto(`/#/${hash(full)}`); await p.locator("h1, .state").first().waitFor(); await wait(p, 1600); await act?.(p); await wait(p, 300);
  await p.screenshot({ path: `shots/real/${name}-${W}${THEME === "dark" ? "-dark" : ""}.png`, fullPage: false });
  if (process.env.FULL && ["quality", "welcome"].includes(name)) for (let n = 1, top = -1; n < 14; n++) {                       // the rest of a long screen, one window at a time
    const at = await p.locator("#main, main").first().evaluate((m) => { m.scrollBy({ top: m.clientHeight - 90, behavior: "instant" }); return m.scrollTop; }); if (at === top) break; top = at; await wait(p, 900); await p.screenshot({ path: `shots/real/${name}-${W}-${n}.png` });
  }
});
