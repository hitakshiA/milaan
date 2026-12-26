import type { Gap, Project } from "../types";
import { cn } from "../kit/cn";
import { href } from "../lib/router";
import { ArrowRight } from "./icons";

/** Where a person can close an open point, and what that is called. */
const way = (p: Project, g: Gap): [string, string] | null =>
  g.page_id ? ["Open the page", href("p", p.id, "page", g.page_id)] : g.line_id ? ["Open the line", href("p", p.id, "bill", g.line_id)]
  : g.kind === "questions" ? [g.n === 1 ? "Answer it" : "Answer them", href("p", p.id, "questions")] : g.kind === "unreadable" ? ["Look again", href("p", p.id, "questions")]
  : g.kind === "not_read" || g.kind === "no_bill" ? ["See the papers", href("p", p.id, "file")] : null;

/** What is still open on a bill, one point a line, each with the way to it. */
export function Open({ project, gaps, className }: { project: Project; gaps: Gap[]; className?: string }) {
  return (
    <ul className={cn("flex flex-col gap-1.5 text-[14.5px]/[21px]", className)} data-testid="open-points">{gaps.map((g, i) => { const to = way(project, g); return (
      <li key={`${g.kind}${i}`} className="flex items-baseline justify-between gap-6 narrow:flex-col narrow:gap-0"><span className="min-w-0">{g.text}</span>
        {to && <a href={to[1]} className="flex shrink-0 items-center gap-1.5 font-medium hover:underline touch:min-h-11">{to[0]}<ArrowRight size={14} /></a>}</li>); })}</ul>
  );
}
