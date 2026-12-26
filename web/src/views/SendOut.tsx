import { useState } from "react";
import type { BillLine, Project } from "../types";
import { cn } from "../kit/cn";
import { WorkButton } from "../ui/WorkButton";
import { DirectionAwareTabs } from "../kit/cult-ui/direction-aware-tabs";
import { api, getPerson, REPLAY } from "../lib/api";
import { amount, count, qty, rs } from "../lib/format";
import { href } from "../lib/router";
import { refresh, useLoad } from "../lib/store";
import { RESULT } from "../lib/words";
import { Button, Empty, Failed, finger, Loading, Problem, say } from "../ui/bits";
import { gapsOf, itemWord, lineTag, resultOf } from "../ui/file";
import { ArrowRight, ArrowsHorizontal, Copy, Printer } from "../ui/icons";
import { Open } from "../ui/Open";
import { Head } from "../ui/Shell";
import { difference } from "./BillView";

export function SendOut({ project }: { project: Project }) {
  const gaps = gapsOf(project), early = gaps[0]?.kind === "reading" ? gaps[0] : null, note = useLoad(early ? null : `note:${project.id}`, () => api.note(project.id)), bill = useLoad(`bill:${project.id}`, () => api.bill(project.id)), [error, setError] = useState("");
  const lines = bill.data?.lines ?? [], open = lines.filter((l) => !l.decision && (l.result === "ask" || l.result === "cannot_check")), undecided = lines.filter((l) => !l.decision).length, draft = project.draft ?? undecided > 0;
  /** The website has one saved Excel file. Once a visitor has answered or decided something, it is behind what the screens show. */
  const behind = useLoad(REPLAY ? `record:${project.id}:touched` : null, async () => __REPLAY__ && (await import("../replay/server")).touched(project.id)).data;
  const excel = async () => {
    setError("");
    try { const url = URL.createObjectURL(await api.excel(project.id)), a = Object.assign(document.createElement("a"), { href: url, download: `${project.name.replace(/[^\w ]+/g, "").trim()}${draft || REPLAY ? " (draft)" : ""}.xlsx` }); a.click(); setTimeout(() => URL.revokeObjectURL(url), 5000); refresh(`record:${project.id}`); return true; } catch (e) { setError((e as Error).message); return false; }
  };
  const [covered, setCovered] = useState(false), admin = getPerson().is_admin && project.papers.length > 0, shut = useLoad(REPLAY ? null : `pages:${project.id}`, () => api.pages(project.id)).data?.filter((g) => g.state === "aside").length ?? 0;
  const zip = async () => {
    setError("");
    try { const url = URL.createObjectURL(await api.bundle(project.id, covered)), a = Object.assign(document.createElement("a"), { href: url, download: `${project.name.replace(/[^\w ]+/g, "").trim() || "bill"}${early ? " (papers only)" : draft ? " (draft)" : ""}.zip` }); a.click(); setTimeout(() => URL.revokeObjectURL(url), 5000); refresh(`record:${project.id}`); return true; } catch (e) { setError((e as Error).message); return false; }
  };
  const all = (
    <div className="rounded-[16px] bg-desk p-6 narrow:rounded-[12px] narrow:p-3"><div className="flex items-start justify-between gap-8 narrow:flex-col narrow:gap-4"><div className="max-w-[60ch] text-[14.5px]/[22px] text-ink-2"><p>For an auditor, or to keep outside Milaan: the papers as they came in, the Excel file, the letter, every number with its proof, and the sealed history.</p>
      {shut > 0 && <p className="mt-3">{count(shut, "page")} {shut > 1 ? "look" : "looks"} like a bank or identity paper. The files with {shut > 1 ? "them" : "it"} stay out.{admin && <label className="mt-2 flex w-fit items-center gap-2.5 touch:min-h-11"><input type="checkbox" className="size-4 shrink-0 accent-(--tie)" checked={covered} onChange={(e) => setCovered(e.target.checked)} />Put them in too. The history says that you did.</label>}</p>}</div>
      <WorkButton run={zip} done="Saved to your downloads">Save the zip</WorkButton></div></div>
  );
  /** Looking at the note is not sending it. The record hears of it when it is copied or printed. */
  const sent = () => void api.noteSent(project.id).then(() => refresh(`record:${project.id}`)).catch((e: Error) => setError(e.message));
  const copy = async () => { try { await navigator.clipboard.writeText(note.data!.text); say("Letter copied"); sent(); } catch { setError("The browser did not allow copying. Use Print, or select the text."); } };
  const print = () => { (document.getElementById("note") as HTMLIFrameElement | null)?.contentWindow?.print(); sent(); };
  // Nothing that could be taken for an answer leaves before there is one.
  if (early || note.error?.code === "not_ready") return <Empty title={!early || early.n ? "The papers are still being read" : "Nothing to send yet"}><p>{early?.text ?? note.error!.message} The letter and the Excel file are written when the last page is read.</p>
    <div className="flex flex-wrap gap-2.5"><Button variant="primary" href={href("p", project.id, "file")}>{early && !early.n ? "Add papers" : "Watch the reading"}</Button>{!REPLAY && !!early?.n && <WorkButton run={zip} done="Saved to your downloads">Save the papers alone</WorkButton>}</div>{error && <Problem>{error}</Problem>}</Empty>;
  if (note.error?.code === "paper_missing") return <Empty missing title="Nothing to send yet"><p>{note.error.message}</p><Button variant="primary" href={href("p", project.id, "file")}>Add papers</Button></Empty>;
  if (note.error && !note.data) return <Failed load={note} what="The letter" />;
  const letter = (
    <div className="rounded-[16px] bg-desk p-6 narrow:rounded-[12px] narrow:p-3"><div className="mx-auto max-w-[760px]">
      <div className="mb-4 flex justify-end gap-2.5"><Button disabled={!note.data} onClick={print}><Printer size={16} />Print</Button><Button variant="primary" disabled={!note.data} onClick={() => void copy()}><Copy size={16} />Copy the text</Button></div>
      {!note.data ? <Loading what="note" /> : /* The note may hold words read from a page, so no script can run in it. */ <iframe id="note" title="The letter to the sender of the bill" sandbox="allow-same-origin allow-modals" srcDoc={note.data.html} className="h-[640px] w-full rounded-[4px] bg-white shadow-paper narrow:h-[68dvh]" />}</div></div>
  );
  const sheet = (
    <div className="rounded-[16px] bg-desk p-6 narrow:rounded-[12px] narrow:p-3"><div className="mb-4 flex items-center justify-between gap-4 narrow:flex-col narrow:items-start narrow:gap-3"><p className="text-[14px] text-ink-2">{behind ? "This file was saved before you changed anything, so your answers and decisions are not in it. An installed Milaan writes a new file each time." : "Working formulas, and each line names the paper and the sheet that prove it."}</p><WorkButton run={excel} disabled={!lines.length} done="Saved to your downloads">Save the Excel file</WorkButton></div><Sheet lines={lines} word={itemWord(project)} /></div>
  );
  return (
    <>
      <Head title="Send the answer" note="A letter to whoever sent the bill, with the reason for every amount on hold, and an Excel file for the office. Milaan writes both. You send them." />
      <div className="px-7 pb-10 narrow:px-4" data-tour="send">
        {!!gaps.length && <section aria-label="Still open" className={cn("mb-5 rounded-[14px] px-4 py-3", draft ? "bg-wait-soft" : "bg-hover")}><h2 className="mb-1 text-[14.5px] font-semibold">{draft ? "This is a draft, and both files say so." : "Every line is decided. This is still open on the papers, and both files say so."}</h2><Open project={project} gaps={gaps} /></section>}
        {!gaps.length && !!lines.length && undecided > 0 && <p className="mb-5 flex items-center gap-4 rounded-[14px] bg-wait-soft px-4 py-3 text-[14.5px] narrow:flex-col narrow:items-start narrow:gap-0.5 narrow:pb-1"><span><b className="font-semibold">This is a draft, and both files say so.</b> {open.length > 0 ? `${count(open.length, "line")} of the bill still ${open.length > 1 ? "wait" : "waits"} for a person or a missing page.` : "An engineer has not decided every line yet."}</span><a className="ml-auto flex shrink-0 items-center gap-1.5 font-medium hover:underline touch:min-h-11 narrow:ml-0" href={href("p", project.id, "bill")}>See the result<ArrowRight size={15} /></a></p>}
        {error && <Problem>{error}</Problem>}
        <DirectionAwareTabs tabs={[{ id: 0, label: "Letter to the sender", content: letter }, { id: 1, label: "Excel file", content: sheet }, ...(REPLAY ? [] : [{ id: 2, label: "Everything", content: all }])]} end={<p className="text-[14px] text-ink-2">{rs(project.held).replace(/\.\d\d$/, "")} on hold now</p>} />
      </div>
    </>
  );
}

/** The first lines of the workbook, as they will look in Excel. */
function Sheet({ lines, word }: { lines: BillLine[]; word: string }) {
  const heads = [word, "Work", "Unit", "Claimed quantity", "Measured quantity", "Claimed Rs", "Difference Rs", "Result"], td = "border-r border-b border-black/10 px-2.5 py-1.5";
  return (
    <><p className="mb-2 hidden items-center gap-1.5 text-[14px] text-ink-2 narrow:flex"><ArrowsHorizontal size={17} />Slide sideways to see all eight columns.</p>
    <div className="overflow-hidden rounded-[6px] bg-white text-[13px] text-[#1c1c1c] shadow-paper narrow:overflow-x-auto" {...(finger() && { role: "group", "aria-label": "The first lines of the Excel file", tabIndex: 0 })}><table className="w-full border-separate border-spacing-0 narrow:w-max"><thead><tr className="bg-[#f1f1f1] text-[#666]"><th className={cn(td, "w-9")} />{heads.map((h, i) => <th key={h} className={cn(td, "font-normal")} aria-label={h}>{String.fromCharCode(65 + i)}</th>)}</tr>
      <tr className="font-semibold"><td className={cn(td, "bg-[#f1f1f1] text-center font-normal text-[#666]")}>1</td>{heads.map((h, i) => <td key={h} className={cn(td, i > 2 && i < 7 && "text-right")}>{h}</td>)}</tr></thead>
      <tbody>{lines.slice(0, 14).map((l, i) => <tr key={l.id}><td className={cn(td, "bg-[#f1f1f1] text-center text-[#666]")}>{i + 2}</td><td className={cn(td, "num")}>{l.item_no || lineTag(undefined, l)}</td><td className={cn(td, "max-w-[320px] truncate narrow:max-w-[220px]")}>{l.description}</td><td className={td}>{l.unit}</td><td className={cn(td, "num text-right")}>{qty(l.claimed_qty)}</td><td className={cn(td, "num text-right")}>{l.result === "ask" || (l.measured_qty === null && l.result !== "pass" && l.result !== "note") ? "open" : l.measured_qty !== null && qty(l.measured_qty)}</td><td className={cn(td, "num text-right")}>{amount(l.claimed_amount)}</td><td className={cn(td, "num text-right")}>{difference(l) === null ? "" : amount(difference(l))}</td><td className={td}>{RESULT[resultOf(l)]}</td></tr>)}</tbody></table></div></>
  );
}
