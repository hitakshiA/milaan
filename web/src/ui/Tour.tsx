import { useEffect, useLayoutEffect, useRef, useState, useSyncExternalStore, type ReactNode } from "react";
import { AnimatePresence, motion } from "motion/react";
import type { BillLine, Project } from "../types";
import { cn } from "../kit/cn";
import { api, REPLAY, type Sample } from "../lib/api";
import { cmp, isZero, qty } from "../lib/format";
import { go, parse } from "../lib/router";
import { refresh, useLoad } from "../lib/store";
import { brief, unit, why } from "../lib/words";
import { Button, tap, useNarrow } from "./bits";
import { ArrowRight, X } from "./icons";
import { count, Papers, Steps, type Run } from "./Intro";
import { whole as money } from "./Money";

/** The way through the product for somebody who has never seen it: one real bill, from the pile of papers to the answer. The screens stay live underneath, so everything can be tried on the way. */
interface Way { p: Project; page: string; narrow?: boolean; hold?: BillLine; pay?: BillLine; asked?: { question: string; lang: string }; sample?: Sample; run?: Run }
interface Stop { to: (w: Way) => string[]; at: string; title: string; text?: (w: Way) => ReactNode; wide?: { at: number; body: (w: Way) => ReactNode }; skip?: (w: Way) => boolean; tall?: boolean; type?: boolean; card?: "low" }

const STOPS: Stop[] = [
  { to: () => (REPLAY ? ["live"] : []), at: "", title: "Should this bill be paid?", text: ({ p }) => <>A contractor finished a job and asks for <b>Rs {money(p.claimed)}</b>. The proof is a pile of papers, and much of it is written by hand. Milaan reads the pile, compares it with the bill, and says what the papers prove and what to hold back.</> },
  { to: () => [], at: "", title: "What these papers are", wide: { at: 900, body: ({ p, sample }) => <Papers p={p} sample={sample!} /> }, skip: (w) => !w.sample },
  { to: () => [], at: "", title: "How Milaan worked through them", wide: { at: 1060, body: ({ run }) => <Steps run={run!} saved={REPLAY} /> }, skip: (w) => !w.run },
  { to: ({ p }) => ["p", p.id, "file"], at: "papers", title: "It starts with a pile of papers", text: () => "What the contractor asks for, what the engineer measured, what was agreed, what the laboratory found. The pages came in mixed up. Milaan straightened them and sorted them.", tall: true },
  { to: ({ p, page }) => ["p", p.id, "page", page], at: "page", title: "Patram reads every page", text: () => <>Patram 1.5 is BharatGen's open model for documents, and <b>we fine-tuned it on handwriting</b>. It now reads 93 of 100 handwritten numbers right, where the released model reads 70. Every box is a number it found and read on this page.</>, tall: true },
  { to: ({ p, page }) => ["p", p.id, "page", page, "how"], at: "steps", title: "It doesn't trust one look", text: () => `Each number is read several times, alone and in its row. Then the sums decide: length times width has to give the area written beside it. ${tap()} a step to see it on the page.`, tall: true, card: "low" },
  { to: ({ p }) => ["p", p.id, "bill"], at: "parts", title: "The result, in four parts", text: () => "For green, the papers agree and an engineer can approve it. Red is on hold because two papers disagree. Amber waits for a person to read some unclear handwriting. Grey needs a page that is missing from the pile." },
  { to: ({ p, hold }) => ["p", p.id, "bill", hold!.id], at: "verdict", title: "Here the papers disagree", text: ({ hold, narrow }) => <><b>{why(hold!.reason).replace(/:.*$/s, "")}.</b> So Milaan holds back exactly this amount. {narrow ? "The two papers stand above it, one at a time, with the place marked. Below it, an engineer decides about the money." : "Both pages are open on the left with the place marked. On the right, an engineer decides about the money."}</>, skip: (w) => !w.hold, card: "low" },
  { to: ({ p, pay }) => ["p", p.id, "bill", pay!.id], at: "verdict", title: "Here they agree", text: ({ pay, narrow }) => <>{brief(pay!.description)}. The bill claims <span className="whitespace-nowrap">{qty(pay!.claimed_qty)} {unit(pay!.unit)}</span>, and the engineer's book comes to the same. {narrow ? "The numbers are marked on the papers above." : "The lines run from the numbers on the pages to the comparison on the right."}</>, skip: (w) => !w.pay, card: "low" },
  { to: ({ p }) => ["p", p.id, "questions"], at: "type", title: "When it isn't sure, it asks you", text: () => <>Milaan never guesses. Type the number you see in the ring{REPLAY && <Hint />} and press Save. Watch the amount at the top: one answer can set a whole line free.</>, type: true, card: "low" },
  { to: ({ p, asked }) => ["p", p.id, "ask", ...(asked ? [asked.question] : [])], at: "answer", title: "Ask the papers in your language", text: ({ asked }) => <>{asked ? `This question is in ${asked.lang}. ` : ""}Milaan takes questions in 14 languages. The answer always comes with the page it stands on. If the papers don't say it, Milaan tells you so.</>, tall: true },
  { to: ({ p }) => ["p", p.id, "send"], at: "send", title: "Send the answer", text: () => "The contractor gets a letter that explains every amount on hold. The office gets an Excel file with working formulas. Who did what, and when, is kept in the history." },
  { to: () => ["quality"], at: "trade", title: "How do we know it is right?", text: () => <>On public receipts it accepted 1,433 figures by itself, and <b>4 of them were wrong</b>. We also tested it on 72 city bills it had never seen, on pages we damaged on purpose, on hidden instructions inside papers, and in 14 languages. Every result is here.</> },
  { to: () => ["research"], at: "", title: "What it took to build this", text: () => "Four training runs of our own Patram, a proof for every figure and a search over thousands of pages. Here is every test, what Patram taught us, what we threw away and what still fails.", skip: () => !REPLAY },
  { to: () => ["live"], at: "live", title: "Now try it live", text: () => <>The Patram 1.5 we fine-tuned is running here on a graphics card at Hugging Face. Pick a page or add your own and press <b>Run it live</b>. You see every request to the model, how sure it was, and the sums that prove a number.</>, skip: () => !REPLAY, tall: true },
];

/** What the first ring holds, as long as it is the one on the screen. Only the recording knows. */
function Hint() {
  const [figure, setFigure] = useState("");
  useEffect(() => { const t = setInterval(() => setFigure(document.querySelector<HTMLElement>("[data-tour=ring] [data-fig]")?.dataset.fig ?? ""), 200); return () => clearInterval(t); }, []);
  const text = useLoad(figure ? `typed:${figure}` : null, () => api.typed(figure)).data?.text;
  return text ? <> (it says <b>{text}</b>)</> : null;
}

let on: number | null = null;
const ears = new Set<() => void>(), KEY = "milaan.toured", tell = () => ears.forEach((f) => f());
const set = (n: number | null) => { on = n; if (n === null) localStorage.setItem(KEY, "1"); tell(); };
export const startTour = () => { go(...(REPLAY ? ["live"] : [])); set(0); };
const listen = (f: () => void) => { ears.add(f); return () => { ears.delete(f); }; };

async function scout(): Promise<Way | null> {
  let list = await api.projects(), first = list.find((p) => !isZero(p.claimed) && p.progress.stage === "done");
  if (!first) { const s = (await api.samples()).find((x) => x.ready); if (!s) return null; await api.openSample(s.id); refresh("projects"); return null; }
  const [p, bill, saved, samples, open] = await Promise.all([api.project(first.id), api.bill(first.id), REPLAY ? api.saved() : Promise.resolve([]), api.samples(), api.questions(first.id)]), by = new Map<string, number>();
  for (const x of p.papers) for (const r of x.rows) for (const f of Object.values(r.figures)) if (x.kind === "measurement_book" || x.kind === "lorry_receipt") if (f.box && f.state === "accept") by.set(f.box.page_id, (by.get(f.box.page_id) ?? 0) + 1);
  const page = [...by].sort((a, b) => b[1] - a[1])[0]?.[0] ?? p.papers[0]!.page_ids[0]!, big = (a: BillLine, b: BillLine) => cmp(b.claimed_amount ?? "0", a.claimed_amount ?? "0");
  const stories = await Promise.all(p.papers.flatMap((x) => x.page_ids).map((id) => api.reading(id))).catch(() => null);
  return { p, page, sample: samples.find((x) => x.real && (REPLAY || x.name === p.name)), run: stories ? count(p, stories, bill.lines.length, open.length) : undefined, hold: bill.lines.filter((l) => l.result === "hold").sort(big)[0], pay: bill.lines.filter((l) => (l.result === "pass" || l.result === "note") && l.measured_qty && !isZero(l.claimed_amount)).sort((a, b) => Number(a.result === "note") - Number(b.result === "note") || big(a, b))[0], asked: saved.find((q) => q.lang === "Tamil") ?? saved.find((q) => q.lang === "Hindi") };
}

export function Tour() {
  const narrow = useNarrow(), n = useSyncExternalStore(listen, () => on), [found, setWay] = useState<Way | null>(null), way = found && { ...found, narrow }, [box, setBox] = useState<DOMRect | null>(null), card = useRef<HTMLDivElement>(null), next = useRef<HTMLDivElement>(null), met = useRef<Stop | null>(null);
  // The first time somebody comes to the list of bills, the tour offers itself.
  useEffect(() => { const look = () => { if (["home", "live"].includes(parse(location.hash).name) && !localStorage.getItem(KEY) && on === null && REPLAY && innerWidth > 0) set(0); }; look(); addEventListener("hashchange", look); return () => removeEventListener("hashchange", look); }, []);
  useEffect(() => { if (n === null || found) return; let live = true; const t = setInterval(() => void find(), 1500), find = async () => { const w = await scout().catch(() => null); if (w && live) { setWay(w); clearInterval(t); } }; void find(); return () => { live = false; clearInterval(t); }; }, [n, found]);
  const stop = n === null ? null : STOPS[n]!, stops = STOPS.filter((s) => !way || !s.skip?.(way)), i = stop ? stops.indexOf(stop) : -1;
  const move = (by: number) => { const to = stops[i + by]; if (to) set(STOPS.indexOf(to)); else if (by > 0) set(null); };
  useEffect(() => { if (stop && found) go(...stop.to(found)); }, [stop, found]);
  // The ring follows its place on the screen, also while the screen loads, scrolls or changes size.
  useEffect(() => {
    if (!stop?.at) { setBox(null); return; }
    let frame = 0, was = "", shown = false; const since = performance.now();
    const see = () => {
      frame = requestAnimationFrame(see);
      const el = document.querySelector<HTMLElement>(`[data-tour="${stop.at}"]`), at = el?.getBoundingClientRect(); let r = at!; if (!el || !at?.width) { if (was) { was = ""; setBox(null); } return; }
      if (narrow) {
        // The ring keeps to the part that can be seen. In the first second, while the screen still settles, its place is brought into view.
        let [x0, y0, x1, y1] = [r.left, r.top, r.right, r.bottom], room = innerHeight; for (let p = el.parentElement; p && p !== document.body; p = p.parentElement) if (getComputedStyle(p).overflowY !== "visible") { const b = p.getBoundingClientRect(); [x0, y0, x1, y1] = [Math.max(x0, b.left), Math.max(y0, b.top), Math.min(x1, b.right), Math.min(y1, b.bottom)]; room = Math.min(room, b.height); }
        if (y1 - y0 < Math.min(r.height, room) - 12 && performance.now() - since < 1200) el.scrollIntoView({ block: r.height > room - 24 ? "start" : "center" });
        r = new DOMRect(x0, y0, Math.max(0, x1 - x0), Math.max(0, y1 - y0)); if (r.height < 12) { if (was) { was = ""; setBox(null); } return; }
      } else if (!shown) { shown = true; if (r.top < 0 || r.top > innerHeight * 0.6) el.scrollIntoView({ block: "center" }); }
      const now = [r.x, r.y, r.width, r.height].map(Math.round).join(); if (now !== was) { was = now; setBox(r); }
    };
    see(); return () => cancelAnimationFrame(frame);
  }, [stop, narrow]);
  useEffect(() => {
    if (!stop) return;
    // On a phone the cursor comes to the card once. After that it stays where the person puts it, or the keyboard would close under the hand.
    const same = met.current === stop && !!way; if (way) met.current = stop;
    if (!stop.type && !(narrow && same)) next.current?.querySelector<HTMLElement>("button:last-of-type")?.focus({ preventScroll: true });
    const press = (e: KeyboardEvent) => { const typing = /^(INPUT|TEXTAREA|SELECT)$/.test((e.target as HTMLElement).tagName) && !!(e.target as HTMLInputElement).value; if (e.key === "Escape") { e.stopPropagation(); set(null); } else if (!typing && e.key === "ArrowRight") move(1); else if (!typing && e.key === "ArrowLeft") move(-1); };
    addEventListener("keydown", press, true); return () => removeEventListener("keydown", press, true);
  });
  // The card is placed by its real height, which changes with every stop.
  const [H, setH] = useState(250);
  useEffect(() => { const el = card.current; if (!el) return; const o = new ResizeObserver(() => setH(el.getBoundingClientRect().height)); o.observe(el); return () => o.disconnect(); }, [stop]);
  const [, resized] = useState(0); useEffect(() => { const f = () => resized((k) => k + 1); addEventListener("resize", f); return () => removeEventListener("resize", f); }, []);
  const first = i === 0, last = i === stops.length - 1, wide = stop?.wide, mid = first || !!wide, vw = innerWidth, vh = innerHeight, W = Math.min(vw - (narrow ? 24 : 32), wide ? wide.at : first || narrow ? 520 : 380), pad = narrow ? 3 : 8, gap = 22,
    low = narrow && !mid && vh < 560;      // the keyboard is open: only the title and the buttons stay
  const lift = narrow && stop && !mid ? H + 20 : 0; useLayoutEffect(() => { document.documentElement.style.setProperty("--tour", `${lift}px`); return () => { document.documentElement.style.removeProperty("--tour"); }; }, [lift]);
  const ring = box && { x: Math.max(4, box.x - pad), y: Math.max(4, box.y - pad), width: Math.min(vw - 4 - Math.max(4, box.x - pad), box.width + 2 * pad), height: Math.min(vh - 8 - Math.max(0, box.y - pad), box.height + 2 * pad) };
  const fit = (v: number, room: number, len: number) => Math.max(16, Math.min(room - len - 16, v));
  const spot = () => {
    if (narrow) return { x: (vw - W) / 2, y: mid ? Math.max(12, (vh - H) / 2) : vh - H - 10 };
    if (mid) return { x: (vw - W) / 2, y: Math.max(16, (vh - H) / 2 - (first ? 20 : 0)) };
    if (!ring || (stop?.tall && ring.width > vw * 0.6)) return { x: vw - W - 24, y: vh - H - 24 };
    const right = vw - ring.x - ring.width, left = ring.x, below = vh - ring.y - ring.height, above = ring.y;
    if (left > W + gap + 16 && right < W + gap + 16) return { x: ring.x - W - gap, y: stop?.card === "low" ? vh - H - 24 : fit(ring.y, vh, H) };
    if (right > W + gap + 16) return { x: ring.x + ring.width + gap, y: fit(ring.y, vh, H) };
    if (below > H + gap + 16) return { x: fit(ring.x + 16, vw, W), y: ring.y + ring.height + gap };
    if (above > H + gap + 16) return { x: fit(ring.x + 16, vw, W), y: ring.y - H - gap };
    return { x: vw - W - 24, y: vh - H - 24 };
  };
  const spring = { type: "spring", stiffness: 260, damping: 32 } as const;
  return (
    <AnimatePresence>{stop && (
      <motion.div key="tour" className="noprint pointer-events-none fixed inset-0 z-[60]" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.25 }}>
        {mid ? <div className="pointer-events-auto absolute inset-0 bg-black/45" /> : ring ? <motion.div aria-hidden="true" className="absolute rounded-[16px] shadow-[0_0_0_2.5px_var(--tie-line),0_0_0_200vmax_rgb(0_0_0/0.34)]" initial={false} animate={ring} transition={spring} /> : null}
        <motion.section ref={card} role="region" aria-label="Tour" aria-live="polite" className="pointer-events-auto absolute top-0 left-0 @container overflow-y-auto rounded-[20px] bg-raised p-6 text-ink shadow-float narrow:flex narrow:flex-col narrow:overflow-hidden narrow:p-0" style={{ width: W, maxHeight: vh - (narrow ? 24 : 32), padding: wide && !narrow ? 32 : undefined }} initial={false} animate={spot()} transition={spring}>
          <button type="button" aria-label="Close the tour" onClick={() => set(null)} className="absolute top-3.5 right-3.5 z-1 grid size-8 place-items-center rounded-lg text-ink-3 hover:bg-hover hover:text-ink narrow:top-1.5 narrow:right-1.5 narrow:size-11"><X size={16} /></button>
          <AnimatePresence mode="wait" initial={false}><motion.div key={n} className="narrow:min-h-0 narrow:overflow-y-auto narrow:px-5 narrow:pt-4" initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, transition: { duration: 0.1 } }} transition={{ duration: 0.25 }}>
            <h2 className={cn("pr-8 font-semibold tracking-[-0.022em]", mid ? "text-[28px]/[34px] narrow:text-[25px]/[31px]" : "text-[20px]/[26px] narrow:text-[18px]/[24px]")}>{stop.title}</h2>
            {way && stop.wide?.body(way)}
            {way && stop.text && !low && <p className={cn("mt-2 text-ink-2 [&_b]:font-semibold [&_b]:text-ink", first ? "text-[16px]/[25px]" : "text-[15px]/[23px] narrow:mt-1 narrow:text-[15px]/[21px]")}>{stop.text(way)}</p>}
            {!way && <p className="mt-2 text-[15px]/[23px] text-ink-2">Opening the bill.</p>}
          </motion.div></AnimatePresence>
          <div className={cn("mt-5 flex items-center gap-4 narrow:mt-0 narrow:shrink-0 narrow:px-5 narrow:pt-3 narrow:pb-4", first || (last && !narrow) ? "justify-end" : "justify-between")}>
            {narrow && !first && <span className="num shrink-0 text-[14px] text-ink-3">{i + 1} of {stops.length}</span>}<span className={cn("flex shrink-0 gap-1", (first || last || narrow) && "hidden")} role="img" aria-label={`Step ${i + 1} of ${stops.length}`}>{stops.map((_, k) => <i key={k} className={cn("h-1.5 rounded-full transition-all duration-300", k === i ? "w-5 bg-tie-line" : k < i ? "w-1.5 bg-tie-line" : "w-1.5 bg-press")} />)}</span>
            <div ref={next} className={cn("flex gap-2", first && narrow && "w-full flex-col-reverse")}>{first ? <Button variant="quiet" size="lg" onClick={() => set(null)}>Look around by myself</Button> : <Button size={mid || narrow ? "lg" : "md"} onClick={() => move(-1)}>Back</Button>}
              {last ? <Button variant="primary" size={narrow ? "lg" : "md"} onClick={() => { set(null); if (REPLAY) go("live"); else if (way) go("p", way.p.id, "bill"); }}>{REPLAY ? "Open the live demo" : "Try the bill"}</Button> : <Button variant="primary" size={mid || narrow ? "lg" : "md"} disabled={!way} onClick={() => move(1)}>{first ? "Start the tour" : "Next"}<ArrowRight size={15} weight="bold" /></Button>}</div>
          </div>
        </motion.section>
      </motion.div>)}</AnimatePresence>
  );
}
