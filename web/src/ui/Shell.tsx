import { useEffect, useRef, useState, type ReactNode } from "react";
import type { Project } from "../types";
import { cn } from "../kit/cn";
import { DropdownMenu } from "../kit/affectui/dropdown-menu";
import { Dialog, DialogBackdrop, DialogPopup, DialogPortal, DialogTitle } from "../kit/animate-ui/dialog";
import { Highlight, HighlightItem } from "../kit/animate-ui/highlight";
import { getPeople, MOCK, REPLAY, setPerson, signedIn, signOut, type Session } from "../lib/api";
import { isZero } from "../lib/format";
import { go, href, SITE, type Route, type Tab } from "../lib/router";
import { Avatar } from "./Avatar";
import { IconButton, Key, Tooltip, useNarrow } from "./bits";
import { BookOpenText, CaretUpDown, ChartLineUp, ChatText, ClockCounterClockwise, Compass, Files, Flask, Gear, Info, Lightning, List, MagnifyingGlass, MapPin, PaperPlaneTilt, Question, Receipt, SidebarSimple, SignOut, Target, X } from "./icons";
import { APPLE } from "./Keys";
import { Line, Money } from "./Money";
import { startTour } from "./Tour";

type Icon = typeof Files;
/** The way of a bill, in order, and what can be done beside it. */
export const TABS: [Tab, string, Icon][] = [["file", "Papers", BookOpenText], ["bill", "Result", Receipt], ["questions", "Questions for you", Question], ["send", "Send the answer", PaperPlaneTilt], ["ask", "Ask the papers", ChatText], ["site", "Check at the site", MapPin], ["record", "History", ClockCounterClockwise]];
const WAY = 4;

export const Mark = ({ size = 22 }: { size?: number }) => <svg viewBox="0 0 28 24" width={size} height={(size * 24) / 28} fill="none" stroke="currentColor" strokeWidth="2.6" strokeLinecap="round" className="shrink-0 text-tie" aria-hidden="true"><path d="M5 4v16M11 4v16M17 4v16M23 4v16M1.5 18 26.5 6" /></svg>;

export function useTheme() {
  const [theme, set] = useState(() => localStorage.getItem("milaan.theme") ?? "light");
  useEffect(() => { document.documentElement.dataset.theme = theme; localStorage.setItem("milaan.theme", theme); }, [theme]);
  return [theme, () => set((t) => (t === "light" ? "dark" : "light"))] as const;
}

interface Props { route: Route; project?: Project; waiting?: number; person: Session; onPerson: () => void; theme: string; flip: () => void; find: () => void; children: ReactNode }

export function Shell({ route, project, waiting, person, onPerson, theme, flip, find, children }: Props) {
  const narrow = useNarrow(), [folded, setFolded] = useState(() => (localStorage.getItem("milaan.side") ?? (innerWidth < 1200 ? "small" : "")) === "small"), small = folded && !narrow, id = route.project;
  const [open, setOpen] = useState(false), kept = useRef(true);
  const fold = () => setFolded((s) => { localStorage.setItem("milaan.side", s ? "wide" : "small"); return !s; });
  // A choice in the drawer closes it. The search and the tour take the cursor themselves.
  const shut = (back = true) => { kept.current = back; setOpen(false); };
  useEffect(() => { if (!narrow) setOpen(false); }, [narrow]);
  useEffect(() => { const f = () => setOpen(false); addEventListener("hashchange", f); return () => removeEventListener("hashchange", f); }, []);
  const money = id && project && !isZero(project.claimed);
  const at = route.name === "project" ? (route.page ? "file" : route.tab) : route.name;
  const row = (key: string, to: string, word: string, Icon: Icon, end?: ReactNode) => {
    const on = at === key, link = (
      <a href={to} onClick={() => shut()} aria-current={on ? "page" : undefined} className={cn("relative z-1 flex h-8 items-center gap-2.5 rounded-lg px-2.5 text-[13.5px] font-medium transition-colors touch:h-11", on ? "text-ink" : "text-ink-2 hover:bg-hover hover:text-ink")}>
        <Icon size={18} weight={on ? "fill" : "regular"} className={cn("shrink-0", on ? "text-tie" : "text-ink-3")} aria-hidden="true" /><span className={small ? "sr-only" : "truncate"}>{word}</span>{end && <span className={small ? "sr-only" : "ml-auto"}>{end}</span>}
      </a>);
    return <HighlightItem key={key} value={key} className="rounded-lg">{small ? <Tooltip content={word} side="right">{link}</Tooltip> : link}</HighlightItem>;
  };
  const home = <a href={href()} onClick={() => shut()} aria-label="Milaan, all bills" className="flex items-center gap-2.5 rounded-md touch:h-11"><Mark /><span className="text-[16px] font-semibold tracking-[-0.02em]">Milaan</span></a>;
  const recorded = REPLAY && !small && route.name !== "live" && <p className="px-2.5 text-[12.5px]/[17px] text-ink-3 narrow:pt-4 narrow:pb-6">This is a recording. Patram read these pages earlier, no page is being read now, and what you change stays in this browser.</p>;
  const side = <>
    <button type="button" onClick={() => { shut(false); find(); }} aria-label={small ? "Find anything" : undefined} className={cn("mb-3 flex h-8 shrink-0 items-center gap-2.5 rounded-lg px-2.5 text-[13.5px] text-ink-2 transition-colors hover:bg-hover hover:text-ink touch:h-11", !small && "bg-hover")}><MagnifyingGlass size={17} className="shrink-0" />{!small && <>Find<span className="ml-auto"><Key>{APPLE ? "⌘K" : "Ctrl K"}</Key></span></>}</button>
    {/* In a low window only the list scrolls. The tour and the person stay in sight. */}
    <div className="-mx-2.5 min-h-0 flex-1 overflow-y-auto px-2.5 narrow:[mask-image:linear-gradient(#000_calc(100%-22px),transparent)]"><Highlight controlledItems value={at} click={false} className="inset-0 rounded-lg bg-press" transition={{ type: "spring", stiffness: 420, damping: 38 }}>
      <nav aria-label="Main" className="flex flex-col gap-0.5">{SITE && row("live", href("live"), "Live demo", Lightning)}{row("home", href(), "All bills", Files)}</nav>
      {id && <nav aria-label="This bill" className="mt-5 flex flex-col gap-0.5 narrow:mt-4">
        {!small && <p className="mb-1.5 line-clamp-2 px-2.5 text-[13px]/[18px] text-ink-3 narrow:line-clamp-none [@media(max-height:760px)_and_(min-width:900px)]:hidden">{project?.name}</p>}
        {TABS.slice(0, WAY).map(([t, word, Icon]) => row(t, href("p", id, t), word, Icon, t === "questions" && waiting ? <span className="num text-[13px] font-medium text-wait" aria-label={`, ${waiting} waiting`}>{waiting}</span> : undefined))}
        <span className="h-3 narrow:h-2" />{TABS.slice(WAY).map(([t, word, Icon]) => row(t, href("p", id, t), word, Icon))}</nav>}
      <nav aria-label={SITE ? "About Milaan" : "Your office"} className="mt-5 flex flex-col gap-0.5 narrow:mt-4">{!small && <p className="mb-1.5 px-2.5 text-[13px]/[18px] text-ink-3">{SITE ? "About Milaan" : "Your office"}</p>}{row("quality", href("quality"), "How accurate it is", ChartLineUp)}{row("spot", href("spot"), "Double-check it", Target)}{SITE ? row("research", href("research"), "How we know it works", Flask) : row("settings", href("settings"), "Settings", Gear)}</nav>
    </Highlight>{narrow && recorded}</div>
    <div className="flex shrink-0 flex-col gap-2 pt-2">
      {MOCK && !small && <p className="px-2.5 text-[12.5px] text-ink-3">Sample file, drawn for tests</p>}
      {(SITE || MOCK || !signedIn()) && <button type="button" data-tour="start" onClick={() => { shut(false); startTour(); }} aria-label={small ? "Take the tour" : undefined} className={cn("flex h-9 items-center gap-2.5 rounded-lg bg-tie-soft px-2.5 text-[13.5px] font-medium text-tie transition-colors hover:bg-tie-2 hover:text-white touch:h-11", small && "justify-center")}><Compass size={18} weight="fill" className="shrink-0" />{!small && "Take the tour"}</button>}
      {!narrow && recorded}
      <DropdownMenu side="top" align="start" width={300} aria-label="You and this screen" items={[
        ...(signedIn() ? [] : getPeople().map((p) => ({ label: `${p.name}, ${p.role === "engineer" ? "decides about money" : "reads the papers"}`, type: "radio" as const, checked: p.login === person.login, icon: <Avatar name={p.login} size={18} />, onSelect: () => { shut(); setPerson(p.login); onPerson(); } }))),
        { label: "Dark screen", type: "checkbox" as const, checked: theme === "dark", divider: !signedIn(), onSelect: () => { shut(); flip(); } }, { label: `Version ${project?.release ?? ""}`.trim(), icon: <Info size={17} />, onSelect: () => { shut(); go(...(SITE ? ["quality"] : ["settings", "machine"])); } },
        ...(signedIn() ? [{ label: "Sign out", icon: <SignOut size={17} />, divider: true, onSelect: () => void signOut() }] : [])]}
        trigger={({ triggerProps }) => <button type="button" {...triggerProps} aria-label={`Working as ${person.name}`} className={cn("flex h-10 items-center gap-2.5 rounded-[10px] text-left transition-colors hover:bg-hover touch:h-11", small ? "w-10 justify-center" : "w-[212px] px-2")}><Avatar name={person.login} />{!small && <><span className="truncate text-[13.5px] font-medium">{person.name}</span><CaretUpDown size={14} className="ml-auto shrink-0 text-ink-3" /></>}</button>} />
    </div>
  </>;
  return (
    <div className="app fixed inset-0 flex overflow-hidden narrow:flex-col">
      <a className="fixed top-2 left-2 z-50 -translate-y-20 rounded-lg bg-ink px-4 py-2 text-panel focus:translate-y-0" href="#main" onClick={(e) => { e.preventDefault(); document.getElementById("main")?.focus(); }}>Skip to the page</a>
      {narrow ? <>
        <header className="noprint shrink-0 bg-panel shadow-card">
          <div className="flex min-h-14 items-center gap-1.5 py-1 pr-4 pl-1.5"><IconButton label="Open the menu" aria-expanded={open} onClick={() => { kept.current = true; setOpen(true); }}><List size={22} /></IconButton>
            {id ? <div className="min-w-0"><p className="line-clamp-2 text-[15px]/[18px] font-semibold tracking-[-0.01em]">{project?.name}</p>{!!money && <Money of={project!} short />}</div> : home}</div>
          {!!money && <Line of={project!} className="h-[4px] gap-[2px]" />}
        </header>
        <Dialog open={open} onOpenChange={(o: boolean) => (o ? setOpen(true) : shut())}><DialogPortal><DialogBackdrop className="fixed inset-0 z-40 bg-black/35" />
          <DialogPopup finalFocus={() => kept.current} className="fixed inset-y-0 left-0 z-50 flex w-[min(320px,calc(100vw-56px))] flex-col bg-canvas px-2.5 pt-1.5 pb-2.5 shadow-float outline-none" initial={{ x: "-100%" }} animate={{ x: 0 }} exit={{ x: "-100%" }} transition={{ type: "spring", bounce: 0, duration: 0.32 }}>
            <DialogTitle className="sr-only">Menu</DialogTitle>
            <div className="mb-1.5 flex shrink-0 items-center justify-between pl-2.5">{home}<IconButton label="Close the menu" onClick={() => shut()}><X size={18} /></IconButton></div>
            {side}</DialogPopup></DialogPortal></Dialog>
      </> : (
        <aside aria-label="Milaan" className={cn("noprint flex shrink-0 flex-col px-2.5 pt-3 pb-2.5 transition-[width] duration-300 ease-out-soft", small ? "w-[60px] touch:w-[64px]" : "w-[232px]")}>
          <div className={cn("mb-3 flex h-8 shrink-0 items-center touch:h-11", small ? "justify-center" : "justify-between pl-2.5")}>
            {!small && home}
            <IconButton label={small ? "Open the side bar" : "Close the side bar"} side="right" onClick={fold}><SidebarSimple size={18} /></IconButton>
          </div>
          {side}
        </aside>)}
      <div className="my-2 mr-2 flex min-w-0 flex-1 flex-col overflow-hidden rounded-[14px] bg-panel shadow-card narrow:m-0 narrow:min-h-0 narrow:rounded-none narrow:shadow-none">
        {!narrow && project && route.name === "project" && !(route.tab === "bill" && !route.id && !route.page) && (
          <section aria-label="Money in this bill" data-tour="money" className="noprint shrink-0 px-7 pt-3.5 pb-3">
            <div className="mb-2.5 flex items-end justify-between gap-10"><p className="min-w-0 truncate text-[15px] font-semibold tracking-[-0.01em]" title={project.name}>{project.name}</p><Money of={project} /></div>
            <Line of={project} />
          </section>
        )}
        <main id="main" tabIndex={-1} className="relative min-h-0 flex-1 overflow-auto outline-none">{children}</main>
      </div>
    </div>
  );
}

/** The heading of a screen: its name, one plain sentence on what it is for, and what can be done here. */
export const Head = ({ title, children, note }: { title: ReactNode; children?: ReactNode; note?: ReactNode }) => <div className="flex flex-wrap items-start gap-x-8 gap-y-3 px-7 pt-5 pb-6 narrow:px-4 narrow:pt-4 narrow:pb-5"><div className="min-w-0 max-w-[680px]"><h1 className="title">{title}</h1>{note && <p className="mt-1 text-pretty text-[14.5px]/[21px] text-ink-2">{note}</p>}</div>{children && <div className="ml-auto flex items-center gap-2.5 pt-0.5 narrow:ml-0 narrow:w-full narrow:flex-wrap">{children}</div>}</div>;
