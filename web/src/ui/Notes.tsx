import { nameOf } from "./file";
import { useState, type FormEvent } from "react";
import { cn } from "../kit/cn";
import { api, type Remark } from "../lib/api";
import { clock } from "../lib/format";
import { refresh, useLoad } from "../lib/store";
import { Avatar } from "./Avatar";
import { Button, Problem } from "./bits";

/** What people wrote down about a bill, or about one line of it. Part of the sealed history, so a note can't be taken back. */
export function Notes({ project, line, page, title = "Notes", className, shut }: { project: string; line?: string; page?: string; title?: string; className?: string; shut?: boolean }) {
  const load = useLoad<Remark[]>(`notes:${project}`, () => api.notes(project)), [text, setText] = useState(""), [error, setError] = useState(""), [busy, setBusy] = useState(false);
  const mine = (load.data ?? []).filter((n) => (line ? n.line_id === line : page ? n.page_id === page : true));
  const add = async (e: FormEvent) => {
    e.preventDefault();
    if (!text.trim()) return setError("Write something first.");
    setBusy(true);
    try { await api.addNote(project, text.trim(), line, page); setText(""); refresh(`notes:${project}`, `record:${project}`, ...(page ? [`bill:${project}`] : [])); } catch (x) { setError((x as Error).message); }
    setBusy(false);
  };
  return (
    <section aria-label={title} className={cn("text-[14px]", className)}><h2 className="text-[15px] font-semibold">{title}</h2>
      {!!mine.length && <ul className="mt-2 flex flex-col gap-3">{mine.map((n) => <li key={n.id} className="grid grid-cols-[24px_minmax(0,1fr)] gap-x-3"><Avatar name={nameOf(n.who)} /><div><p className="text-[13px]/[20px] text-ink-3">{nameOf(n.who)}, {clock(n.at)}</p><p className="text-[14.5px]/[21px] break-words whitespace-pre-line">{n.text}</p></div></li>)}</ul>}
      {!shut && <form onSubmit={add} className="mt-3 flex flex-col gap-2"><label><span className="sr-only">New note</span><textarea rows={2} maxLength={4000} className="field h-auto w-full resize-y py-2 text-[14.5px]/[21px]" placeholder={line ? "Write a note about this line" : page ? "For example: the last row was not read" : "Write a note about this bill"} value={text} onChange={(e) => { setText(e.target.value); setError(""); }} onKeyDown={(e) => { if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) void add(e); }} /></label>
        <div className="flex items-start justify-between gap-4"><Problem>{error}</Problem><Button type="submit" size="sm" disabled={busy || !text.trim()}>Add note</Button></div></form>}
    </section>
  );
}
