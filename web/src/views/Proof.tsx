import { useEffect, useMemo, useRef, useState, type ReactNode, type RefObject } from "react";
import { AnimatePresence, motion } from "motion/react";
import type { BillLine, Check, Figure, Project, Result, Row } from "../types";
import { cn } from "../kit/cn";
import { ResizableHandle, ResizablePanel, ResizablePanelGroup } from "../kit/affectui/resizable";
import { api, getPeople, REPLAY, setPerson, signedIn, type ApiError, type LineProof, type Session } from "../lib/api";
import { amount, cmp, count, qty, rs } from "../lib/format";
import { go, href } from "../lib/router";
import { peek, refresh, useLoad } from "../lib/store";
import { clash, DECISION, fieldName, PROOF, SLIP, unit, why } from "../lib/words";
import { Avatar } from "../ui/Avatar";
import { Button, Empty, Failed, Glyph, IconButton, Key, Loading, Problem, ResultMark, say, StateMark, useKeys, useNarrow } from "../ui/bits";
import { asksMoney, freight, keptBack, lineName, lineTag, nameOf, pageShort, pageTitle, reading, resultOf, rowBox, unitWords } from "../ui/file";
import { WhichItem } from "../ui/WhichItem";
import { ArrowLeft, ArrowRight, CaretDown, CaretUp, LockSimple } from "../ui/icons";
import { Notes } from "../ui/Notes";
import { Tally } from "../ui/Tally";
import { Thread } from "../ui/Thread";
import { Viewer, type Mark, type Tone } from "../ui/Viewer";
import { difference, ORDER } from "./BillView";

const quiet = (c: Check) => c.result === "pass";
/** How far down the page a thread runs under a figure: in a ruled list near the line before the next row, in a handwritten book right under the figure. */
const under = (f: Figure, rows: Row[]): number => {
  const row = rows.find((r) => Object.values(r.figures).some((g) => f.id.startsWith(g.id))), at = row && rowBox(row), b = f.box!, y = Math.max(b.y1, at?.y1 ?? 0);
  if (row?.kind !== "bill_line" && row?.kind !== "rate_line") return y;
  const next = Math.min(...rows.flatMap((r) => (r !== row && r.page_id === b.page_id ? rowBox(r) ?? [] : [])).filter((x) => x.y0 > y && x.x0 < (at ?? b).x1 && x.x1 > (at ?? b).x0).map((x) => x.y0));
  return y + (Number.isFinite(next) ? Math.min((next - y) / 4, 2.5 * (b.y1 - b.y0)) : (b.y1 - b.y0) / 2);
};

let stepped = 0;      // which way somebody just stepped from line to line: 1 on, -1 back

export function Proof({ project, lineId, checkId, person, onPerson }: { project: Project; lineId: string; checkId?: string; person: Session; onPerson: () => void }) {
  const whole = lineId === "whole", room = useRef<HTMLDivElement>(null), draft = useRef<Draft>({ asking: null, reason: "" }), narrow = useNarrow(), [front, setFront] = useState<string>();
  const bill = useLoad(`bill:${project.id}`, () => api.bill(project.id));
  const proof = useLoad<LineProof>(whole ? (bill.data ? `line:whole:${checkId}` : null) : `line:${lineId}`, async () => (whole ? api.check(checkId!) : api.line(lineId)));
  const data = proof.data, ids = data ? Object.keys(data.pages).sort().join() : "";
  const rows = useLoad<Row[]>(ids ? `rows:${ids}` : null, async () => (await Promise.all(ids.split(",").map((id) => api.page(id)))).flatMap((p) => p.rows));
  // How many papers a check ties together. Two pages of one book are one paper.
  const reach = (c: Check) => { const on = [...new Set(c.figures.flatMap((id) => data?.figures[id]?.box?.page_id ?? []))]; return new Set(on.map((id) => project.papers.findIndex((p) => p.page_ids.includes(id)))).size * 100 + on.length; };
  const checks = useMemo(() => [...(data?.checks ?? [])].sort((a, b) => ORDER.indexOf(a.result) - ORDER.indexOf(b.result) || cmp(b.rupees, a.rupees) || reach(b) - reach(a)), [data]);
  const [picked, setPicked] = useState<string | null>(null), [figure, setFigure] = useState<string | null>(null), [agreed, setAgreed] = useState(false);
  // A line that can be paid opens on the check that ties the most papers together, not on a side remark.
  const fine = data?.line && (data.line.result === "pass" || data.line.result === "note");
  const check = checks.find((c) => c.id === picked) ?? (fine ? [...checks].sort((a, b) => reach(b) - reach(a))[0] : checks[0]);
  const units = clash(check), stories = useLoad(units && REPLAY && ids ? `reading:${ids}` : null, () => Promise.all(ids.split(",").map((id) => api.reading(id))));
  const choose = (id: string) => { setPicked(id); setFigure(null); setFront(undefined); };
  // A number picked in the comparison brings its own paper to the front.
  const pick = (id: string | null) => { setFigure(id); if (id) setFront(undefined); };

  const lines = bill.data?.lines ?? [], at = lines.findIndex((l) => l.id === lineId);
  const jump = (by: number) => { const l = lines[at + by]; if (l) go("p", project.id, "bill", l.id); }, steps = useRef<HTMLSpanElement>(null);
  useEffect(() => { if (!stepped || !steps.current) return; const [back1, on] = steps.current.querySelectorAll("button"), [want, other] = stepped > 0 ? [on, back1] : [back1, on]; stepped = 0; if (document.activeElement && document.activeElement !== document.body) return; (want?.disabled ? other : want)?.focus({ preventScroll: true }); }, [at, !!data]);      // a new line is a new screen: whoever steps with the keyboard stays on the same button, unless they are already somewhere else
  const back = () => { if (figure) return setFigure(null); go("p", project.id, "bill"); };
  useEffect(() => { if (!whole) sessionStorage.setItem("milaan.line", lineId); }, [lineId, whole]);
  const near = (by: number) => (e: KeyboardEvent) => { const i = checks.findIndex((c) => c.id === check?.id), to = checks[i + by]; if (to) { e.preventDefault(); if (quiet(to)) setAgreed(true); choose(to.id); } };
  useKeys({ Escape: back, "[": () => jump(-1), "]": () => jump(1), j: near(1), k: near(-1) });

  if (proof.error && !data) return <Failed load={proof} what="The proof" />;
  if (!data) return <Loading what="proof" rows={9} />;
  if (!check) return <Empty title="No check was run on this line"><Button href={href("p", project.id, "bill")}>Back to the bill</Button></Empty>;

  const used = check.figures.flatMap((id) => (data.figures[id] ? [data.figures[id]] : []));
  const slips = (check.result === "cannot_check" || quiet(check) ? [] : rows.data ?? []).filter((r) => r.slip !== "none" && Object.values(r.figures).every((f) => f.state === "accept") && Object.values(r.figures).some((f) => check.figures.includes(f.id)));
  const named = [...new Set(used.flatMap((f) => (f.box ? [f.box.page_id] : [])))].filter((id) => data.pages[id]);
  // Pages with a wrong row come first, then the order the check gives.
  const pageIds = [...named].sort((a, b) => Number(slips.some((r) => r.page_id === b)) - Number(slips.some((r) => r.page_id === a)));
  const chosen = figure ? data.figures[figure]?.box?.page_id : undefined;
  const shown = chosen && !pageIds.slice(0, 2).includes(chosen) ? [pageIds[0]!, chosen] : pageIds.slice(0, 2);
  // Where the paper itself has a wrong row, its figures lead and the rest stay in the background.
  const wrong = new Set(slips.flatMap((r) => Object.values(r.figures).map((f) => f.id)));
  const tone = (f: Figure): Tone => (f.state !== "accept" ? "open" : check.result === "hold" ? (wrong.size && used.length > 2 && !wrong.has(f.id) ? "plain" : "bad") : check.result === "pass" ? "good" : "plain");
  const mark = (f: Figure): Mark => ({ id: f.id, box: f.box!, tone: tone(f), label: `${fieldName(f.field)}: ${reading(f) ?? "not clear yet"}` });
  const words = units && (stories.loading ? [] : unitWords(used, rows.data ?? [], stories.data));
  const rung = words ? [...words, ...used.filter((f) => f.id === figure)] : used;
  const missing = check.result === "cannot_check", { line } = data, tied = words ? words.map((f) => f.id) : wrong.size && !slips.some((r) => r.slip === "copied_wrong") ? used.filter((f) => wrong.has(f.id)).map((f) => f.id) : used.map((f) => f.id);

  const detail = (
    <section className="px-5 pb-5 narrow:px-4" aria-label={`Proof: ${check.title}`} data-testid="proof-detail">
      <div data-knot={used.length ? "" : undefined}><Tally check={check} figures={words?.length ? words : used} pages={data.pages} rows={rows.data ?? []} project={project} pick={pick} active={figure} /></div>
      <ol className="mt-4 flex flex-col gap-1.5 text-[14.5px]/[21px]">{check.steps.map((s, i) => <li key={i} className={i === check.steps.length - 1 && check.steps.length > 1 ? "font-medium" : "text-ink-2"}>{s}</li>)}</ol>
      {slips.map((r) => <div className="mt-4 rounded-[10px] bg-hold-soft px-4 py-3" key={r.id}><h2 className="font-semibold text-hold">{SLIP[r.slip]} on the paper</h2><p>{r.slip_text}</p><p className="mt-1 text-[13.5px] text-ink-2">Milaan shows the mistake. It never changes what is written.</p></div>)}
      {!!used.length && <details className="group mt-4" open={!!figure || undefined}><summary className="-mx-2 inline-flex list-none items-center gap-1.5 rounded-lg px-2 py-1 text-[13.5px] font-medium text-ink-2 hover:bg-hover hover:text-ink touch:min-h-11">How Milaan knows each number<CaretDown size={13} className="transition-transform group-open:rotate-180" /></summary><table className="mt-1.5 w-full border-separate border-spacing-0 text-[13.5px]/[19px]"><caption className="sr-only">How Milaan knows each number</caption><tbody>{used.map((f) => (
        <tr key={f.id} data-on={f.id === figure} className={cn("relative", f.id === figure ? "bg-hover" : "hover:bg-hover")}>
          <th scope="row" className="border-t border-line py-2 pr-3 text-left align-top font-medium"><button type="button" className="cover text-left" onClick={() => pick(f.id === figure ? null : f.id)}>{fieldName(f.field)}</button><small className="block text-[12.5px] font-normal text-ink-3">{pageShort(project, f.box ? data.pages[f.box.page_id] : undefined)}</small></th>
          <td className="num border-t border-line py-2 pr-4 text-right align-top font-semibold">{reading(f) ?? "not clear yet"}</td>
          <td className="border-t border-line py-2 align-top text-ink-2">{f.state === "accept" ? <><b className="font-medium text-ink">{f.proofs[0] ? PROOF[f.proofs[0].kind] : "Accepted"}.</b> {f.proofs.map((p) => p.text).join(". ")}</> : <><StateMark state={f.state} /> {f.blocker}</>}</td>
        </tr>
      ))}</tbody></table></details>}
      {check.result === "ask" && <Button variant="primary" className="mt-5" href={href("p", project.id, "questions")}>Read the unclear number<ArrowRight size={15} weight="bold" /></Button>}
    </section>
  );
  const item = (c: Check) => { const on = c.id === check.id; return (
    <div key={c.id} className={cn("transition-colors", on && "bg-panel")}>
      <button type="button" aria-expanded={on} onClick={() => choose(c.id)} className={cn("flex w-full items-start gap-2.5 px-5 py-3 text-left text-[14.5px]/[21px] narrow:px-4", on ? "font-semibold" : "text-ink-2 hover:bg-hover hover:text-ink")}><span className="grid h-[21px] place-items-center"><ResultMark result={c.result} word={false} check /></span><span>{c.title}</span><span className="num ml-auto pl-3">{cmp(c.rupees, "0") ? amount(c.rupees) : ""}</span></button>
      <AnimatePresence initial={false}>{on && <motion.div key="d" initial={{ height: 0, opacity: 0 }} animate={{ height: "auto", opacity: 1 }} exit={{ height: 0, opacity: 0 }} transition={{ type: "spring", bounce: 0, duration: 0.4 }} className="overflow-hidden">{detail}</motion.div>}</AnimatePresence>
    </div>); };
  const loud = checks.filter((c) => !quiet(c) || whole), calm = whole ? [] : checks.filter(quiet), openCalm = agreed || quiet(check);
  const text = shown.length < 2 ? 34 : innerWidth < 1000 ? 38 : 32, share = (100 - text) / Math.max(1, shown.length);
  const settled = !!rows.data || !!rows.error;      // until the rows are here, the papers can still change places
  const paper = (id: string, head?: ReactNode) => {
    const page = data.pages[id]!, here = used.filter((f) => f.box?.page_id === id), bands = (rows.data ?? []).filter((r) => r.page_id === id && here.some((f) => Object.values(r.figures).some((g) => g.id === f.id))).flatMap((r) => rowBox(r) ?? []);
    return <Viewer page={page} head={head} title={pageTitle(project, page)} marks={rung.filter((f) => f.box?.page_id === id).map(mark)} rows={bands} around={words && !narrow ? bands : undefined} lead={[...wrong]} active={figure} onPick={setFigure} />;
  };
  const mine = line && project.papers.flatMap((p) => p.rows).find((r) => r.id === line.id), human = line?.waits_for === "person";
  const none = <div className="h-full bg-desk narrow:overflow-auto"><Empty missing title={missing ? check.title : "This check has no page to show"}>{missing && (human && mine ? <><p>Every paper that is needed may be here. A person has to look at the line of the bill first.</p><Button href={href("p", project.id, "page", mine.page_id)}>Open the page of the bill</Button></> : <><p>Add the paper, and Milaan runs this check again.</p><Button href={href("p", project.id, "file")}>Add papers</Button></>)}</Empty></div>;
  const summary = (part?: "head" | "rest") => line && <Summary line={line} project={project} part={part} units={clash(checks.find((c) => c.result === "hold" && clash(c)))} />;
  const notes = line && !REPLAY && <details className="group shrink-0 border-t border-line"><summary className="flex h-10 list-none items-center gap-1.5 px-5 text-[14px] font-medium text-ink-2 hover:text-ink touch:h-11 narrow:px-4">Notes<CaretDown size={13} className="transition-transform group-open:rotate-180" /></summary><Notes project={project.id} line={line.id} title="Notes on this line" className="max-h-[34vh] overflow-auto px-5 pb-4 narrow:max-h-none narrow:px-4 [&>h2]:sr-only" /></details>;
  const side = (
    <div className="flex h-full min-w-0 flex-col">
      <div className="min-h-0 flex-1 overflow-auto">
        <div className="flex h-11 items-center justify-between pr-2 pl-3 narrow:pr-1 narrow:pl-2"><a href={href("p", project.id, "bill")} className="flex h-8 items-center gap-2 rounded-lg px-2 text-[13.5px] font-medium text-ink-2 hover:bg-hover hover:text-ink touch:h-11"><ArrowLeft size={16} />Result</a>
          {!whole && at >= 0 && <span ref={steps} className="flex items-center text-[13.5px] text-ink-3"><span className="num mr-1">{at + 1} of {lines.length}</span><IconButton label="Line before" shortcut="[" disabled={at === 0} onClick={() => { stepped = -1; jump(-1); }}><CaretUp size={16} /></IconButton><IconButton label="Next line" shortcut="]" disabled={at === lines.length - 1} onClick={() => { stepped = 1; jump(1); }}><CaretDown size={16} /></IconButton></span>}</div>
        {line ? <>{summary(narrow ? "head" : undefined)}{!REPLAY && mine && (line.link || mine.said_item) && <WhichItem key={`${line.id}${mine.said_item ?? ""}`} project={project} row={mine} hint={line.link_hint} className="mx-5 mb-6 rounded-[14px] bg-hover px-4 pt-3.5 pb-1 narrow:mx-4" />}</> : <h1 className="title px-5 pt-2 pb-5 narrow:px-4">The bill as a whole</h1>}
        <h2 className="px-5 pb-2 text-[13px] font-medium text-ink-3 narrow:px-4">What Milaan compared</h2>
        <div data-tour="checks" className="divide-y divide-line border-y border-line bg-sunk">{loud.map(item)}
          {!!calm.length && <button type="button" aria-expanded={openCalm} onClick={() => setAgreed(!openCalm)} className="flex w-full items-center gap-2.5 px-5 py-3 text-left text-[14.5px] text-ink-2 hover:bg-hover hover:text-ink narrow:px-4"><Glyph result="pass" />{count(calm.length, "check")} {calm.length === 1 ? "agrees" : "agree"}<CaretDown size={15} className={cn("ml-auto transition-transform", openCalm && "rotate-180")} /></button>}
          {openCalm && calm.map(item)}</div>
        {pageIds.length > 2 && <div className="flex flex-wrap items-center gap-2 px-5 py-4 text-[13.5px] text-ink-3 narrow:px-4">Also used{pageIds.filter((id) => !shown.includes(id)).map((id) => <Button key={id} size="sm" onClick={() => pick(used.find((f) => f.box?.page_id === id)!.id)}>{pageShort(project, data.pages[id])}</Button>)}</div>}
        {narrow && <>{summary("rest")}{notes}</>}
      </div>
      {!narrow && notes}
      {line && <Decide line={line} project={project} person={person} onPerson={onPerson} draft={draft} />}
    </div>
  );
  // On a phone the paper stands above the comparison, one at a time.
  if (narrow) {
    const id = front && shown.includes(front) ? front : chosen ?? shown[0];
    return (
      <div className="proof absolute inset-0 flex flex-col">
        <div className="h-[44%] shrink-0 border-b border-line">{!id ? none : paper(id, shown.length < 2 ? undefined : <div role="group" aria-label="Which paper to look at" className="flex min-w-0 flex-1 gap-1 py-1">{shown.map((x) => <button key={x} type="button" disabled={!settled} aria-pressed={x === id} onClick={() => { setFigure(null); setFront(x); }} className={cn("min-h-11 min-w-0 flex-1 rounded-[10px] px-2.5 text-left text-[14px]/[18px] font-medium transition-colors", x === id ? "bg-panel text-ink shadow-card" : "text-ink-2")}>{pageTitle(project, data.pages[x]!).replace(/ (\S+)$/, "\u00a0$1")}</button>)}</div>)}</div>
        <div className="relative min-h-0 flex-1 overflow-hidden">{side}</div>
      </div>);
  }

  return (
    <div ref={room} className="proof absolute inset-0 border-t border-line">
      <ResizablePanelGroup key={shown.length} className="h-full">
        {shown.flatMap((id, n) => [<ResizablePanel key={id} defaultSize={share} minSize={18}>{paper(id)}</ResizablePanel>, <ResizableHandle key={`${id}-h`} aria-label={n === shown.length - 1 ? "Width of the proof" : "Width of the pages"} />])}
        {!shown.length && [<ResizablePanel key="none" defaultSize={66} minSize={18}>{none}</ResizablePanel>, <ResizableHandle key="h" aria-label="Width of the proof" />]}
        <ResizablePanel defaultSize={text} minSize={27}>{side}</ResizablePanel>
      </ResizablePanelGroup>
      <Thread room={room} result={check.result} ids={tied} lead={figure && tied.includes(figure) ? figure : words ? null : figure} under={Object.fromEntries(rung.flatMap((f) => (f.box ? [[f.id, under(f, rows.data ?? [])]] : [])))} />
    </div>
  );
}

const VERDICT: Record<Result, [string, (l: BillLine) => string]> = {
  hold: ["bg-hold-soft", (l) => `Hold back Rs ${amount(difference(l))}`], pass: ["bg-tie-soft", (l) => (cmp(l.claimed_amount ?? "0", "0") ? `The papers back Rs ${amount(l.claimed_amount)}` : "Nothing is asked for this")], note: ["bg-tie-soft", (l) => `The papers back Rs ${amount(l.claimed_amount)}`],
  ask: ["bg-wait-soft", (l) => (l.claimed_amount === null ? "The amount of this line is not clear yet" : `Rs ${amount(l.claimed_amount)} waits for a person`)], cannot_check: ["bg-hover", (l) => (l.claimed_amount === null ? "This line could not be checked" : `Rs ${amount(l.claimed_amount)} waits for a missing page`)],
};
/** What an engineer decided stands above what the papers say. */
const verdict = (l: BillLine): [string, string, Result | "kept" | null] => { const r = resultOf(l), [tone, text] = asksMoney(l) ? VERDICT[r] : ["bg-hover", () => "The bill asks no money for this"]; return l.decision === "accepted_with_reason" ? ["bg-hover", `Rs ${amount(l.claimed_amount)} approved by an engineer`, null] : keptBack(l) ? ["bg-hover", l.claimed_amount === null ? "Held by an engineer" : `Rs ${amount(l.claimed_amount)} held by an engineer`, "kept"] : [tone, text(l), asksMoney(l) ? r : null]; };
/** The answer for this line first, then who says what. City texts run to half a page, so the full one opens on request. */
function Summary({ line, project, units, part }: { line: BillLine; project: Project; units: [string, string] | null; /** On a phone the comparison stands between the answer and the rest. */ part?: "head" | "rest" }) {
  const f = freight(project), [all, setAll] = useState(false), off = (a: string | null, b: string | null) => a !== null && b !== null && cmp(a, b) !== 0, open = line.measured_qty === null || line.result === "ask", lost = line.measured_qty === null && line.result === "cannot_check", n = "num py-2 pl-4 text-right", [tone, answer, glyph] = verdict(line), unclear = <span className="text-wait">not clear yet</span>;
  return (
    <div className={cn("px-5 pt-1 pb-6 narrow:px-4", part === "head" && "pb-5", part === "rest" && "pt-5")}>
      {part !== "rest" && <h1 className="text-[19px]/[25px] font-semibold tracking-[-0.018em]">{lineName(project, line)}</h1>}
      {part !== "head" && <><p className={cn("mt-1 text-[13.5px]/[19px] text-ink-3", !all && "line-clamp-2")}>{line.description ? `${lineTag(project, line)}. ${line.description}` : line.item_no ? `${lineTag(project, line)}. No words were read on this line.` : "No words were read on this line."}</p>{line.description.length > 110 && <button type="button" className="mt-0.5 text-[13.5px] font-medium text-ink-2 underline decoration-line-2 underline-offset-3 hover:text-ink touch:min-h-11" aria-expanded={all} onClick={() => setAll(!all)}>{all ? "Show less" : "Show the full text"}</button>}</>}
      {part !== "rest" && <div data-tour="verdict" className={cn("mt-4 rounded-[14px] px-4 py-3.5", tone)}><p className="flex items-center gap-2 text-[17px]/[24px] font-semibold tracking-[-0.014em]">{glyph && <Glyph result={glyph} size={19} />}{answer}</p><p className="mt-1 text-[14px]/[20px] text-ink-2">{units ? `The agreed price is per ${units[0]}. The bill uses it per ${units[1]}.` : line.result === "note" ? `The papers agree. A remark: ${why(line.reason)}.` : keptBack(line) ? `No paper contradicts it. Still open: ${why(line.reason)}.` : line.reason && `${why(line.reason)}.`}</p></div>}
      {part !== "head" && <table className="against mt-4 w-full text-[14px]"><thead className="text-[13px] text-ink-3"><tr><th className="text-left font-medium">Who says what</th><th className="pl-4 text-right font-medium">{line.unit === "tonne" ? "Weight" : "Quantity"}{line.unit && <>, <span className="whitespace-nowrap">{unit(line.unit)}</span></>}</th><th className="pl-4 text-right font-medium">Price, Rs</th></tr></thead><tbody>
        <tr><th scope="row" className="border-t border-line text-left font-normal text-ink-2">The bill</th><td className={cn(n, "border-t border-line")}>{qty(line.claimed_qty)}</td><td className={cn(n, "border-t border-line")}>{amount(line.claimed_rate)}{units && <span className="block text-[12.5px] font-semibold whitespace-normal text-hold min-[1360px]:whitespace-nowrap">per {units[1]}</span>}</td></tr>
        <tr><th scope="row" className="border-t border-line text-left font-normal text-ink-2">{f ? "The lorry receipt" : "The measurement book"}</th><td className={cn(n, "border-t border-line", !open && off(line.claimed_qty, line.measured_qty) && "font-semibold text-hold")}>{lost ? <span className="text-ink-3">none found</span> : open ? unclear : qty(line.measured_qty)}</td><td className={cn(n, "border-t border-line")} /></tr>
        <tr><th scope="row" className="border-t border-line text-left font-normal text-ink-2">{f ? "The contract" : "The agreement"}</th><td className={cn(n, "border-t border-line")} /><td className={cn(n, "border-t border-line", off(line.claimed_rate, line.agreed_rate) && "font-semibold text-hold")}>{amount(line.agreed_rate)}{units && <span className="block text-[12.5px] font-semibold whitespace-normal text-hold min-[1360px]:whitespace-nowrap">per {units[0]}</span>}</td></tr>
      </tbody></table>}
    </div>
  );
}

/** What an engineer is writing. It stays when a turned phone draws the screen anew. */
interface Draft { asking: "held" | "accepted_with_reason" | null; reason: string }
/** Set when somebody becomes the engineer on this screen: it is drawn anew then, and the cursor goes to the decision. */
let acting = false;
function Decide({ line, project, person, onPerson, draft }: { line: BillLine; project: Project; person: Session; onPerson: () => void; draft: RefObject<Draft> }) {
  const [asking, setAsking] = useState(draft.current.asking), [reason, setReason] = useState(draft.current.reason), [error, setError] = useState(""), [busy, setBusy] = useState(false), [again, setAgain] = useState(false);
  const box = useRef<HTMLTextAreaElement>(null), section = useRef<HTMLElement>(null), engineer = person.role === "engineer", clean = line.result === "pass" || line.result === "note", open = engineer && (!line.decision || again) && asksMoney(line), d = difference(line);
  const all = () => refresh(`bill:${project.id}`, `project:${project.id}`, "line:", "projects", `record:${project.id}`, `note:${project.id}`);
  const save = async (decision: "paid" | "held" | "accepted_with_reason", why = "") => {
    if (decision === "accepted_with_reason" && !why.trim()) { setError("Write a reason. It goes into the record with your name."); box.current?.focus(); return; }
    setBusy(true); setError("");
    try { await api.decide(line.id, decision, why.trim(), line.version); say(`${lineTag(project, line)} ${DECISION[decision]!.toLowerCase()}`); setAsking(null); setReason(""); setAgain(false); all(); } catch (e) { setError((e as Error).message); if ((e as ApiError).code === "line_changed") all(); }
    setBusy(false);
  };
  const ask = (x: "held" | "accepted_with_reason") => { setAsking(x); setError(""); };
  useKeys(open && !asking ? { p: () => { if (clean) void save("paid"); }, h: (e) => { e.preventDefault(); if (clean) ask("held"); else void save("held"); }, a: (e) => { if (!clean) { e.preventDefault(); ask("accepted_with_reason"); } } } : {});
  useEffect(() => { draft.current = { asking, reason }; }, [asking, reason]);
  useEffect(() => { if (asking) box.current?.focus(); }, [asking]);
  useEffect(() => { if (acting && engineer) { acting = false; section.current?.focus(); } }, [engineer]);
  const waiting = peek<unknown[]>(`questions:${project.id}`)?.length, chief = getPeople().find((p) => p.role === "engineer");
  return (
    <motion.section ref={section} tabIndex={-1} layout="size" className="decide shrink-0 border-t border-line bg-panel px-5 py-4 -outline-offset-2 narrow:px-4 narrow:py-2.5" aria-label="Decision">
      {line.decision && !again ? <div className="flex items-center gap-3"><Avatar name={nameOf(line.decided_by ?? "")} size={26} /><p className="max-h-[24vh] min-w-0 overflow-auto [overflow-wrap:anywhere]"><b className="font-semibold">{DECISION[line.decision] ?? line.decision}</b> by {nameOf(line.decided_by ?? "")}{line.decision_reason && <>. Reason: {line.decision_reason}</>}</p>{engineer && <Button className="ml-auto" onClick={() => setAgain(true)}>Change</Button>}</div>
        : !asksMoney(line) ? <p className="text-[14.5px]/[21px] text-ink-2">The bill asks no money for this line, so there is nothing to decide.</p>
        : !engineer ? <><p className="flex items-start gap-2.5 text-ink-2"><LockSimple size={16} className="mt-1 shrink-0" /><span className="min-w-0">Only an engineer can decide about the money.{line.result === "ask" && waiting ? " You can read the unclear number." : ""}</span></p>{chief && !signedIn() && <Button variant="primary" size="lg" className="mt-3 narrow:mt-2" onClick={() => { acting = true; setPerson(chief.login); onPerson(); say(`You are working as ${chief.name} now`); }}>Act as the engineer</Button>}</>
        : asking ? (
          <form className="flex flex-col gap-2.5" onSubmit={(e) => { e.preventDefault(); void save(asking, reason); }} onKeyDown={(e) => { if (e.key === "Escape") { e.stopPropagation(); setAsking(null); setError(""); } }}>
            <label htmlFor="reason" className="font-medium">{asking === "held" ? "Why hold a line that agrees? You may leave this empty." : line.claimed_amount === null ? "Why should this line be paid?" : `Why should the full ${rs(line.claimed_amount)} be paid?`}</label>
            <textarea id="reason" ref={box} rows={2} className="field h-auto resize-none py-2" value={reason} onChange={(e) => { setReason(e.target.value); setError(""); }} aria-invalid={!!error} aria-describedby="reason-error" />
            <div className="flex gap-2.5"><Button variant="primary" type="submit" disabled={busy}>{asking === "held" ? "Hold it" : "Approve with this reason"}</Button><Button onClick={() => setAsking(null)}>Cancel</Button></div>
          </form>
        ) : <div className="flex flex-wrap gap-2.5">{clean ? <><Button variant="primary" size="lg" disabled={busy} onClick={() => void save("paid")}>Approve {rs(line.claimed_amount)}<Key on>P</Key></Button><Button size="lg" onClick={() => ask("held")}>Hold<Key>H</Key></Button></>
          : <><Button variant="danger" size="lg" disabled={busy} onClick={() => void save("held")}>{line.result === "hold" && d ? `Hold ${rs(d)}` : "Hold for now"}<Key on>H</Key></Button><Button size="lg" onClick={() => ask("accepted_with_reason")}>Approve it anyway<Key>A</Key></Button></>}</div>}
      {error && <div className="mt-2"><Problem id="reason-error">{error}</Problem></div>}
    </motion.section>
  );
}
