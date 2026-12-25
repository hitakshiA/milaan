// Sets passages of Belebele as printed pages, one picture each.   usage: node print_langs.mjs folder_with_belebele [pages per language]      writes pages.json and pics/ there
import { createRequire } from "node:module";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
const { chromium } = createRequire(new URL("../../web/package.json", import.meta.url))("playwright-core"), [dir, many = "20"] = process.argv.slice(2);
const L = { English: "eng_Latn", Hindi: "hin_Deva", Marathi: "mar_Deva", Bengali: "ben_Beng", Tamil: "tam_Taml", Telugu: "tel_Telu", Gujarati: "guj_Gujr", Kannada: "kan_Knda", Malayalam: "mal_Mlym", Punjabi: "pan_Guru", Urdu: "urd_Arab", Odia: "ory_Orya", Assamese: "asm_Beng", Nepali: "npi_Deva" };
mkdirSync(`${dir}/pics`, { recursive: true }); const b = await chromium.launch({ channel: "chromium" }), out = [];
await Promise.all(Object.entries(L).map(async ([lang, code]) => {
  const p = await b.newPage({ viewport: { width: 1000, height: 700 }, deviceScaleFactor: 1.4 }), T = [...new Set(readFileSync(`${dir}/${code}.jsonl`, "utf8").trim().split("\n").map((l) => JSON.parse(l)).sort((a, z) => (a.link + a.question_number).localeCompare(z.link + z.question_number)).map((r) => r.flores_passage))].filter((_, i) => i % 24 === 5).slice(0, +many);
  for (const [i, text] of T.entries()) { await p.setContent(`<body style="margin:0;background:#fbfaf6"><div dir="${code === "urd_Arab" ? "rtl" : "ltr"}" style="padding:56px 64px;font:24px/1.7 'Noto Serif','Noto Serif Devanagari','Noto Serif Bengali','Noto Serif Tamil','Noto Serif Telugu','Noto Serif Gujarati','Noto Serif Kannada','Noto Serif Malayalam','Noto Serif Gurmukhi','Noto Sans Oriya','Noto Naskh Arabic',serif;color:#1c1c1c">${text.replace(/</g, "&lt;")}</div></body>`); const file = `pics/${code}_${i}.png`; await p.locator("div").screenshot({ path: `${dir}/${file}` }); out.push({ lang, file, text }); }
}));
writeFileSync(`${dir}/pages.json`, JSON.stringify(out)); await b.close(); console.log(out.length, "pages");
