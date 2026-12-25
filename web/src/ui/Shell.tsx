import { useEffect, useState, type ReactNode } from "react";
import type { Project } from "../types";
import { cn } from "../kit/cn";
import { DropdownMenu } from "../kit/affectui/dropdown-menu";
import { Highlight, HighlightItem } from "../kit/animate-ui/highlight";
import { getPeople, MOCK, setPerson, signedIn, signOut, type Session } from "../lib/api";
import { go, href, type Route, type Tab } from "../lib/router";
import { Avatar } from "./Avatar";
import { IconButton, Key, Tooltip } from "./bits";
import { BookOpenText, CaretUpDown, ChartLineUp, ChatText, ClockCounterClockwise, Files, Info, MagnifyingGlass, MapPin, PaperPlaneTilt, Question, Receipt, SidebarSimple, SignOut, Target } from "./icons";
import { Line, Money } from "./Money";

type Icon = typeof Files;
export const TABS: [Tab, string, Icon][] = [["file", "Papers", BookOpenText], ["bill", "Bill", Receipt], ["questions", "Questions", Question], ["ask", "Ask the file", ChatText], ["site", "Site check", MapPin], ["send", "Send out", PaperPlaneTilt], ["record", "Record", ClockCounterClockwise]];

export const Mark = ({ size = 22 }: { size?: number }) => <svg viewBox="0 0 28 24" width={size} height={(size * 24) / 28} fill="none" stroke="currentColor" strokeWidth="2.6" strokeLinecap="round" className="shrink-0 text-tie" aria-hidden="true"><path d="M5 4v16M11 4v16M17 4v16M23 4v16M1.5 18 26.5 6" /></svg>;

export function useTheme() {
  const [theme, set] = useState(() => localStorage.getItem("milaan.theme") ?? "light");
  useEffect(() => { document.documentElement.dataset.theme = theme; localStorage.setItem("milaan.theme", theme); }, [theme]);
  return [theme, () => set((t) => (t === "light" ? "dark" : "light"))] as const;
}

interface Props { route: Route; project?: Project; waiting?: number; person: Session; onPerson: () => void; theme: string; flip: () => void; find: () => void; children: ReactNode }

export function Shell({ route, project, waiting, person, onPerson, theme, flip, find, children }: Props) {
  const [small, setSmall] = useState(() => (localStorage.getItem("milaan.side") ?? (innerWidth < 1200 ? "small" : "")) === "small"), id = route.project;
  const fold = () => setSmall((s) => { localStorage.setItem("milaan.side", s ? "wide" : "small"); return !s; });
  const at = route.name === "project" ? (route.page ? "file" : route.tab) : route.name;
  const row = (key: string, to: string, word: string, Icon: Icon, end?: ReactNode) => {
    const on = at === key, link = (
      <a href={to} aria-current={on ? "page" : undefined} className={cn("flex h-8 items-center gap-2.5 rounded-lg px-2.5 text-[13.5px] font-medium transition-colors", on ? "text-ink" : "text-ink-2 hover:bg-hover hover:text-ink")}>
        <Icon size={18} weight={on ? "fill" : "regular"} className={cn("shrink-0", on ? "text-tie" : "text-ink-3")} aria-hidden="true" /><span className={small ? "sr-only" : "truncate"}>{word}</span>{end && <span className={small ? "sr-only" : "ml-auto"}>{end}</span>}
      </a>);
    return <HighlightItem key={key} value={key} className="rounded-lg">{small ? <Tooltip content={word} side="right">{link}</Tooltip> : link}</HighlightItem>;
  };
  return (
    <div className="app flex h-dvh overflow-hidden">
      <a className="fixed top-2 left-2 z-50 -translate-y-20 rounded-lg bg-ink px-4 py-2 text-panel focus:translate-y-0" href="#main" onClick={(e) => { e.preventDefault(); document.getElementById("main")?.focus(); }}>Skip to the page</a>
      <aside aria-label="Milaan" className={cn("noprint flex shrink-0 flex-col px-2.5 pt-3 pb-2.5 transition-[width] duration-300 ease-out-soft", small ? "w-[60px]" : "w-[232px]")}>
        <div className={cn("mb-3 flex h-8 items-center", small ? "justify-center" : "justify-between pl-2.5")}>
          {!small && <a href={href()} aria-label="Milaan, all files" className="flex items-center gap-2.5 rounded-md"><Mark /><span className="text-[16px] font-semibold tracking-[-0.02em]">Milaan</span></a>}
          <IconButton label={small ? "Open the side bar" : "Close the side bar"} side="right" onClick={fold}><SidebarSimple size={18} /></IconButton>
        </div>
        <button type="button" onClick={find} aria-label={small ? "Find anything" : undefined} className={cn("mb-3 flex h-8 items-center gap-2.5 rounded-lg px-2.5 text-[13.5px] text-ink-2 transition-colors hover:bg-hover hover:text-ink", !small && "bg-hover")}><MagnifyingGlass size={17} className="shrink-0" />{!small && <>Find<span className="ml-auto"><Key>⌘K</Key></span></>}</button>
        <Highlight controlledItems value={at} click={false} className="inset-0 rounded-lg bg-press" transition={{ type: "spring", stiffness: 420, damping: 38 }}>
          <nav aria-label="Main" className="flex flex-col gap-0.5">{row("home", href(), "Files", Files)}{row("spot", href("spot"), "Spot check", Target)}{row("quality", href("quality"), "Quality", ChartLineUp)}</nav>
          {id && <nav aria-label="This file" className="mt-6 flex flex-col gap-0.5">{TABS.map(([t, word, Icon]) => row(t, href("p", id, t), word, Icon, t === "questions" && waiting ? <span className="num text-[13px] font-medium text-wait" aria-label={`, ${waiting} waiting`}>{waiting}</span> : undefined))}</nav>}
        </Highlight>
        <div className="mt-auto flex flex-col gap-2">
          {MOCK && !small && <p className="px-2.5 text-[12.5px] text-ink-3">Sample file, drawn for tests</p>}
          <DropdownMenu side="top" align="start" width={216} aria-label="You and this screen" items={[
            ...(signedIn() ? [] : getPeople().map((p) => ({ label: p.name, type: "radio" as const, checked: p.login === person.login, icon: <Avatar name={p.login} size={18} />, onSelect: () => { setPerson(p.login); onPerson(); } }))),
            { label: "Dark screen", type: "checkbox" as const, checked: theme === "dark", divider: !signedIn(), onSelect: flip }, { label: `Release ${project?.release ?? ""}`.trim(), icon: <Info size={17} />, onSelect: () => go("quality") },
            ...(signedIn() ? [{ label: "Sign out", icon: <SignOut size={17} />, divider: true, onSelect: () => void signOut() }] : [])]}
            trigger={({ triggerProps }) => <button type="button" {...triggerProps} aria-label={`Working as ${person.name}`} className={cn("flex h-10 items-center gap-2.5 rounded-[10px] text-left transition-colors hover:bg-hover", small ? "w-10 justify-center" : "w-[212px] px-2")}><Avatar name={person.login} />{!small && <><span className="truncate text-[13.5px] font-medium">{person.name}</span><CaretUpDown size={14} className="ml-auto text-ink-3" /></>}</button>} />
        </div>
      </aside>
      <div className="my-2 mr-2 flex min-w-0 flex-1 flex-col overflow-hidden rounded-[14px] bg-panel shadow-card">
        {project && route.name === "project" && (
          <section aria-label="Money in this file" className="noprint shrink-0 px-7 pt-3.5 pb-3">
            <div className="mb-3 flex items-end justify-between gap-10"><p className="min-w-0 truncate text-[15px] font-semibold tracking-[-0.01em]" title={project.name}>{project.name}</p><Money of={project} /></div>
            <Line of={project} />
          </section>
        )}
        <main id="main" tabIndex={-1} className="relative min-h-0 flex-1 overflow-auto outline-none">{children}</main>
      </div>
    </div>
  );
}

/** The heading row of a screen: its name, and what can be done here. */
export const Head = ({ title, children, note }: { title: ReactNode; children?: ReactNode; note?: ReactNode }) => <div className="flex min-h-[72px] flex-wrap items-center gap-x-5 gap-y-3 px-7 py-4"><h1 className="title">{title}</h1>{note && <p className="text-[14px] text-ink-3">{note}</p>}{children && <div className="ml-auto flex items-center gap-2.5">{children}</div>}</div>;
