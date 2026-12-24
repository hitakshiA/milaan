// Draws the stand-in pages with a headless Chrome, measures where every figure landed, and writes mock/.
// Run: npm run fixtures. Everything on these pages is invented.
import { readFileSync, writeFileSync, mkdirSync, rmSync } from "node:fs";
import { chromium } from "@playwright/test";
import { papers, pages, html, W, Z } from "./story.mjs";
import { checks, lines, questions, effects } from "./checks.mjs";

const kalam = (w) => `data:font/woff2;base64,${readFileSync(new URL(`../node_modules/@fontsource/kalam/files/kalam-latin-${w}-normal.woff2`, import.meta.url)).toString("base64")}`;
const css = `
@font-face{font-family:Hand;src:url(${kalam(400)});font-weight:400}
*{box-sizing:border-box}body{margin:0;width:1200px;height:1698px;overflow:hidden;background:#d9d6cd}
.sheet{position:relative;width:1200px;height:1698px;padding:90px 80px;font:25px/1.45 "Times New Roman",serif;color:#26241f;background:#f7f5ef;transform:rotate(.25deg)}
.sheet:after{content:"";position:absolute;inset:0;background:radial-gradient(120% 90% at 40% 35%,transparent 55%,#8a80661f);pointer-events:none}
header{text-align:center;margin-bottom:28px}h1{font-size:34px;letter-spacing:1px;margin:0}header p{margin:4px 0}.big{font-size:28px;font-weight:bold}
ol{padding-left:36px}li{margin:16px 0}table{width:100%;border-collapse:collapse;margin:18px 0}
th,td{border:1.5px solid #55514a;padding:11px 10px;text-align:left;vertical-align:middle}th{font-size:21px;background:#e9e6dc}.n{text-align:right;white-space:nowrap;position:relative}
.wide{font-size:22px;padding:90px 46px}.wide th{font-size:19px}.wide td,.wide th{padding:12px 7px}.foot td{font-weight:bold}
.sign{display:flex;justify-content:space-between;margin-top:150px;padding:0 30px}.sign span{border-top:1.5px solid #55514a;padding:8px 26px}.sign span:empty{border:0}
.f{display:inline-block;padding:0 3px}.faint{color:#c4c0b4;font-size:18px}.grid td{text-align:center;letter-spacing:1px}
.photo{background:linear-gradient(100deg,#e6e0d0,#f3efe3 40%,#dcd5c2);transform:perspective(2600px) rotateY(3deg) rotate(-.6deg)}
.book{background:#f5f1e4;padding:60px 60px;background-image:repeating-linear-gradient(#0000 0 57px,#a9c0cf88 57px 58.5px)}
.book header{display:flex;justify-content:space-between;margin-bottom:6px;font-size:20px}.pno{font-size:24px;font-weight:bold}
.book th{font-size:19px;background:#ece6d3;text-align:center}.book td{height:74px;padding:4px 9px}.book.pipes td{height:58px}.book .foot td{border-top:3px double #55514a}
.h{font-family:Hand;font-size:34px;line-height:1.1;color:#1d3b86;display:inline-block}.book td:nth-child(2) .h{font-size:29px}.hline{display:flex;justify-content:space-between;margin:16px 0 8px}.hline .h{font-size:33px}
.struck{background:linear-gradient(transparent 48%,#1d3b86 48% 52%,transparent 52%)}.struck .h{opacity:.75}
.tick{position:absolute;width:34px;left:2px;top:14px}.lr>.tick{position:static;width:80px}.lr td{height:92px}.lr .k{width:300px;font-size:24px}
.stamp{position:absolute;width:290px;height:290px;border:7px double #5a3a8e;border-radius:50%;color:#5a3a8e;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:14px;text-align:center;font:bold 20px Helvetica,sans-serif;transform:rotate(-14deg);opacity:.72;mix-blend-mode:multiply;padding:26px}.stamp i{font-style:normal;font-size:36px}.stamp b{font-size:17px}
.over{width:250px;height:250px;opacity:.8}.over i{font-size:44px;background:#5a3a8ecc;color:#5a3a8e;padding:4px 10px}
.blot{position:relative;filter:blur(1.1px)}.blot:after{content:"";position:absolute;left:44%;top:12%;width:26px;height:30px;border-radius:46% 54% 60% 40%;background:#1d3b86;opacity:.5;filter:blur(2.5px)}
`;
const out = new URL("../mock/public/mock/", import.meta.url).pathname;
rmSync(out, { recursive: true, force: true });
mkdirSync(out + "pages", { recursive: true }); mkdirSync(out + "crops", { recursive: true });

const figures = new Map(papers.flatMap((p) => [...Object.values(p.fields), ...p.rows.flatMap((r) => Object.values(r.figures))]).map((f) => [f.id, f]));
const boxes = {};
const browser = await chromium.launch({ channel: "chrome" });
const queue = [...pages];
async function worker() {
  const tab = await browser.newPage({ viewport: { width: 1200, height: 1698 } });
  for (let pg; (pg = queue.shift()); ) {
    await tab.setContent(`<!doctype html><style>${css}</style>${html[pg.id].replace("@@STAMP@@", "")}`);
    await tab.evaluate(async (stamped) => {
      await document.fonts.ready;
      if (!stamped) return;
      const a = document.querySelector('[data-f="mb48-r2-length"]').getBoundingClientRect(), q = document.querySelector('[data-f="mb48-r2-quantity"]').getBoundingClientRect(), root = document.querySelector(".sheet");
      for (const r of [a, q]) root.insertAdjacentHTML("beforeend", `<div class="stamp over" style="left:${r.x + r.width / 2 - 125}px;top:${r.y + r.height / 2 - 125}px"><b>DEVGAON MUNICIPAL</b><i>PASSED</i><b>WARD 12</b></div>`);
    }, pg.id === "mb48");
    const found = await tab.evaluate(() => [...document.querySelectorAll("[data-f]")].map((e) => { const r = e.getBoundingClientRect(); return [e.dataset.f, r.x, r.y, r.right, r.bottom]; }));
    const f4 = (n, of) => Math.max(0, Math.min(1, Number((n / of).toFixed(4))));
    for (const [id, x0, y0, x1, y1] of found) boxes[id] = { page_id: pg.id, x0: f4(x0 - 4, 1200), y0: f4(y0 - 2, 1698), x1: f4(x1 + 4, 1200), y1: f4(y1 + 2, 1698) };
    await tab.screenshot({ path: `${out}pages/${pg.id}.jpg`, type: "jpeg", quality: 58 });
    for (const q of questions) {
      const b = boxes[q.figure_id];
      if (b?.page_id !== pg.id) continue;
      const x = b.x0 * 1200, y = b.y0 * 1698, w = (b.x1 - b.x0) * 1200, h = (b.y1 - b.y0) * 1698;
      await tab.screenshot({ path: `${out}crops/${q.id}.jpg`, type: "jpeg", quality: 85, clip: { x: x - 26, y: y - 14, width: w + 52, height: h + 28 } });
      await tab.screenshot({ path: `${out}crops/${q.id}-row.jpg`, type: "jpeg", quality: 75, clip: { x: 40, y: y - 90, width: 1120, height: h + 180 } });
    }
  }
}
await Promise.all([worker(), worker(), worker()]);
await browser.close();

// Links in story.mjs that were never drawn are a bug in the story, so say so.
for (const f of figures.values()) { f.box = boxes[f.id] ?? null; if (!f.box) console.warn("no box:", f.id); }
for (const c of checks) for (const id of c.figures) if (!figures.has(id)) console.warn("unknown figure", id, "in", c.id);
for (const f of figures.values()) for (const p of f.proofs) p.figures = p.figures.filter((id) => figures.has(id));

const have = (kind, needed_for, paper_ids) => ({ kind, needed_for, state: paper_ids.length ? "present" : "paper_missing", paper_ids });
const of = (project, kind) => papers.filter((p) => p.project_id === project && p.kind === kind).map((p) => p.id);
const list = (project, xs) => xs.map(([k, ...n]) => have(k, n, of(project, k)));
const projects = [
  { id: W, name: "Ward 12 storm water drain and water main", pack: "construction", checklist: list(W, [["agreement", "Rate of each item", "Quantity limit"], ["measurement_book", "Length x breadth x depth", "Page totals", "Same work measured twice"], ["invoice", "Material bought covers what was measured", "Invoice used once"], ["test_report", "Cube test for each casting day", "Pipe and steel tests"], ["last_bill", "Quantity up to last bill"], ["running_bill", "All checks"]]) },
  { id: Z, name: "Devgaon yard lorry transport, December", pack: "freight", checklist: list(Z, [["rate_contract", "Rate for each route"], ["lorry_receipt", "Weight", "Receipt billed once"], ["freight_bill", "All checks"]]) },
];
writeFileSync(new URL("../mock/db.json", import.meta.url), JSON.stringify({ projects, papers, pages, checks, lines, questions, effects }));
console.log(pages.length, "pages,", figures.size, "figures,", checks.length, "checks");
