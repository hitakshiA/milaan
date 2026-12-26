import { useState } from "react";
import type { Figure, Project, Row } from "../types";
import { cn } from "../kit/cn";
import { ResizableHandle, ResizablePanel, ResizablePanelGroup } from "../kit/affectui/resizable";
import { SegmentedControl } from "../kit/affectui/segmented-control";
import { ImageComparison, ImageComparisonImage, ImageComparisonSlider } from "../kit/motion-primitives/image-comparison";
import { api, REPLAY } from "../lib/api";
import { go, href } from "../lib/router";
import { refresh, useLoad, usePicture } from "../lib/store";
import { count } from "../lib/format";
import { fieldName, SLIP } from "../lib/words";
import { Button, Empty, Failed, IconButton, Loading, say, tap, useKeys, useNarrow } from "../ui/bits";
import { Missing } from "../ui/Missing";
import { WhichItem } from "../ui/WhichItem";
import { itemWord, pageTitle, paperOf, reading, rowBox } from "../ui/file";
import { ArrowLeft, CaretDown, CaretUp } from "../ui/icons";
import { Notes } from "../ui/Notes";
import { PageMenu } from "../ui/PageMenu";
import { Looks, Steps, Traces } from "../ui/Story";
import { Viewer, type Mark } from "../ui/Viewer";

let kept: "what" | "how" = "what";      // the choice stays while a person turns the pages

/** One page as it is, with every figure Milaan read on it, and how it came to them. */
export function PageView({ project, pageId, how: told_ = false }: { project: Project; pageId: string; how?: boolean }) {
  const load = useLoad(`rows:page:${pageId}`, () => api.page(pageId)), [on, setOn] = useState<string | null>(null), [look, setLook] = useState(told_ ? "how" as const : kept), [step, setStep] = useState("proof"), [area, setArea] = useState<number[] | null>(null), [marking, setMarking] = useState(false), narrow = useNarrow();
  const live = useLoad(REPLAY ? null : `pages:${project.id}`, () => api.pages(project.id)), story = useLoad(look === "how" ? `reading:${pageId}` : null, () => api.reading(pageId));
  const paper = paperOf(project, pageId), i = paper?.page_ids.indexOf(pageId) ?? -1, turn = (by: number) => { const to = paper?.page_ids[i + by]; if (to) go("p", project.id, "page", to); };
  useKeys({ Escape: () => (marking ? setMarking(false) : on ? setOn(null) : go("p", project.id, "file")), "[": () => turn(-1), "]": () => turn(1) });
  if (load.error && !load.data) return <Failed load={load} what="This page" />;
  if (!load.data) return <Loading what="page" />;
  const page_ = load.data.page, state = live.data?.find((g) => g.id === pageId) ?? { id: pageId, state: "read" as const, said_kind: null, rows_missing: page_.rows_missing, typed_rows: page_.typed_rows };
  const { page } = load.data, tops = new Map<string, number>(); let under = 1;
  for (const r of [...load.data.rows].sort((a, b) => b.order - a.order)) tops.set(r.id, (under = rowBox(r)?.y0 ?? under));      // a heading whose place is not known stands over the row that follows it
  const top = (r: Row) => tops.get(r.id)!, rows = [...load.data.rows].sort((a, b) => beside(a, b) || (Math.abs(top(a) - top(b)) > 0.008 ? top(a) - top(b) : a.order - b.order)), seen = new Set<string>();
  const figures = [...Object.values(paper?.fields ?? {}), ...rows.flatMap((r) => Object.values(r.figures))].filter((f) => f.box?.page_id === pageId && !seen.has(f.id) && !!seen.add(f.id)), aside = page.quality === "private", how = look === "how" && !aside, told = how ? story.data : undefined, picked = figures.find((f) => f.id === on), its = !how && on ? rows.find((r) => Object.values(r.figures).some((f) => f.id === on)) : undefined, band = its ? rowBox(its) : null;
  // Rows of the book that Milaan could give to no item, and rows whose item a person named.
  const lost = paper?.kind === "measurement_book" ? rows.filter((r) => r.kind === "measurement" && !r.item_no) : [], belongs = (r: Row) => r.kind === "measurement" ? !r.item_no || r.figures.item_no?.read_by === "person" : r.kind === "bill_line" && (!r.item_no || !!r.said_item);
  const details = figures.filter((f) => Object.values(paper?.fields ?? {}).includes(f)).sort((a, b) => a.box!.y0 - b.box!.y0).concat(Object.values(paper?.fields ?? {}).filter((f) => !f.box && f.id.startsWith(`${pageId}.d.`)));
  const marks: Mark[] = how && !["boxes", "strips", "closer", "details", "proof"].includes(step) ? [] : figures.map((f) => ({ id: f.id, box: f.box!, tone: f.state !== "accept" ? "open" : how && step === "proof" ? "good" : "plain", label: `${fieldName(f.field)}: ${reading(f) ?? "not clear yet"}` }));
  const sheet = <div className="h-full" data-tour="page">{how && step === "picture" ? <Scan before={page.original_url} after={page.image_url} ratio={page.width / page.height} /> : <Viewer page={page} title={pageTitle(project, page)} marks={marks} rows={band ? [band] : []} active={on} onPick={setOn} start="page" draw={marking ? (b) => { setArea(b); setMarking(false); } : undefined} area={area} over={told && step !== "proof" ? <Traces story={told} step={step} /> : undefined} />}</div>;
  const side = (
      <div className="h-full overflow-auto" data-tour="steps">
        <div className="flex h-11 items-center justify-between pr-2 pl-3 narrow:pr-1 narrow:pl-2"><a href={href("p", project.id, "file")} className="flex h-8 touch:h-11 items-center gap-2 rounded-lg px-2 text-[13.5px] font-medium text-ink-2 hover:bg-hover hover:text-ink"><ArrowLeft size={16} />Papers</a>
          {paper && paper.page_ids.length > 1 && <span className="flex items-center text-[13.5px] text-ink-3"><span className="num mr-1">{i + 1} of {paper.page_ids.length}</span><IconButton label="Page before" shortcut="[" disabled={i <= 0} onClick={() => turn(-1)}><CaretUp size={16} /></IconButton><IconButton label="Next page" shortcut="]" disabled={i === paper.page_ids.length - 1} onClick={() => turn(1)}><CaretDown size={16} /></IconButton></span>}{!REPLAY && <PageMenu project={project.id} pack={project.pack} page={state} kind={paper?.kind} pages={paper?.page_ids.length} className={cn(!(paper && paper.page_ids.length > 1) && "ml-auto")} />}</div>
        <div className="px-5 pb-4 narrow:px-4"><h1 className="text-[18px]/[25px] font-semibold tracking-[-0.016em] narrow:sr-only">{pageTitle(project, page)}</h1>{!aside && <p className="mt-1 text-[14px]/[20px] text-ink-2">{look === "how" ? `Every step from the photo to a proved number. ${tap()} one to see it on the page.` : `${tap()} a line to see where it stands on the page. Amber is not clear yet.`}</p>}{!aside && <SegmentedControl className="mt-4" aria-label="What to look at" value={look} onChange={(v: typeof kept) => { kept = v; setLook(v); }} options={[{ value: "what", label: "What it read" }, { value: "how", label: "How it read it" }]} />}</div>
        {aside ? <Aside project={project} pageId={pageId} /> : how ? story.error && !told ? <Failed load={story} what="How this page was read" /> : !told ? <Loading what="steps" rows={6} /> : <>{picked && <Looks page={page} figure={picked} story={told} onClose={() => setOn(null)} />}<div className={picked ? "pt-4" : undefined}><Steps story={told} step={step} onStep={(s) => { setStep(s); setOn(null); }} /></div></>
          : rows.length || details.length ? <>{!REPLAY && !!lost.length && !(its && belongs(its)) && <p className="mx-5 mb-4 rounded-[12px] bg-wait-soft px-3.5 py-2.5 text-[14px]/[20px] narrow:mx-4">{count(lost.length, "row")} {lost.length > 1 ? "have" : "has"} no item number, so {lost.length > 1 ? "they stand" : "it stands"} behind no line of the bill. {tap()} one and say which item it is.</p>}{!REPLAY && its && belongs(its) && <WhichItem key={its.id} project={project} row={its} className="mx-5 mb-4 rounded-[12px] bg-hover px-4 pt-3.5 pb-1 narrow:mx-4" />}{!!details.length && <Details figures={details} on={on} onPick={setOn} />}{!!rows.length && <Rows project={project} rows={rows} above={new Set(details.map((f) => f.id))} on={on} onPick={setOn} />}</> : <Empty title="Nothing with a label or a figure was read on this page" />}
        {!REPLAY && !aside && look !== "how" && state.state === "read" && <Missing project={project} page={pageId} kind={paper?.kind} rows={rows} flagged={!!state.rows_missing} typed={state.typed_rows ?? []} box={area} marking={marking} mark={() => setMarking(!marking)} clear={() => { setArea(null); setMarking(false); }} />}
        {!REPLAY && !aside && <Notes project={project.id} page={pageId} title="Notes on this page" className="border-t border-line px-5 pt-5 pb-8 narrow:px-4" />}
      </div>
  );
  if (narrow) return <div className="proof absolute inset-0 flex flex-col"><div className="h-[45%] shrink-0 border-b border-line">{sheet}</div><div className="relative min-h-0 flex-1 overflow-hidden">{side}</div></div>;
  return (
    <div className="proof absolute inset-0 border-t border-line"><ResizablePanelGroup className="h-full">
      <ResizablePanel defaultSize={66} minSize={30}>{sheet}</ResizablePanel>
      <ResizableHandle aria-label="Width of the figures" />
      <ResizablePanel defaultSize={34} minSize={27}>{side}</ResizablePanel>
    </ResizablePanelGroup></div>
  );
}

/** A rate and its amount stand on one line of the book, the rate first, however crooked the page is. */
const beside = (a: Row, b: Row) => { const p = rowBox(a), q = rowBox(b); return p && q && !LIST.test(a.kind) && !LIST.test(b.kind) && Math.min(p.y1, q.y1) - Math.max(p.y0, q.y0) > 0.5 * Math.min(p.y1 - p.y0, q.y1 - q.y0) ? p.x0 - q.x0 : 0; };
/** Rows of a table. Any other row is one figure with its own name, such as a total. */
const LIST = /^measurement$|_line$/;

/** The rows under the names of their columns, in the order in which the columns stand on the paper: where most of their figures are says so. The words run over the whole width, so that a long text and five figures both fit. */
function Rows({ project, rows, above, on, onPick }: { project: Project; rows: Row[]; above: Set<string>; on: string | null; onPick: (id: string | null) => void }) {
  // What stands among the details already is not said again. Rows with one figure each make a table only when the figures are of one kind. A note was in no table that Milaan knows, so its figures get no column names.
  const keys = (r: Row) => Object.keys(r.figures).filter((k) => k !== "item_no" && !above.has(r.figures[k]!.id)), some = rows.filter((r) => r.kind !== "note" && keys(r).length && (LIST.test(r.kind) || keys(r).length > 1)), list = some.some((r) => keys(r).length > 1) || new Set(some.flatMap(keys)).size < some.length ? some : [], inList = (r: Row) => list.includes(r);
  const at = (k: string) => { const c = list.flatMap((r) => { const b = r.figures[k]?.box; return b ? [b.x0 + b.x1] : []; }).sort((a, b) => a - b); return c[c.length >> 1] ?? 2; };
  const cols = [...new Set(list.flatMap(keys))].sort((a, b) => at(a) - at(b)), wide = cols.length > 2, n = wide ? cols.length : Math.max(2, cols.length + 1);
  const cell = "num py-2.5 pl-2 text-right align-top last:pr-5 @max-[370px]:pl-1 @max-[370px]:first:pl-2 @max-[370px]:last:pr-2", value = (f?: Figure) => f && <span className={f.state !== "accept" ? "text-wait" : undefined}>{reading(f) ?? "unclear"}</span>;
  return (
    <div className="@container"><table className="w-full border-separate border-spacing-0 text-[14px] @max-[370px]:text-[12.5px]"><caption className="sr-only">What was read, as written</caption>
      {!!cols.length && <thead className="sticky top-0 z-10 bg-panel text-[13px]/[17px] text-ink-3 @max-[370px]:text-[12px]/[15px]"><tr>{!wide && <td className="border-t border-line" />}{cols.map((k) => <th key={k} scope="col" className="border-t border-line py-2 pl-2 text-right align-bottom font-medium first:pl-5 last:pr-5 @max-[370px]:pl-1 @max-[370px]:first:pl-2 @max-[370px]:last:pr-2">{fieldName(k)}</th>)}</tr></thead>}
      {rows.map((r) => { const f = Object.values(r.figures), table = inList(r), item = table ? (/^(bill|rate)_line$/.test(r.kind) ? r.item_no : null) : r.figures.item_no && reading(r.figures.item_no), own = table ? [] : keys(r).map((k) => r.figures[k]!), last = (table ? cols.map((k) => r.figures[k]) : f).findLast((x) => x?.box), picked = f.some((x) => x.id === on);
        const words = <>{item ? <b className="num mr-1.5 font-semibold">{itemWord(project)} {item}</b> : !table && r.figures.item_no && <span className="mr-1.5 text-wait">{itemWord(project)} number unclear</span>}{r.description || (r.kind === "note" ? "No words beside it" : fieldName(r.kind))}{/^book_/.test(r.kind) && ", Rs"}</>;
        const head = <th id={r.id} scope={table && wide ? "rowgroup" : "row"} colSpan={table ? (wide ? n : 1) : own.length ? n - 1 : n} className={cn("border-t border-line pt-2.5 pl-5 text-left align-top text-[14px] font-normal [overflow-wrap:anywhere] @max-[370px]:pl-3", table && wide ? "pr-5 pb-0" : "pb-2.5", !table && !own.length && "pr-5")}>
          {last ? <button type="button" className="cover w-full text-left" onClick={() => onPick(last.id)}><span className={cn(!picked && "line-clamp-3")}>{words}</span></button> : words}{r.slip !== "none" && f.every((x) => x.state === "accept") && <small className="mt-0.5 block text-[13px] text-hold">{SLIP[r.slip]}. {r.slip_text}</small>}</th>;
        const cells = cols.map((k) => <td key={k} className={cn(cell, wide ? "pt-1 first:pl-5 @max-[370px]:first:pl-2" : "border-t border-line")}>{value(r.figures[k])}</td>);
        return <tbody key={r.id} className={cn("relative", picked ? "bg-hover" : last && "hover:bg-hover")}>{table && wide ? <><tr>{head}</tr><tr>{cells}</tr></> : <tr>{head}{table ? cells : !!own.length && <td headers={r.id} className={cn(cell, "border-t border-line whitespace-normal!")}>{own.map((f, i) => <span key={f.id} className={cn(i > 0 && "ml-3")}>{i > 0 && " "}{value(f)}</span>)}</td>}</tr>}</tbody>; })}
    </table></div>
  );
}

/** A page that looks like a cheque, a passbook or an identity card. Its picture is covered until a person asks for it. */
function Aside({ project, pageId }: { project: Project; pageId: string }) {
  const [busy, setBusy] = useState(false);
  const read = async () => {
    setBusy(true);
    try { await api.openPage(pageId); say("Reading this page"); refresh(`project:${project.id}`, `pages:${project.id}`, `rows:page:${pageId}`); go("p", project.id, "file"); } catch (e) { say((e as Error).message); setBusy(false); }
  };
  return <div className="border-t border-line px-5 pt-4"><p className="max-w-[44ch] text-[14.5px]/[22px] text-ink-2">This looks like a bank or identity paper, so Milaan did not read it.</p><Button className="mt-4" disabled={busy} onClick={() => void read()}>{busy ? "Starting" : "Read it anyway"}</Button></div>;
}

/** What a paper says about itself: number, date, names. Every detail with its own status. */
function Details({ figures, on, onPick }: { figures: Figure[]; on: string | null; onPick: (id: string) => void }) {
  return (
    <ul aria-label="Details of this page" className="pb-3">{figures.map((f) => { const text = reading(f); return (
      <li key={f.id} className={cn("relative grid grid-cols-[minmax(0,2fr)_minmax(0,3fr)] gap-x-5 border-t border-line px-5 py-2.5 text-[14px]/[20px]", f.id === on ? "bg-hover" : f.box && "hover:bg-hover")}>
        {f.box ? <button type="button" className="cover text-left text-ink-2" onClick={() => onPick(f.id)}>{fieldName(f.field)}</button> : <span className="text-ink-2">{fieldName(f.field)}</span>}
        <span className={text === null ? "text-wait" : "font-medium"}>{text ?? (f.state === "cannot_read" ? "Can't be read" : "Not clear yet")}</span></li>); })}</ul>
  );
}

/** Drag across: the scan as it came in, and the same page after it was turned upright and flattened. */
function Scan({ before, after, ratio }: { before: string; after: string; ratio: number }) {
  const a = usePicture(before), b = usePicture(after), narrow = useNarrow();
  if (a.failed || b.failed) return <Empty title="The first scan of this page is not kept" />;
  if (!a.src || !b.src) return <Loading what="scan" />;
  return (
    <div className="grid h-full place-items-center bg-desk p-8 narrow:p-3 narrow:[container-type:size]"><div className="w-full" style={{ maxWidth: `min(100%, calc((${narrow ? "100cqh - 32px" : "100dvh - 190px"}) * ${ratio}))` }}>
      <ImageComparison enableHover className="w-full rounded-[4px] bg-white shadow-paper"><div style={{ aspectRatio: ratio }} /><ImageComparisonImage src={b.src} alt="After it was made upright and flat" position="left" className="object-contain" /><ImageComparisonImage src={a.src} alt="As it came in" position="right" className="object-contain" /><ImageComparisonSlider className="w-0.5 bg-tie-line" /></ImageComparison>
      <div className="mt-3 flex justify-between text-[13.5px] text-ink-2 narrow:mt-2"><span>As it came in</span><span>Upright and flat</span></div></div></div>
  );
}
