import { useState } from "react";
import type { Figure, Project, Row } from "../types";
import { cn } from "../kit/cn";
import { ResizableHandle, ResizablePanel, ResizablePanelGroup } from "../kit/affectui/resizable";
import { SegmentedControl } from "../kit/affectui/segmented-control";
import { ImageComparison, ImageComparisonImage, ImageComparisonSlider } from "../kit/motion-primitives/image-comparison";
import { api, REPLAY } from "../lib/api";
import { go, href } from "../lib/router";
import { refresh, useLoad, usePicture } from "../lib/store";
import { fieldName, SLIP } from "../lib/words";
import { Button, Empty, Failed, IconButton, Loading, say, useKeys } from "../ui/bits";
import { pageTitle, paperOf, reading, rowBox } from "../ui/file";
import { ArrowLeft, CaretDown, CaretUp } from "../ui/icons";
import { Notes } from "../ui/Notes";
import { PageMenu } from "../ui/PageMenu";
import { Looks, Steps, Traces } from "../ui/Story";
import { Viewer, type Mark } from "../ui/Viewer";

let kept: "what" | "how" = "what";      // the choice stays while a person turns the pages

/** One page as it is, with every figure Milaan read on it, and how it came to them. */
export function PageView({ project, pageId, how: told_ = false }: { project: Project; pageId: string; how?: boolean }) {
  const load = useLoad(`rows:page:${pageId}`, () => api.page(pageId)), [on, setOn] = useState<string | null>(null), [look, setLook] = useState(told_ ? "how" as const : kept), [step, setStep] = useState("proof");
  const live = useLoad(REPLAY ? null : `pages:${project.id}`, () => api.pages(project.id)), story = useLoad(look === "how" ? `reading:${pageId}` : null, () => api.reading(pageId));
  const paper = paperOf(project, pageId), i = paper?.page_ids.indexOf(pageId) ?? -1, turn = (by: number) => { const to = paper?.page_ids[i + by]; if (to) go("p", project.id, "page", to); };
  useKeys({ Escape: () => (on ? setOn(null) : go("p", project.id, "file")), "[": () => turn(-1), "]": () => turn(1) });
  if (load.error && !load.data) return <Failed load={load} what="This page" />;
  if (!load.data) return <Loading what="page" />;
  const state = live.data?.find((g) => g.id === pageId) ?? { id: pageId, state: "read" as const, said_kind: null };
  const { page } = load.data, top = (r: Row) => rowBox(r)?.y0 ?? 1, rows = [...load.data.rows].sort((a, b) => Math.abs(top(a) - top(b)) > 0.008 ? top(a) - top(b) : a.order - b.order), seen = new Set<string>();
  const figures = [...Object.values(paper?.fields ?? {}), ...rows.flatMap((r) => Object.values(r.figures))].filter((f) => f.box?.page_id === pageId && !seen.has(f.id) && !!seen.add(f.id)), aside = page.quality === "private", how = look === "how" && !aside, told = how ? story.data : undefined, picked = figures.find((f) => f.id === on);
  const details = figures.filter((f) => Object.values(paper?.fields ?? {}).includes(f)).concat(Object.values(paper?.fields ?? {}).filter((f) => !f.box && f.id.startsWith(`${pageId}.d.`)));
  const marks: Mark[] = how && !["boxes", "strips", "closer", "details", "proof"].includes(step) ? [] : figures.map((f) => ({ id: f.id, box: f.box!, tone: f.state !== "accept" ? "open" : how && step === "proof" ? "good" : "plain", label: `${fieldName(f.field)}: ${reading(f) ?? "not clear yet"}` }));
  return (
    <div className="proof absolute inset-0 border-t border-line"><ResizablePanelGroup className="h-full">
      <ResizablePanel defaultSize={66} minSize={30}><div className="h-full" data-tour="page">{how && step === "picture" ? <Scan before={page.original_url} after={page.image_url} ratio={page.width / page.height} /> : <Viewer page={page} title={pageTitle(project, page)} marks={marks} active={on} onPick={setOn} start="page" over={told && step !== "proof" ? <Traces story={told} step={step} /> : undefined} />}</div></ResizablePanel>
      <ResizableHandle aria-label="Width of the figures" />
      <ResizablePanel defaultSize={34} minSize={27}><div className="h-full overflow-auto" data-tour="steps">
        <div className="flex h-11 items-center justify-between pr-2 pl-3"><a href={href("p", project.id, "file")} className="flex h-8 items-center gap-2 rounded-lg px-2 text-[13.5px] font-medium text-ink-2 hover:bg-hover hover:text-ink"><ArrowLeft size={16} />Papers</a>
          {paper && paper.page_ids.length > 1 && <span className="flex items-center text-[13.5px] text-ink-3"><span className="num mr-1">{i + 1} of {paper.page_ids.length}</span><IconButton label="Page before" shortcut="[" disabled={i <= 0} onClick={() => turn(-1)}><CaretUp size={16} /></IconButton><IconButton label="Next page" shortcut="]" disabled={i === paper.page_ids.length - 1} onClick={() => turn(1)}><CaretDown size={16} /></IconButton></span>}{!REPLAY && <PageMenu project={project.id} pack={project.pack} page={state} kind={paper?.kind} pages={paper?.page_ids.length} className={cn(!(paper && paper.page_ids.length > 1) && "ml-auto")} />}</div>
        <div className="px-5 pb-4"><h1 className="text-[18px]/[25px] font-semibold tracking-[-0.016em]">{pageTitle(project, page)}</h1>{!aside && <p className="mt-1 text-[14px]/[20px] text-ink-2">{look === "how" ? "Every step from the photo to a proved number. Click one to see it on the page." : "Click a line to see where it stands on the page. Amber is not clear yet."}</p>}{!aside && <SegmentedControl className="mt-4" aria-label="What to look at" value={look} onChange={(v: typeof kept) => { kept = v; setLook(v); }} options={[{ value: "what", label: "What it read" }, { value: "how", label: "How it read it" }]} />}</div>
        {aside ? <Aside project={project} pageId={pageId} /> : how ? story.error && !told ? <Failed load={story} what="How this page was read" /> : !told ? <Loading what="steps" rows={6} /> : <>{picked && <Looks page={page} figure={picked} story={told} onClose={() => setOn(null)} />}<div className={picked ? "pt-4" : undefined}><Steps story={told} step={step} onStep={(s) => { setStep(s); setOn(null); }} /></div></>
          : rows.length || details.length ? <>{!!details.length && <Details figures={details} on={on} onPick={setOn} />}{!!rows.length && <table className="w-full border-separate border-spacing-0 text-[14px]"><caption className="sr-only">What was read, as written</caption><tbody>{rows.map((r) => { const f = Object.values(r.figures); return (
          <tr key={r.id} className={cn("relative", f.some((x) => x.id === on) ? "bg-hover" : "hover:bg-hover")}><th scope="row" className="border-t border-line py-2.5 pl-5 text-left align-top font-normal"><button type="button" className="cover text-left" onClick={() => setOn(f.at(-1)?.id ?? null)}>{r.description || r.kind.replace(/_/g, " ")}</button>{r.slip !== "none" && <small className="mt-0.5 block text-[13px] text-hold">{SLIP[r.slip]}. {r.slip_text}</small>}</th><td className="num border-t border-line py-2.5 pr-5 pl-4 text-right align-top">{f.map((x) => <span key={x.id} className={cn("ml-3", x.state !== "accept" && "text-wait")}>{reading(x) ?? "unclear"}</span>)}</td></tr>); })}</tbody></table>}</> : <Empty title="Nothing with a label or a figure was read on this page" />}
        {!REPLAY && !aside && look !== "how" && rows.length > 0 && <Short project={project.id} page={pageId} missing={!!(state as { rows_missing?: boolean | null }).rows_missing} />}
        {!REPLAY && !aside && <Notes project={project.id} page={pageId} title="Notes on this page" className="border-t border-line px-5 pt-5 pb-8" />}
      </div></ResizablePanel>
    </ResizablePanelGroup></div>
  );
}

/** Milaan can't know what it did not see. A person who compares the list with the page can say that a row is missing; then nothing is held because this paper seems to say too little. */
function Short({ project, page, missing }: { project: string; page: string; missing: boolean }) {
  const say_ = (rows_missing: boolean) => void api.fixPage(page, { rows_missing }).then(() => { say(rows_missing ? "Saved. The bill is checked again." : "Saved in the history"); refresh(`project:${project}`, `pages:${project}`, `bill:${project}`, `questions:${project}`, `record:${project}`, "line:", "projects"); }).catch((e: Error) => say(e.message));
  return <div className="flex flex-wrap items-center justify-between gap-3 border-t border-line px-5 py-4"><p className="max-w-[38ch] text-[14px]/[20px] text-ink-2">{missing ? "Somebody said that a row is missing in this list. Nothing is held for what this page lacks." : "Is every row of the page in this list?"}</p><Button onClick={() => say_(!missing)}>{missing ? "Every row is there now" : "A row is missing"}</Button></div>;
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
  const a = usePicture(before), b = usePicture(after);
  if (a.failed || b.failed) return <Empty title="The first scan of this page is not kept" />;
  if (!a.src || !b.src) return <Loading what="scan" />;
  return (
    <div className="grid h-full place-items-center bg-desk p-8"><div className="w-full" style={{ maxWidth: `min(100%, calc((100dvh - 190px) * ${ratio}))` }}>
      <ImageComparison enableHover className="w-full rounded-[4px] bg-white shadow-paper"><div style={{ aspectRatio: ratio }} /><ImageComparisonImage src={b.src} alt="After it was made upright and flat" position="left" className="object-contain" /><ImageComparisonImage src={a.src} alt="As it came in" position="right" className="object-contain" /><ImageComparisonSlider className="w-0.5 bg-tie-line" /></ImageComparison>
      <div className="mt-3 flex justify-between text-[13.5px] text-ink-2"><span>As it came in</span><span>Upright and flat</span></div></div></div>
  );
}
