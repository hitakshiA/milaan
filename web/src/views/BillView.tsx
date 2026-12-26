import { useEffect, useMemo, useRef, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import type { BillLine, Project, Result, Row } from "../types";
import { cn } from "../kit/cn";
import { api, REPLAY } from "../lib/api";
import { add, amount, cmp, count, isZero, minus, qty, share } from "../lib/format";
import { href } from "../lib/router";
import { useLoad } from "../lib/store";
import { clash, DECISION, KEPT, RESULT, RESULT_HELP, unit, why } from "../lib/words";
import { Avatar } from "../ui/Avatar";
import { Button, Empty, Failed, Glyph, Loading, ResultMark, useKeys } from "../ui/bits";
import { asksMoney, BILL, freight, gapsOf, keptBack, lineName, lineTag, nameOf, pageShort, resultOf, unitWords } from "../ui/file";
import { CaretDown, CaretRight, MagnifyingGlass, UserCheck } from "../ui/icons";
import { parts, Rolling, TONE, whole as money, type Totals } from "../ui/Money";
import { Leaves } from "../ui/Ink";
import { Open } from "../ui/Open";
import { Tally } from "../ui/Tally";

export const ORDER: Result[] = ["hold", "ask", "cannot_check", "note", "pass"];
export const difference = (l: BillLine) => (l.claimed_amount !== null && l.payable_amount !== null ? minus(l.claimed_amount, l.payable_amount) : null);
const byItem = (a: BillLine, b: BillLine) => a.item_no.localeCompare(b.item_no, "en", { numeric: true });
const bySize = (a: BillLine, b: BillLine) => cmp(b.claimed_amount ?? "0", a.claimed_amount ?? "0") || byItem(a, b);
const same = (r: Result): Result => (r === "note" ? "pass" : r);
/** Where a bill stands, in words that hold for every bill: how many of the numbers were settled without a person, and what the rest of the money waits for. Item numbers and empty boxes are not counted. Without the papers only the money can be told. One answer of a person also proves the numbers around it, so after the first one nothing is called settled without a person. */
export const standing = (of: Totals & { unsure_lines?: number }, questions = 0, project?: Project) => {
  const all = (project?.papers ?? []).flatMap((p) => p.rows.flatMap((r) => Object.entries(r.figures).flatMap(([k, f]) => (k === "item_no" || f.state === "blank" || f.state === "paper_missing" || (f.state === "accept" && !/\d/.test(f.text ?? "")) ? [] : [f])))), n = all.length;
  const settled = all.filter((f) => f.state === "accept"), k = settled.length, by = settled.filter((f) => f.read_by === "person" || f.proofs.some((x) => x.kind === "person")).length, part = Math.min(99, Math.round((k / n) * 100)), pc = k < n && part ? ` (${part}%)` : "", left = (r: Result) => parts(of).find(([x]) => x === r)?.[2] ?? "0", ask = left("ask"), paper = left("cannot_check"), todo = count(questions, "question");
  const done = !n ? "" : by ? `${k === n ? `All ${n}` : `${k} of the ${n}`} numbers in the tables of these papers are settled${pc}, ${by} of them because a person read ${by === 1 ? "it" : "them"}.` : `Milaan settled ${k === n ? "every number" : `${k} of the ${n} numbers`} in the tables of these papers${pc} without asking a person.`;
  const rest = [cmp(ask, "0") > 0 && `Rs\u00a0${money(ask)} still waits for a person${questions ? `, who has ${todo} to answer` : ""}`, cmp(paper, "0") > 0 && `Rs\u00a0${money(paper)} waits for proof that was not found in the pile`].filter(Boolean).join(", and ");
  return [done, rest ? `${cmp(ask, "0") > 0 && k < n ? "One unclear number keeps a whole line of the bill waiting, so " : ""}${rest}.` : questions ? `${todo} still ${questions === 1 ? "waits" : "wait"} for a person.` : of.unsure_lines ? "" : "No money waits for an unclear number or a missing paper."].filter(Boolean).join(" ");
};
/** What each part of the money means, and what follows from it. */
const NEXT: Record<string, (p: Project, n: number) => [string, string, string] | null> = {
  ask: (p, n) => (n ? ["Read the handwriting", p.id, "questions"] : null), cannot_check: (p) => ["Add the missing page", p.id, "file"], hold: () => null, kept: () => null, pass: () => null,
};
const EMPTY = "none", APPROVED = "approved", KEEP = "kept", approved = (l: BillLine) => l.decision === "accepted_with_reason";

/** The answer: how much to pay, how much not, and why. Then every line of the bill under the same four words. */
export function BillView({ project, questions = 0 }: { project: Project; questions?: number }) {
  const load = useLoad(`bill:${project.id}`, () => api.bill(project.id)), [text, setText] = useState(""), [peeked, setPeeked] = useState<string | null>(null), [open, setOpen] = useState<Record<string, boolean>>({});
  const find = useRef<HTMLInputElement>(null), body = useRef<HTMLDivElement>(null), wait = useRef(0), lines = load.data?.lines, f = freight(project);
  const whole = load.data?.checks.filter((c) => !c.line_id) ?? [];
  const groups = useMemo(() => {
    const q = text.trim().toLowerCase(), hit = (lines ?? []).filter((l) => !q || `${l.item_no} ${l.description} ${l.reason}`.toLowerCase().includes(q)), used = hit.filter(asksMoney);
    const by = (["hold", "ask", "cannot_check", "pass"] as Result[]).map((r): [string, BillLine[]] => [r, used.filter((l) => same(resultOf(l)) === r && !approved(l) && !keptBack(l)).sort(bySize)]);
    // An engineer approved these against the papers, so they are neither on hold nor backed.
    by.splice(-1, 0, [APPROVED, used.filter(approved).sort(bySize)]);
    // No paper contradicts these. An engineer keeps the money back until something is settled, so they do not stand among the mistakes.
    by.splice(1, 0, [KEEP, used.filter(keptBack).sort(bySize)]);
    return [...by, [EMPTY, hit.filter((l) => !asksMoney(l)).sort(byItem)] as [string, BillLine[]]].filter(([, ls]) => ls.length);
  }, [lines, text]);
  const isOpen = (k: string) => open[k] ?? (k !== EMPTY || !!text), shown = groups.flatMap(([k, ls]) => (isOpen(k) ? ls : []));

  const links = () => [...(body.current?.querySelectorAll<HTMLAnchorElement>("a.cover[data-line]") ?? [])];
  const step = (by: number) => (e: KeyboardEvent) => { const all = links(), i = all.indexOf(document.activeElement as HTMLAnchorElement); e.preventDefault(); (all[i < 0 ? (by > 0 ? 0 : all.length - 1) : Math.max(0, Math.min(all.length - 1, i + by))])?.focus(); };
  useKeys({ ArrowDown: step(1), ArrowUp: step(-1), "/": (e) => { e.preventDefault(); find.current?.focus(); }, Escape: () => { setText(""); (document.activeElement as HTMLElement)?.blur(); } });
  // Coming back from a proof puts the keyboard on the same line.
  const ready = !!lines;
  useEffect(() => { const last = sessionStorage.getItem("milaan.line"); if (ready && last) { sessionStorage.removeItem("milaan.line"); links().find((a) => a.dataset.line === last)?.focus(); } }, [ready]);
  const look = (id: string, now = false) => { clearTimeout(wait.current); wait.current = window.setTimeout(() => setPeeked(id), now ? 0 : 130); };

  if (load.error && !lines) return <Failed load={load} what="The bill" />;
  if (!lines) return <Loading what="bill" rows={11} />;
  const bill = project.checklist.find((c) => BILL.includes(c.kind));
  if (!lines.length) return bill?.state === "paper_missing"
    ? <Empty missing title="There is no bill in this pile yet">{project.papers.length ? <><p>No page was recognised as the bill. If it is among the papers already, say which one it is. Otherwise add it.</p><Button variant="primary" href={href("p", project.id, "file")}>{project.papers.some((p) => p.kind === "other") ? "Say which paper is the bill" : "See the papers"}</Button></> : <><p>Add the bill, and Milaan compares every line of it with the other papers.</p><Button variant="primary" href={href("p", project.id, "file")}>Add papers</Button></>}</Empty>
    : <Empty title="No result yet"><p>The result appears here when the papers have been read.</p><Button href={href("p", project.id, "file")}>Watch the reading</Button></Empty>;
  // An amount approved against the papers counts as paid, so the green part says how much of it that is.
  const over = add(...lines.filter(approved).map((l) => (l.payable_amount === null ? l.claimed_amount : minus(l.claimed_amount ?? "0", minus(l.payable_amount, l.waiting_amount ?? "0")))));
  // Decisions and questions have their own place on this screen. These have no line of their own, so they are told at the top.
  const loose = gapsOf(project).filter((g) => !["undecided", "questions", "reading", "no_bill"].includes(g.kind)), blind = loose.some((g) => g.kind === "no_amounts");
  const at = shown.find((l) => l.id === peeked) ?? shown[0], sums = parts(project).filter(([, , v]) => !isZero(v)), jump = (r: string) => { setOpen((o) => ({ ...o, [r]: true })); requestAnimationFrame(() => document.getElementById(`g-${r}`)?.scrollIntoView({ block: "start", behavior: "smooth" })); };
  return (
    <>
      <section aria-labelledby="answer" className="px-7 pt-6 pb-8 narrow:px-4 narrow:pt-4 narrow:pb-6">
        <p className="text-[14.5px] text-ink-2 narrow:hidden">{project.name}</p>
        <h1 id="answer" data-tour="answer" className="mt-1 w-fit text-[34px]/[42px] font-semibold tracking-[-0.03em] narrow:mt-0 narrow:text-[27px]/[34px]">{isZero(project.payable) ? "Nothing is proved yet" : <>The papers back Rs <Rolling>{money(project.payable)}</Rolling></>}</h1>
        <p className="mt-1 max-w-[760px] text-[15px]/[23px] text-ink-2">{blind ? <>It is not known yet what the {f ? "transporter" : "contractor"} asks for, because no amount was found on the bill.</> : <>The {f ? "transporter" : "contractor"} asks for Rs {money(project.claimed)}.</>} Milaan compared every line with the other papers. An engineer decides what is paid.{project.unsure_lines ? ` The amounts on ${count(project.unsure_lines, "more line")}, about Rs ${money(project.unsure ?? "0")}, are read but not confirmed, so they are not in this sum yet.` : ""}</p>
        <p className="mt-2 max-w-[760px] text-[15px]/[23px] text-ink-2">{standing(project, questions, project)}</p>
        {!!loose.length && <section aria-label="Still open on these papers" className="mt-5 max-w-[860px] rounded-[14px] bg-wait-soft px-4 py-3"><h2 className="mb-1 text-[14.5px] font-semibold">Still open on these papers</h2><Open project={project} gaps={loose} /></section>}
        <div data-tour="parts" className="mt-6">
          <div className="flex h-[14px] w-full gap-[3px]" aria-hidden="true">{sums.map(([r, , v]) => <motion.i key={r} layout transition={{ type: "spring", bounce: 0, duration: 0.7 }} className={cn("block h-full min-w-[6px] rounded-[4px]", TONE[r])} style={{ width: `${share(v, project.claimed)}%` }} />)}</div>
          <ul className="mt-5 grid grid-cols-[repeat(auto-fit,minmax(224px,1fr))] gap-x-8 gap-y-6">{sums.map(([r, word, v]) => { const next = NEXT[r]?.(project, questions); return (
            <li key={r} data-part={r} className="flex flex-col items-start"><button type="button" onClick={() => jump(r)} className="group/p text-left"><span className="flex items-center gap-1.5 text-[14.5px] font-medium"><Glyph result={r} />{word}<CaretDown size={13} className="text-ink-3 opacity-0 transition-opacity group-hover/p:opacity-100 touch:opacity-100" /></span><span className="num mt-1 block text-[23px]/[30px] font-semibold tracking-[-0.025em]">Rs <Rolling>{amount(v)}</Rolling></span></button>
              <p className="mt-0.5 max-w-[30ch] text-[14px]/[20px] text-ink-2">{r === "pass" && !isZero(over) ? `Every paper says the same, except for Rs ${money(over)} that an engineer approved with a reason.` : r === "kept" ? KEPT[1] : RESULT_HELP[r]}</p>{next && <Button className="mt-3" variant={r === "ask" ? "primary" : "secondary"} href={href("p", next[1], next[2])}>{next[0]}</Button>}</li>); })}</ul>
        </div>
      </section>
      <div ref={body} className="grid grid-cols-[minmax(0,1fr)] items-start gap-8 border-t border-line px-7 pt-5 pb-14 narrow:px-4 min-[1360px]:grid-cols-[minmax(0,1fr)_384px]">
        <div className="min-w-0">
          <div className="mb-2 flex items-center justify-between gap-6 narrow:flex-wrap narrow:gap-y-2"><h2 className="text-[17px]/[24px] font-semibold tracking-[-0.014em]">Every line of the bill</h2>
            <label className="relative flex items-center narrow:w-full"><span className="sr-only">Find a line</span><MagnifyingGlass size={16} className="absolute left-3 text-ink-3" /><input ref={find} type="search" value={text} onChange={(e) => setText(e.target.value)} placeholder="Find a line" className="field h-[34px] w-[200px] pl-9 narrow:w-full" /></label></div>
          {!!shown.length && <p className="grid grid-cols-[34px_minmax(0,1fr)_auto_14px] gap-x-3 pt-2 narrow:grid-cols-[34px_minmax(0,1fr)_auto] text-[13px] text-ink-3"><span className="-ml-3 pl-3 text-right">{f ? "Line" : "Item"}</span><span>Work</span><span>Billed, Rs</span></p>}
          {groups.map(([k, ls]) => { const r = k === EMPTY || k === APPROVED ? null : k === KEEP ? "kept" as const : (k as Result), on = isOpen(k), [word, help] = r === "kept" ? KEPT : r ? [RESULT[r], RESULT_HELP[r]] : k === APPROVED ? ["Approved by an engineer", `The papers do not settle ${ls.length === 1 ? "it, so the reason is" : "them, so the reasons are"} written down.`] : blind ? ["No amount found", `Rows of the bill without an amount beside them.`] : ["Nothing asked", `The bill asks no money for ${ls.length === 1 ? "it" : "them"}, so there is nothing to decide.`]; return (
            <section key={k} id={`g-${k}`} className="scroll-mt-3 pt-3" aria-label={word}>
              <button type="button" aria-expanded={on} onClick={() => setOpen((o) => ({ ...o, [k]: !on }))} className="-mx-3 flex w-[calc(100%+24px)] items-center gap-2 rounded-[10px] px-3 py-2 text-left text-[14.5px] hover:bg-hover touch:min-h-11 narrow:flex-wrap narrow:gap-y-0.5">
                {r ? <Glyph result={r} size={17} /> : k === APPROVED ? <UserCheck size={17} weight="fill" className="shrink-0 text-tie" /> : <i className="size-2 rounded-full bg-line-2" />}<b className="font-semibold whitespace-nowrap">{word}</b><span className="truncate text-ink-3 narrow:order-last narrow:basis-full narrow:whitespace-normal">{help}</span><span className="num ml-auto pl-4 text-ink-3">{count(ls.length, "line")}</span><CaretDown size={14} className={cn("shrink-0 text-ink-3 transition-transform", !on && "-rotate-90")} /></button>
              {on && <ul>{ls.map((l) => <Line key={l.id} l={l} project={project} on={l.id === at?.id} look={look} />)}</ul>}
            </section>); })}
          {!shown.length && !!text && <Empty title={`No line has "${text}" in it`}><Button onClick={() => setText("")}>Show all {count(lines.length, "line")}</Button></Empty>}
          {!!whole.length && !text && (
            <section className="mt-9" aria-labelledby="whole"><h2 id="whole" className="mb-1.5 text-[17px]/[24px] font-semibold tracking-[-0.014em]">The bill as a whole</h2>
              <ul>{whole.map((c) => <li key={c.id} className="relative -mx-3 grid grid-cols-[17px_minmax(0,1fr)_auto] items-center gap-x-3 rounded-[10px] px-3 py-2.5 hover:bg-hover"><Glyph result={c.result} size={17} /><span className="min-w-0"><a className="cover font-medium" href={href("p", project.id, "bill", "whole", c.id)}>{c.title}</a><span className="block truncate text-[13.5px] text-ink-3 narrow:whitespace-normal">{c.steps.at(-1)}</span></span><CaretRight size={14} className="text-ink-3" /></li>)}</ul>
            </section>
          )}
        </div>
        {at && <Peek key={project.id} line={at} project={project} />}
      </div>
    </>
  );
}

function Line({ l, project, on, look }: { l: BillLine; project: Project; on: boolean; look: (id: string, now?: boolean) => void }) {
  const d = difference(l), kept = keptBack(l), hold = l.result === "hold" && !approved(l) && d && !isZero(d);
  return (
    <li data-line={l.id} className={cn("relative -mx-3 grid grid-cols-[34px_minmax(0,1fr)_auto_14px] items-center gap-x-3 rounded-[10px] px-3 py-2.5 transition-colors narrow:grid-cols-[34px_minmax(0,1fr)_auto] narrow:items-start narrow:py-3", on ? "bg-hover narrow:bg-transparent" : "hover:bg-hover")} onPointerEnter={() => look(l.id)}>
      <span className="num self-start pt-px text-right text-[13.5px]/[20px] text-ink-3">{l.item_no}</span>
      <span className="min-w-0"><a className="cover block truncate font-medium narrow:whitespace-normal" data-line={l.id} title={l.description || undefined} href={href("p", project.id, "bill", l.id)} onFocus={() => look(l.id, true)}>{lineName(project, l)}</a>
        <span className="flex items-center gap-1.5 truncate text-[13.5px] text-ink-3 narrow:mt-0.5 narrow:whitespace-normal">{l.decision ? <><Avatar name={l.decided_by ?? ""} size={15} />{DECISION[l.decision] ?? l.decision} by {nameOf(l.decided_by ?? "").replace(/^You$/, "you")}{kept && ` until this is settled: ${why(l.reason)}`}</> : why(l.reason)}</span></span>
      <span className="num text-right"><span className={cn("block font-semibold", hold && "text-hold")}>{hold ? `Hold ${amount(d)}` : l.claimed_amount === null && asksMoney(l) ? <span className="text-wait">Amount unclear</span> : amount(l.claimed_amount)}</span><span className="block text-[13.5px] text-ink-3">{qty(l.claimed_qty)} {unit(l.unit)}</span></span>
      <CaretRight size={14} className="text-ink-3 narrow:hidden" />
    </li>
  );
}

/** The pages behind the line under the pointer, so most lines never need opening. */
function Peek({ line, project }: { line: BillLine; project: Project }) {
  const load = useLoad(`line:${line.id}`, () => api.line(line.id)), ids = load.data ? Object.keys(load.data.pages).sort().join() : "", rows = useLoad<Row[]>(ids ? `rows:${ids}` : null, async () => (await Promise.all(ids.split(",").map((id) => api.page(id)))).flatMap((p) => p.rows));
  const check = [...(load.data?.checks ?? [])].sort((a, b) => ORDER.indexOf(a.result) - ORDER.indexOf(b.result) || cmp(b.rupees, a.rupees))[0];
  const units = clash(check), stories = useLoad(units && REPLAY && ids ? `reading:${ids}` : null, () => Promise.all(ids.split(",").map((id) => api.reading(id)))), used = check?.figures.flatMap((id) => load.data!.figures[id] ?? []) ?? [], words = units && !stories.loading ? unitWords(used, rows.data ?? [], stories.data) : [], shown = units ? words : used;
  return (
    <aside data-tour="peek" className="sticky top-4 hidden overflow-hidden rounded-[16px] bg-sunk min-[1360px]:block" aria-label={`${lineTag(project, line)} at a glance`}>
      <AnimatePresence mode="popLayout" initial={false}><motion.div key={line.id} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, transition: { duration: 0.08 } }} transition={{ duration: 0.22, ease: [0.22, 1, 0.36, 1] }} className="flex min-h-[330px] flex-col p-5">
        {approved(line) ? <p className="flex items-center gap-1.5 text-[14px] font-medium"><UserCheck size={17} weight="fill" className="shrink-0 text-tie" />Approved by {nameOf(line.decided_by ?? "").replace(/^You$/, "you")}</p> : keptBack(line) ? <p className="flex items-center gap-1.5 text-[14px] font-medium"><Glyph result="kept" />Held by {nameOf(line.decided_by ?? "").replace(/^You$/, "you")}</p> : <ResultMark result={resultOf(line)} className="text-[14px]" />}
        <h2 className="mt-1.5 text-[17px]/[23px] font-semibold tracking-[-0.014em]">{lineName(project, line)}</h2>
        <p className="mt-1 text-[14px]/[20px] text-ink-2">{clash(check) ? check!.steps[0] : check?.title ?? why(line.reason)}</p>
        {check && load.data ? <><div className="mt-4"><Tally check={check} figures={words.length ? words : used} pages={load.data.pages} rows={rows.data ?? []} project={project} /></div>
          <Leaves figures={shown} pages={load.data.pages} bad={check.result === "hold"} name={(p) => pageShort(project, p)} /></> : <div className="mt-5 flex flex-col gap-3"><span className="skeleton h-[52px] w-3/4" /><span className="skeleton h-5" /><span className="skeleton h-5 w-2/3" /></div>}
        <Button className="mt-5 self-start" href={href("p", project.id, "bill", line.id)} tabIndex={-1}>See why</Button>
      </motion.div></AnimatePresence>
    </aside>
  );
}
