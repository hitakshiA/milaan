import { useEffect, useRef, useState, type DragEvent, type ReactNode } from "react";
import { BorderBeam } from "border-beam";
import { AnimatePresence, motion } from "motion/react";
import { ThinkingOrb } from "thinking-orbs";
import type { Check as Rule, Paper, PaperKind, Project } from "../types";
import { cn } from "../kit/cn";
import { DropdownMenu } from "../kit/affectui/dropdown-menu";
import { ProgressiveBlur } from "../kit/motion-primitives/progressive-blur";
import { TextShimmer } from "../kit/motion-primitives/text-shimmer";
import { api, playsSaved, REPLAY, type LivePage } from "../lib/api";
import { count, day } from "../lib/format";
import { go, href } from "../lib/router";
import { refresh, useLoad } from "../lib/store";
import { PAPER, PAPER_HELP, STAGE } from "../lib/words";
import { Button, finger, Glyph, say, tap, Thumb } from "../ui/bits";
import { BILL, lineTag, pageNo, paperTitle } from "../ui/file";
import { CaretDown, Check, Plus, UploadSimple } from "../ui/icons";
import { FREIGHT_KINDS, KINDS, PageMenu } from "../ui/PageMenu";
import { setRightNow } from "../ui/right";
import { Head } from "../ui/Shell";

const small = (n: string) => n.charAt(0).toLowerCase() + n.slice(1);
const PILE: Record<string, PaperKind[]> = { construction: ["measurement_book", "agreement", "running_bill", "invoice", "test_report"], freight: ["lorry_receipt", "rate_contract", "freight_bill"] };

export function FileView({ project, questions }: { project: Project; questions?: number }) {
  const drop = useDrop(project), running = project.progress.stage !== "done" && STAGE.some(([k]) => k === project.progress.stage), first = !project.papers.length && !running;
  const pages = useLoad(first ? null : `pages:${project.id}`, () => api.pages(project.id)), bill = useLoad(`bill:${project.id}`, () => api.bill(project.id));
  useEffect(() => { if (!running) return; const t = setInterval(() => refresh(`pages:${project.id}`), 1500); return () => clearInterval(t); }, [running, project.id]);
  const lines = bill.data?.lines ?? [], held = lines.filter((l) => l.result === "hold" && !l.decision).length, next = !lines.length ? null : questions ? (["bill", "See the result"] as const) : held ? (["bill", "See the result"] as const) : (["send", "Send the answer"] as const);
  return (
    <>
      {first ? <First project={project} drop={drop} /> : <>
        <Head title={running ? "Milaan is reading the papers" : "The papers"} note={running ? "Every page is made straight, sorted, read by Patram and proved. Nothing leaves this machine." : `This is the pile behind the bill, sorted by kind. ${tap()} a page to see what was read on it, and how.`}>
          <Button onClick={drop.choose} disabled={drop.busy}><Plus size={16} weight="bold" />{drop.busy ? "Adding" : "Add papers"}</Button>
          {next && !running && <Button variant="primary" href={href("p", project.id, next[0])}>{next[1]}</Button>}
        </Head>
        {drop.error && <p className="px-7 pb-3 font-medium text-hold narrow:px-4" role="alert">{drop.error}</p>}
        {running ? <Live project={project} pages={pages.data ?? []} /> : <Shelf project={project} pages={pages.data ?? []} add={drop.choose} />}
      </>}
      {drop.input}
      <AnimatePresence>{drop.over && !first && <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="pointer-events-none fixed inset-0 z-40 grid place-items-center bg-panel/85 backdrop-blur-sm"><Pile project={project} over /></motion.div>}</AnimatePresence>
    </>
  );
}

/* ---------- the shelf: every page of the file, by kind of paper ---------- */

function Shelf({ project, pages, add }: { project: Project; pages: LivePage[]; add: () => void }) {
  const bill = useLoad(`bill:${project.id}`, () => api.bill(project.id)).data, costs = useLoad(`costs:${project.id}`, () => api.costs(project.id)).data;
  const gaps = bill?.checks.filter((c) => c.result === "cannot_check") ?? [], known = new Set(project.checklist.map((c) => c.kind));
  const kinds = [...project.checklist.map((c) => c.kind), ...new Set(project.papers.map((p) => p.kind).filter((k) => !known.has(k)))], url = new Map(pages.map((g) => [g.id, g]));
  return (
    <div data-tour="papers" className="px-7 pb-10 narrow:px-4">
      {!REPLAY && !project.papers.some((p) => BILL.includes(p.kind)) && project.papers.some((p) => p.kind === "other") && <p role="status" className="mb-6 max-w-[860px] rounded-[14px] bg-wait-soft px-4 py-3 text-[14.5px]/[21px]"><b className="font-semibold">No page was recognised as the bill.</b> If it is among the other papers below, press “Say which paper this is” beside it.</p>}
      {kinds.map((kind) => {
        const need = project.checklist.find((c) => c.kind === kind), here = project.papers.filter((p) => p.kind === kind), gone = !here.length, n = here.reduce((t, p) => t + Math.max(1, p.page_ids.length), 0);
        const mine = gaps.filter((c) => !gone && ((kind === "test_report" && /test|report/i.test(c.rule + c.title)) || (kind === "invoice" && /invoice/i.test(c.rule))));
        return (
          <section key={kind} className="grid grid-cols-[230px_minmax(0,1fr)] gap-8 border-t narrow:grid-cols-1 narrow:gap-4 border-line py-6" data-missing={gone}>
            <div><h2 className="text-[16px]/[22px] font-semibold tracking-[-0.01em]">{PAPER[kind]}</h2><p className="mt-0.5 text-[14px]/[20px] text-ink-2">{PAPER_HELP[kind]}</p>
              {gone ? <p className="mt-0.5 flex items-center gap-1.5 text-[14px] text-ink-3"><Glyph result="cannot_check" />Not in the pile</p> : <p className="mt-0.5 text-[14px] text-ink-3">{count(n, "page")}</p>}
              {[...mine.reduce((by, c) => by.set(c.title, [...(by.get(c.title) ?? []), c]), new Map<string, Rule[]>())].map(([title, all]) => { const at = all.flatMap((c) => bill?.lines.find((l) => l.id === c.line_id) ?? []); return (
                <p key={title} className="mt-3 text-[13.5px]/[19px] text-ink-2">{title}.{!!at.length && <> It matters for {at.filter((l, i) => at.findIndex((x) => lineTag(project, x) === lineTag(project, l)) === i).map((l, i, all) => <span key={l.id}>{i > 0 && (i === all.length - 1 ? " and " : ", ")}<a className="font-medium text-ink underline decoration-line-2 underline-offset-3 hover:decoration-current touch:inline-flex touch:min-h-11 touch:items-center" href={href("p", project.id, "bill", l.id)}>{lineTag(project, l).toLowerCase()}</a></span>)}.</>}</p>); })}</div>
            {gone ? <button type="button" onClick={add} className="group flex items-center gap-5 text-left"><span className="grid h-[104px] w-[78px] shrink-0 place-items-center rounded-[5px] border border-dashed border-line-2 text-ink-3 transition-colors group-hover:border-tie-line group-hover:text-tie"><UploadSimple size={20} /></span>
              <span className="max-w-[56ch] text-[14px] text-ink-2">{need?.needed_for.length ? `Add it, and Milaan also checks: ${need.needed_for.every((s) => s.endsWith("?")) ? need.needed_for.join(" ") : `${need.needed_for.map(small).join("; ")}.`}` : "Add this paper."}</span></button>
              : <div className="flex flex-wrap gap-x-9 gap-y-6">{here.map((p) => { const title = paperTitle(project, p); return (
                <div key={p.id} className="min-w-0">{(here.length > 1 || kind === "other") && <p className="mb-2 max-w-[280px] truncate text-[13.5px] font-medium narrow:max-w-none narrow:whitespace-normal" title={title}>{title}{p.date && <span className="font-normal text-ink-3"> {day(p.date)}</span>}</p>}
                  {!REPLAY && kind === "other" && !!p.page_ids.length && <SayKind project={project} paper={p} from={p.page_ids.flatMap((g) => url.get(g) ?? [])} />}
                  {p.page_ids.length ? <ul className="flex flex-wrap gap-x-3.5 gap-y-4">{p.page_ids.map((g) => <Sheet key={g} to={href("p", project.id, "page", g)} page={url.get(g)} name={`${title}, open page ${pageNo(p, g)}`} no={p.page_ids.length > 1 || pageNo(p, g) !== 1 ? String(pageNo(p, g)) : ""} twice={p.page_ids.filter((x) => pageNo(p, x) === pageNo(p, g)).length > 1} />)}</ul> : <p className="flex h-[104px] w-[78px] items-end rounded-[5px] bg-hover p-2 text-[12.5px] break-all text-ink-3">{title}</p>}</div>); })}</div>}
          </section>
        );
      })}
      <Beside project={project} pages={pages} />
      <p className="border-t border-line pt-5 text-[13.5px] text-ink-3">Milaan checks the papers, not the building itself.{!!costs?.pages && !(costs.machine_seconds_per_page != null && costs.machine_seconds_per_page < 0.1) && ` ${costs.machine_seconds_per_page == null ? "All pages had been read before, so nothing was spent again." : `Reading took ${costs.machine_seconds_per_page.toFixed(1)} seconds of machine time a page${costs.cost_per_page ? `, about ${costs.currency} ${costs.cost_per_page < 0.01 ? costs.cost_per_page.toFixed(4) : costs.cost_per_page.toFixed(2)}` : ""}.`}`}</p>
    </div>
  );
}

/** A page of the pile under the number that is printed on it. Where two pages carry the same number, the place in the file tells them apart. */
function Sheet({ to, page, name, no, twice }: { to: string; page?: LivePage; name: string; no: string; twice?: boolean }) {
  const wide = page && page.width > page.height;
  const from = page && `${page.name}, page ${page.number}`;
  return <li><a href={to} aria-label={twice && from ? `${name}. ${from}` : name} title={from} className="group block"><span className={cn("block overflow-hidden rounded-[5px] bg-white shadow-paper transition-transform duration-300 ease-out-soft group-hover:-translate-y-1.5", wide ? "h-[78px] w-[104px]" : "h-[104px] w-[78px]")}><Thumb url={page?.image_url} width={240} className="h-full w-full" /></span>{no && <span className="num mt-1.5 block text-center text-[12.5px] text-ink-3 group-hover:text-ink">{no}{twice && page && <span className="block text-[11.5px]/[14px]">scan {page.number}</span>}</span>}</a></li>;
}

/** What a paper is, said by a person, for a paper that Milaan could not sort. Its own title often gives it away, and then that kind comes first. */
const HINT: [RegExp, PaperKind][] = [[/measure|\bm\.?\s?b\b|माप/i, "measurement_book"], [/agreement|schedule|tender|work order/i, "agreement"], [/test|cube|certificate/i, "test_report"], [/invoice/i, "invoice"], [/\bbill\b|देयक/i, "running_bill"]];
function SayKind({ project, paper, from }: { project: Project; paper: Paper; from: LivePage[] }) {
  const n = paper.page_ids.length, guess = HINT.find(([re]) => re.test(paper.title))?.[1], kinds = (project.pack === "freight" ? FREIGHT_KINDS : KINDS).filter((k) => k !== "other").sort((a, b) => Number(b === guess) - Number(a === guess)), files = [...new Set(from.map((g) => g.name))].map((name) => { const at = from.filter((g) => g.name === name).map((g) => g.number).sort((a, b) => a - b); return `${name}, ${at.length > 1 ? `pages ${at[0]} to ${at.at(-1)}` : `page ${at[0]}`}`; });
  return (
    <div className="mb-3 flex flex-col items-start gap-1.5"><p className="max-w-[320px] text-[13px]/[18px] [overflow-wrap:anywhere] text-ink-3">From {files.slice(0, 3).join("; ")}{files.length > 3 && ` and ${files.length - 3} more files`}</p>
      <DropdownMenu align="start" width={280} aria-label={`Which paper is ${paper.title}?`} items={kinds.map((k) => ({ label: PAPER[k], description: k === guess ? `Its title says so. ${PAPER_HELP[k]}` : PAPER_HELP[k], onSelect: () => setRightNow(project.id, paper.page_ids[0]!, { kind: k, whole_paper: n > 1 }, `Sorted as: ${PAPER[k].toLowerCase()}. The bill is checked again.`) }))} trigger={({ triggerProps }) => <Button {...triggerProps} size="sm">Say which paper this is{n > 1 && `, for all ${n} pages`}<CaretDown size={13} className="text-ink-3" /></Button>} /></div>
  );
}

/** Pages that count for nothing right now, each with its reason and a way back. */
function Beside({ project, pages }: { project: Project; pages: LivePage[] }) {
  const groups = ([["failed", "Could not be read", "Turn the page, or add a better photo of it. Until then nothing on this bill is approved by itself."], ["out", "Left out by a person", "These pages count for nothing. Put one back whenever you want."]] as const).map(([s, title, note]) => [title, note, pages.filter((g) => g.state === s)] as const).filter(([, , p]) => p.length);
  return <>{groups.map(([title, note, list]) => <section key={title} className="grid grid-cols-[230px_minmax(0,1fr)] gap-8 border-t narrow:grid-cols-1 narrow:gap-4 border-line py-6"><div><h2 className="text-[16px]/[22px] font-semibold tracking-[-0.01em]">{title}</h2><p className="mt-0.5 text-[14px]/[20px] text-ink-2">{note}</p></div>
    <ul className="flex flex-wrap gap-x-5 gap-y-5">{list.map((g) => <li key={g.id} className="w-[132px]"><span className={cn("block h-[104px] w-[78px] overflow-hidden rounded-[5px] bg-white shadow-paper", g.state === "out" && "opacity-50 grayscale")}><Thumb url={g.image_url} width={240} className="h-full w-full" /></span><span className="mt-1.5 flex items-start justify-between gap-1"><span className="text-[12.5px]/[17px] break-words text-ink-3">{g.name}, page {g.number}{g.problem && <span className="mt-0.5 block text-hold">{g.problem.replace(/ Add its file again.*$/, "")}</span>}</span>{!REPLAY && <PageMenu project={project.id} pack={project.pack} page={g} className="-mt-1.5" />}</span></li>)}</ul></section>)}</>;
}

/* ---------- reading, as it happens ---------- */

const DOING: Record<string, (d: number, t: number) => string> = { prepare: (d, t) => `Straightening ${count(t, "file")}, ${d} done`, read: (d, t) => `Read ${d} of ${t} pages`, solve: () => "Proving every figure by its sums", check: () => "Setting the papers against each other" };
function Live({ project, pages }: { project: Project; pages: LivePage[] }) {
  const { stage, done, total } = project.progress, at = STAGE.findIndex(([k]) => k === stage), box = useRef<HTMLDivElement>(null), now = pages.find((g) => g.state === "reading")?.id;
  const machine = useLoad(REPLAY ? null : "system", api.system).data, stuck = (stage === "read" || stage === "prepare") && !!machine && !machine.health.can_read && !now;
  useEffect(() => { if (REPLAY) return; const t = setInterval(() => refresh("system"), 8000); return () => clearInterval(t); }, []);
  // The page a model is looking at stays in sight.
  useEffect(() => { if (now) box.current?.querySelector(`[data-page="${now}"]`)?.scrollIntoView({ block: "nearest", behavior: "smooth" }); }, [now]);
  return (
    <div className="grid grid-cols-[250px_minmax(0,1fr)] gap-8 px-7 pb-10 narrow:flex narrow:flex-col narrow:gap-0 narrow:px-4">
      <div className="sticky top-6 self-start narrow:contents" role="status"><ThinkingOrb state={stage === "read" ? "searching" : "solving"} size={64} theme="auto" />
        <div className="mt-5 narrow:sticky narrow:top-0 narrow:z-10 narrow:-mx-4 narrow:mt-2 narrow:bg-panel narrow:px-4 narrow:py-3"><TextShimmer as="p" className="text-[17px]/[24px] font-semibold [--base-color:var(--ink-3)] [--base-gradient-color:var(--ink)]" duration={1.8}>{(DOING[stage] ?? (() => "Working"))(done, total)}</TextShimmer></div>
        <ol className="mt-5 flex flex-col gap-2.5 text-[14px] narrow:mt-2">{STAGE.slice(0, 4).map(([k, word], i) => <li key={k} aria-current={i === at ? "step" : undefined} className={cn("flex items-center gap-2.5", i === at ? "font-medium" : "text-ink-3")}><span className={cn("grid size-[18px] place-items-center rounded-full", i < at ? "bg-tie-line text-white" : i === at ? "bg-tie-soft" : "bg-hover")}>{i < at ? <Check size={11} weight="bold" /> : i === at ? <i className="size-1.5 rounded-full bg-tie-line" /> : null}</span>{word}</li>)}</ol>
        {stuck ? <p role="alert" className="mt-6 rounded-[12px] bg-wait-soft px-3.5 py-3 text-[13.5px]/[19px]"><b className="block font-semibold">The reader does not answer yet.</b>After a start or a change of its size it needs one to five minutes to load. Your papers are safe and wait in the queue. If it stays like this, the person who looks after this machine finds the reason under Settings, This machine.</p> : <p className="mt-6 text-[13.5px]/[19px] text-ink-3">{playsSaved() && "Patram read these sample pages before. Here its readings are played back, and the sums and the checks run live. "}{REPLAY ? "This is a recording, played faster than the real reading." : "You can leave this screen."}</p>}{REPLAY && <Button className="mt-4 self-start" onClick={() => __REPLAY__ && void import("../replay/server").then((m) => { m.finish(); go("p", project.id, "bill"); })}>Go to the result</Button>}</div>
      <div ref={box} className="relative narrow:mt-8"><ul className="grid grid-cols-[repeat(auto-fill,minmax(132px,1fr))] gap-5 narrow:grid-cols-[repeat(auto-fill,minmax(92px,1fr))] narrow:gap-4">{pages.map((g) => <LiveSheet key={g.id} g={g} />)}</ul>
        <ProgressiveBlur direction="bottom" className="pointer-events-none sticky bottom-0 -mt-14 h-14" blurIntensity={0.5} /></div>
    </div>
  );
}
function LiveSheet({ g }: { g: LivePage }) {
  const on = g.state === "reading", sheet = <div className="overflow-hidden rounded-[6px] bg-white" style={{ aspectRatio: "3 / 4" }}><Thumb url={g.image_url} className={cn("h-full w-full transition-[opacity,filter] duration-700", g.state === "waiting" && "opacity-35 grayscale")} /></div>;
  return (
    <motion.li layout data-page={g.id} data-state-of={g.state} className="relative narrow:scroll-mt-16" aria-label={`${g.name}, page ${g.number}, ${g.state}`}>
      <BorderBeam active={on} size="md" colorVariant="forest" theme="light" borderRadius={6} strength={on ? 1 : 0} className={cn("rounded-[6px] transition-transform duration-500 ease-out-soft", on ? "scale-[1.04] shadow-float" : "shadow-paper")}>{sheet}</BorderBeam>
      <AnimatePresence>{["read", "failed", "aside"].includes(g.state) && <motion.span initial={{ scale: 0 }} animate={{ scale: 1 }} transition={{ type: "spring", stiffness: 500, damping: 24 }} className={cn("absolute -right-1.5 -bottom-1.5 grid size-[22px] place-items-center rounded-full text-white ring-2 ring-panel", g.state === "read" ? "bg-tie-line" : g.state === "aside" ? "bg-ink-3" : "bg-hold-line")}>{g.state === "read" ? <Check size={12} weight="bold" /> : <b aria-hidden="true">!</b>}</motion.span>}</AnimatePresence>
    </motion.li>
  );
}

/* ---------- adding papers ---------- */

function First({ project, drop }: { project: Project; drop: ReturnType<typeof useDrop> }) {
  return (
    <section aria-label="Add papers" className="grid min-h-full place-items-center px-7 py-10 narrow:px-4 narrow:py-4">
      <div className={cn("flex w-full max-w-[760px] flex-col items-center rounded-[22px] px-10 py-14 text-center narrow:px-4 narrow:py-8 transition-colors duration-300", drop.over ? "bg-tie-soft" : "bg-sunk")}>
        <Pile project={project} over={drop.over} />
        <div className="mt-6 flex items-center gap-4 narrow:flex-col narrow:gap-2"><Button variant="primary" size="lg" disabled={drop.busy} onClick={drop.choose}>{drop.busy ? "Adding" : "Choose files"}</Button><label className="flex items-center gap-2 text-[14px] text-ink-2 touch:min-h-11"><input type="checkbox" className="size-4 touch:size-5 accent-[var(--tie)]" checked={drop.urgent} onChange={(e) => drop.setUrgent(e.target.checked)} />Read these first</label></div>
        {drop.error && <p className="mt-4 font-medium text-hold" role="alert">{drop.error}</p>}
      </div>
    </section>
  );
}

/** The kinds of paper a file wants, as blank sheets. They spread when files are held over the screen (an idea seen in Aceternity, written anew here). */
function Pile({ project, over }: { project: Project; over: boolean }) {
  const kinds = PILE[project.pack] ?? PILE.construction!, mid = (kinds.length - 1) / 2;
  return (
    <div className="flex flex-col items-center"><div className="relative h-[176px] w-[560px] narrow:-my-5 narrow:w-full narrow:scale-[0.7]" aria-hidden="true">{kinds.map((k, i) => (
      <motion.div key={k} className="absolute top-3 left-1/2 -ml-[56px] flex h-[148px] w-[112px] flex-col justify-between rounded-[6px] bg-white p-3 text-left text-[12.5px]/[16px] font-medium text-[#333] shadow-paper" initial={false} animate={over ? { x: (i - mid) * 108, rotate: (i - mid) * 2, y: -4 } : { x: (i - mid) * 74, rotate: (i - mid) * 5, y: Math.abs(i - mid) * 7 }} transition={{ type: "spring", stiffness: 300, damping: 22 }} style={{ zIndex: i }}>
        <span className="flex flex-col gap-[7px] pt-1">{Array.from({ length: 6 }, (_, n) => <i key={n} className="block h-px bg-black/12" style={{ width: `${96 - ((n * 23 + i * 11) % 40)}%` }} />)}</span>{PAPER[k]}</motion.div>))}</div>
      <h1 className="title mt-4">{over ? "Let go to add them" : finger() ? "Add the whole pile here" : "Drop the whole pile here"}</h1><p className="mt-1.5 text-[15px] text-ink-2">Scans, photos or PDFs, in any order. Milaan sorts them and reads them.</p></div>
  );
}

/** Papers can be dropped anywhere on this screen. */
function useDrop(project: Project) {
  const pick = useRef<HTMLInputElement>(null), [over, setOver] = useState(false), [urgent, setUrgent] = useState(false), [busy, setBusy] = useState(false), [error, setError] = useState("");
  const add = async (files: File[]) => {
    if (!files.length || busy) return;
    setBusy(true); setError("");
    try { const r = await api.upload(project.id, files, urgent); say(`${count(r.pages, "page")} added`); refresh(`project:${project.id}`, `pages:${project.id}`, "projects"); } catch (e) { setError((e as Error).message); }
    setBusy(false);
    if (pick.current) pick.current.value = "";
  };
  const latest = useRef(add);
  latest.current = add;
  useEffect(() => {
    let depth = 0;
    const has = (e: Event) => (e as unknown as DragEvent).dataTransfer?.types.includes("Files");
    const enter = (e: Event) => { if (has(e)) { depth++; setOver(true); } }, leave = (e: Event) => { if (has(e) && --depth <= 0) { depth = 0; setOver(false); } }, hold = (e: Event) => { if (has(e)) e.preventDefault(); };
    const drop = (e: Event) => { if (!has(e)) return; e.preventDefault(); depth = 0; setOver(false); void latest.current([...(e as unknown as DragEvent).dataTransfer.files]); };
    const all: [string, (e: Event) => void][] = [["dragenter", enter], ["dragleave", leave], ["dragover", hold], ["drop", drop]];
    all.forEach(([n, f]) => addEventListener(n, f));
    return () => all.forEach(([n, f]) => removeEventListener(n, f));
  }, []);
  const input: ReactNode = <input ref={pick} type="file" multiple hidden accept=".pdf,image/*" onChange={(e) => void add([...(e.target.files ?? [])])} data-testid="files" />;
  return { over, urgent, setUrgent, busy, error, input, choose: () => pick.current?.click() };
}
