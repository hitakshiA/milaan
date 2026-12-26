// Photographs an installed Milaan for the website (web/src/assets/story/desk-*.webp): the sign-in, the list, the people, the machine.
// usage: node demo/desk.mjs http://127.0.0.1:8140      a NEW installation with nobody in it and the saved readings, for example
//   MILAAN_ENGINE=milaan.saved_engine:SavedEngine python web/tests/real/office.py /tmp/milaan-office-test 8140
// The people are invented. The bills are the samples that come with Milaan.
import { createRequire } from "node:module";
import { writeFileSync } from "node:fs";
import { execSync } from "node:child_process";
const { chromium } = createRequire(new URL("../web/package.json", import.meta.url))("playwright-core");
const [home = "http://127.0.0.1:8140"] = process.argv.slice(2), out = new URL("../web/src/assets/story/", import.meta.url);
const b = await chromium.launch({ channel: "chromium" }), c = await b.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1.5, colorScheme: "light", reducedMotion: "reduce" }), p = await c.newPage(), bad = [];
p.on("pageerror", (x) => bad.push(String(x))); await p.addInitScript(() => { localStorage.setItem("milaan.toured", "1"); localStorage.setItem("milaan.theme", "light"); });
const small = await c.newPage(), shot = async (name) => {
  await p.mouse.move(2, 2); await p.waitForTimeout(500); const png = (await p.screenshot({ type: "png" })).toString("base64");
  const webp = await small.evaluate(async (d) => { const i = new Image(); i.src = `data:image/png;base64,${d}`; await i.decode(); const v = document.createElement("canvas"); v.width = i.width; v.height = i.height; v.getContext("2d").drawImage(i, 0, 0); return v.toDataURL("image/webp", 0.88).split(",")[1]; }, png);
  writeFileSync(new URL(`desk-${name}.webp`, out), Buffer.from(webp, "base64")); console.log(name, Math.round(webp.length * 0.75 / 1024), "KB");
};
const WORD = "lift the paper gently 7";
const made = await (await fetch(`${home}/api/setup`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ office: "Buildings Division 2", name: "Meera Joshi", login: "meera", password: WORD }) })).json();
const H = { authorization: `Bearer ${made.token}`, "content-type": "application/json" }, post = async (path, body) => { const r = await fetch(`${home}/api${path}`, { method: "POST", headers: H, body: JSON.stringify(body ?? {}) }); if (!r.ok) throw new Error(`${path} ${r.status} ${await r.text()}`); return r.status === 204 ? null : r.json(); };
for (const [login, name, role] of [["farhan", "Farhan Ali", "engineer"], ["lakshmi", "Lakshmi Nair", "clerk"], ["joseph", "Joseph Dsouza", "clerk"]]) await post("/office/people", { login, name, role, is_admin: false });
const samples = (await (await fetch(`${home}/api/samples`, { headers: H })).json()).filter((s) => s.ready);
for (const s of [...samples].reverse()) await post(`/samples/${s.id}`);      // the real bill last, so it stands first
for (let i = 0; i < 90; i++) { const l = await (await fetch(`${home}/api/projects`, { headers: H })).json(); if (l.length === samples.length && l.every((x) => x.lines)) break; await new Promise((ok) => setTimeout(ok, 2000)); }
await p.goto(home); await p.getByLabel("Password").waitFor(); await p.getByLabel(/name/i).first().fill("meera"); await shot("signin");
await p.getByLabel("Password").fill(WORD); await p.keyboard.press("Enter"); await p.getByRole("heading", { name: "Bills to check" }).waitFor(); await p.waitForTimeout(3500); await shot("list");
await p.getByRole("link", { name: "Settings" }).click(); await p.getByRole("link", { name: "People", exact: true }).click(); await p.waitForTimeout(1200); await shot("people");
if (process.env.BACKUP) execSync(process.env.BACKUP, { stdio: "inherit" });      // the command that makes a backup of this installation, so that the screen of the machine has one to name
await p.getByRole("link", { name: "This machine" }).click(); await p.waitForTimeout(1500); await shot("machine");
if (bad.length) console.log(bad); await b.close();
