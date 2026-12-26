import { useEffect, useMemo, useRef, useState } from "react";
import { Dialog, DialogBackdrop, DialogPopup, DialogPortal, DialogTitle } from "../kit/animate-ui/dialog";
import { Highlight, HighlightItem } from "../kit/animate-ui/highlight";
import { cn } from "../kit/cn";
import type { Project } from "../types";
import type { Bill, ProjectSummary } from "../lib/api";
import { rs } from "../lib/format";
import { go, SITE } from "../lib/router";
import { peek } from "../lib/store";
import { Glyph } from "./bits";
import { lineTag, pageNo, paperTitle } from "./file";
import { ArrowRight, BookOpenText, ChatText, Folder, Gear, MagnifyingGlass } from "./icons";
import { PARTS } from "./parts";
import { TABS } from "./Shell";

interface Entry { key: string; word: string; note?: string; icon: React.ReactNode; to: string[]; hay: string }

/** One box to reach any bill, screen, bill line or page. What it can't find by name goes to the search in the papers. */
export function Command({ open, setOpen, project }: { open: boolean; setOpen: (b: boolean) => void; project?: Project }) {
  const [text, setText] = useState(""), [on, setOn] = useState(0), list = useRef<HTMLUListElement>(null);
  useEffect(() => {
    const press = (e: KeyboardEvent) => { if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") { e.preventDefault(); setOpen(!open); } };
    addEventListener("keydown", press);
    return () => removeEventListener("keydown", press);
  }, [open, setOpen]);
  useEffect(() => { if (open) { setText(""); setOn(0); } }, [open]);
  const all = useMemo<Entry[]>(() => {
    if (!open) return [];
    const rooms: Entry[] = SITE ? [] : PARTS.map(([k, word]) => ({ key: `set-${k}`, word: `Settings, ${word.toLowerCase()}`, icon: <Gear size={17} />, to: ["settings", k], hay: `settings ${word}` }));
    const files = (peek<ProjectSummary[]>("projects") ?? []).map((p) => ({ key: p.id, word: p.name, note: rs(p.claimed), icon: <Folder size={17} />, to: ["p", p.id, "file"], hay: p.name }));
    if (!project) return [...files, ...rooms];
    const id = project.id, screens = TABS.map(([t, word, Icon]) => ({ key: t, word, icon: <Icon size={17} />, to: ["p", id, t], hay: word }));
    const lines = (peek<Bill>(`bill:${id}`)?.lines ?? []).map((l) => ({ key: l.id, word: [lineTag(project, l), l.description].filter(Boolean).join(", "), note: rs(l.claimed_amount), icon: <Glyph result={l.result} />, to: ["p", id, "bill", l.id], hay: `${l.item_no} ${l.description} ${l.reason}` }));
    const pages = project.papers.flatMap((x) => x.page_ids.map((g) => { const title = paperTitle(project, x), word = x.page_ids.length > 1 ? `${title.replace(/, pages .*$/, "")}, page ${pageNo(x, g)}` : title; return { key: g, word, icon: <BookOpenText size={17} />, to: ["p", id, "page", g], hay: `${word} ${x.number ?? ""}` }; }));
    return [...screens, ...lines, ...pages, ...files.filter((f) => f.key !== id), ...rooms];
  }, [open, project]);
  const words = text.toLowerCase().split(/\s+/).filter(Boolean), hits = all.filter((x) => words.every((w) => x.hay.toLowerCase().includes(w))).slice(0, 40);
  const shown: Entry[] = project && text.trim() ? [...hits, { key: "put", word: `Ask the papers: ${text.trim()}`, icon: <ChatText size={17} />, to: ["p", project.id, "ask", text.trim()], hay: "" }] : hits;
  const take = (e?: Entry) => { if (!e) return; setOpen(false); go(...e.to); };
  const move = (to: number) => { const n = Math.max(0, Math.min(shown.length - 1, to)); setOn(n); list.current?.querySelectorAll("li")[n]?.scrollIntoView({ block: "nearest" }); };
  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogPortal>
        <DialogBackdrop className="fixed inset-0 z-40 bg-black/25" />
        <DialogPopup className="fixed top-[14vh] left-1/2 z-50 -ml-[300px] flex max-h-[62vh] w-[600px] flex-col narrow:inset-x-3 narrow:top-3 narrow:ml-0 narrow:max-h-[calc(100dvh-24px)] narrow:w-auto overflow-hidden rounded-[18px] bg-raised shadow-float outline-none" transition={{ type: "spring", stiffness: 380, damping: 34 }}>
          <DialogTitle className="sr-only">Find anything</DialogTitle>
          <label className="flex h-[54px] shrink-0 items-center gap-3 px-5"><MagnifyingGlass size={19} className="text-ink-3" />
            <input autoFocus role="combobox" aria-expanded="true" aria-controls="found" aria-activedescendant={shown[on] ? `found-${on}` : undefined} aria-label="Find a bill, screen, line or page" className="h-full flex-1 bg-transparent text-[16px] outline-none placeholder:text-ink-3" placeholder="Find a bill, line or page" value={text} onChange={(e) => { setText(e.target.value); setOn(0); }}
              onKeyDown={(e) => { if (e.key === "ArrowDown") { e.preventDefault(); move(on + 1); } else if (e.key === "ArrowUp") { e.preventDefault(); move(on - 1); } else if (e.key === "Enter") { e.preventDefault(); take(shown[on]); } }} /></label>
          <Highlight controlledItems value={shown[on]?.key ?? null} click={false} className="inset-0 rounded-[10px] bg-hover" transition={{ type: "spring", stiffness: 700, damping: 50 }}>
            <ul id="found" ref={list} role="listbox" aria-label="Found" className="min-h-0 flex-1 overflow-auto px-2 pb-2">{shown.map((e, i) => (
              <li key={e.key} id={`found-${i}`} role="option" aria-selected={i === on} onPointerMove={() => on !== i && setOn(i)} onClick={() => take(e)} className="cursor-pointer">
                <HighlightItem value={e.key}><div className="flex h-10 items-center gap-3 px-3 text-[14px] touch:h-auto touch:min-h-11 narrow:py-2"><span className="grid w-5 shrink-0 place-items-center text-ink-3">{e.icon}</span><span className="truncate narrow:line-clamp-2 narrow:whitespace-normal">{e.word}</span>{e.note && <span className="num ml-auto pl-4 text-ink-3 narrow:pl-1 narrow:whitespace-nowrap">{e.note}</span>}<ArrowRight size={15} className={cn("shrink-0 text-ink-3 transition-opacity narrow:hidden", !e.note && "ml-auto", i !== on && "opacity-0")} /></div></HighlightItem></li>))}
              {!shown.length && <li className="px-3 py-6 text-ink-3">Nothing has this name.</li>}</ul>
          </Highlight>
        </DialogPopup>
      </DialogPortal>
    </Dialog>
  );
}
