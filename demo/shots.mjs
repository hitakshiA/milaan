// Photographs five screens of the running product for the first page (web/src/assets/story/app-*.webp).
// usage: node demo/shots.mjs http://127.0.0.1:8080 [words of the bill's name]      needs a running Milaan with the bill open (./milaan.sh try) and Playwright in web/node_modules
// The pictures are the real screens, 1600 by 900 at one and a half times. Nothing in them is edited.
import { createRequire } from "node:module";
import { writeFileSync } from "node:fs";
const { chromium } = createRequire(new URL("../web/package.json", import.meta.url))("playwright-core");
const [home = "http://127.0.0.1:8080", want = "school"] = process.argv.slice(2), WHO = { "X-Person": "clerk@demo" }, out = new URL("../web/src/assets/story/", import.meta.url);
const get = async (path) => (await fetch(`${home}/api${path}`, { headers: WHO })).json(), file = (await get("/projects")).find((x) => x.name.toLowerCase().includes(want.toLowerCase()));
if (!file) throw new Error(`no open bill with "${want}" in its name`);
const b = await chromium.launch({ channel: "chromium" }), c = await b.newContext({ viewport: { width: 1600, height: 900 }, deviceScaleFactor: 1.5, colorScheme: "light", reducedMotion: "reduce" }), p = await c.newPage(), bad = [];
p.on("pageerror", (x) => bad.push(String(x)));
await p.addInitScript(() => { localStorage.setItem("milaan.toured", "1"); localStorage.setItem("milaan.theme", "light"); localStorage.setItem("milaan.person", "clerk@demo"); });
const open = async (...at) => { await p.goto(`${home}/#/p/${file.id}/${at.map(encodeURIComponent).join("/")}`); await p.waitForTimeout(3500); };      // the page keeps a line to the server open, so it is never "idle"
const small = await c.newPage();      // the browser itself writes the webp
const shot = async (name) => {
  await p.mouse.move(2, 2); await p.waitForTimeout(300); const png = (await p.screenshot({ type: "png" })).toString("base64");
  const webp = await small.evaluate(async (d) => { const i = new Image(); i.src = `data:image/png;base64,${d}`; await i.decode(); const v = document.createElement("canvas"); v.width = i.width; v.height = i.height; v.getContext("2d").drawImage(i, 0, 0); return v.toDataURL("image/webp", 0.86).split(",")[1]; }, png);
  writeFileSync(new URL(`app-${name}.webp`, out), Buffer.from(webp, "base64")); console.log(name, Math.round(webp.length * 0.75 / 1024), "KB");
};
await open("file"); await shot("papers");
await open("bill"); await shot("result");
await p.locator("a[href*='/bill/']").first().click(); await p.waitForTimeout(3500); await shot("proof");      // the first line of the result is the largest one on hold
await open("questions"); await shot("question");
await open("ask"); const box = p.getByRole("textbox").last(); await box.fill("டைல்ஸ் தரையின் விலை என்ன?"); await box.press("Enter"); await p.getByText("1261.40").first().waitFor({ timeout: 60000 }); await p.waitForTimeout(3000); await shot("ask");      // Tamil: what is the rate for the tile floor?
if (bad.length) console.log(bad); await b.close();
