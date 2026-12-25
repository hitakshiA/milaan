import { useEffect, useMemo, useRef, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import type { BillLine, Project, Result, Row } from "../types";
import { cn } from "../kit/cn";
import { SegmentedControl } from "../kit/affectui/segmented-control";
import { api } from "../lib/api";
import { add, amount, cmp, count, minus, qty, rs } from "../lib/format";
import { href } from "../lib/router";
import { useLoad } from "../lib/store";
import { DECISION } from "../lib/words";
import { Avatar } from "../ui/Avatar";
import { Button, Empty, Failed, Key, Loading, ResultMark, useKeys } from "../ui/bits";
import { BILL, freight, itemWord } from "../ui/file";
import { MagnifyingGlass } from "../ui/icons";
import { Head } from "../ui/Shell";
import { Tally } from "../ui/Tally";

export const ORDER: Result[] = ["hold", "ask", "cannot_check", "note", "pass"];
export const difference = (l: BillLine) => (l.claimed_amount !== null && l.payable_amount !== null ? minus(l.claimed_amount, l.payable_amount) : null);
const differ = (a: string | null, b: string | null) => a !== null && b !== null && cmp(a, b) !== 0;
const byItem = (a: BillLine, b: BillLine) => a.item_no.localeCompare(b.item_no, "en", { numeric: true });
const HEADING: Record<Result, string> = { hold: "The papers do not agree", ask: "A person has to read a figure", cannot_check: "A paper is missing", note: "Agrees, with a note", pass: "Every paper agrees" };

export function BillView({ project }: { project: Project }) {
  const load = useLoad(`bill:${project.id}`, () => api.bill(project.id)), [text, setText] = useState(""), [order, setOrder] = useState<"result" | "bill">("result"), [peeked, setPeeked] = useState<string | null>(null);
  const find = useRef<HTMLInputElement>(null), body = useRef<HTMLTableElement>(null), wait = useRef(0), lines = load.data?.lines, f = freight(project);
  const whole = (load.data?.checks ?? []).filter((c) => !c.line_id).sort((a, b) => ORDER.indexOf(a.result) - ORDER.indexOf(b.result));
  const groups = useMemo<[Result | null, BillLine[]][]>(() => {
    const q = text.trim().toLowerCase(), hit = (lines ?? []).filter((l) => !q || `${l.item_no} ${l.description} ${l.reason}`.toLowerCase().includes(q)).sort(byItem);
    return order === "bill" ? [[null, hit]] : ORDER.map((r): [Result, BillLine[]] => [r, hit.filter((l) => l.result === r).sort((a, b) => cmp(difference(b) ?? "0", difference(a) ?? "0") || byItem(a, b))]).filter(([, ls]) => ls.length);
  }, [lines, text, order]);
  const shown = groups.flatMap(([, ls]) => ls);

  const links = () => [...(body.current?.querySelectorAll<HTMLAnchorElement>("a.cover") ?? [])];
  const step = (by: number) => (e: KeyboardEvent) => { const all = links(), i = all.indexOf(document.activeElement as HTMLAnchorElement); e.preventDefault(); (all[i < 0 ? (by > 0 ? 0 : all.length - 1) : Math.max(0, Math.min(all.length - 1, i + by))])?.focus(); };
  useKeys({ ArrowDown: step(1), ArrowUp: step(-1), "/": (e) => { e.preventDefault(); find.current?.focus(); }, Escape: () => { setText(""); (document.activeElement as HTMLElement)?.blur(); } });
  // Coming back from a proof puts the keyboard on the same line.
  const ready = !!lines;
  useEffect(() => { const last = sessionStorage.getItem("milaan.line"); if (ready && last) links().find((a) => a.dataset.line === last)?.focus(); }, [ready]);
  const look = (id: string, now = false) => { clearTimeout(wait.current); wait.current = window.setTimeout(() => setPeeked(id), now ? 0 : 130); };

  if (load.error && !lines) return <Failed load={load} what="The bill" />;
  if (!lines) return <Loading what="bill" rows={11} />;
  const bill = project.checklist.find((c) => BILL.includes(c.kind));
  if (!lines.length) return bill?.state === "paper_missing"
    ? <Empty missing title="The bill to check is not in this file"><p>Add this bill, and Milaan compares every line with the other papers.</p><Button variant="primary" href={href("p", project.id, "file")}>Add papers</Button></Empty>
    : <Empty title="No bill lines yet"><p>Lines appear here when the papers have been read.</p><Button href={href("p", project.id, "file")}>See the reading</Button></Empty>;
  const at = shown.find((l) => l.id === peeked) ?? shown[0];
  return (
    <>
      <Head title={f ? "Freight bill" : "This bill"}>
        <label className="relative flex items-center"><span className="sr-only">Find a line</span><MagnifyingGlass size={16} className="absolute left-3 text-ink-3" /><input ref={find} type="search" value={text} onChange={(e) => setText(e.target.value)} placeholder="Find a line" className="field h-[34px] w-[210px] pr-8 pl-9 [&::-webkit-search-cancel-button]:hidden" /><span className="absolute right-2"><Key>/</Key></span></label>
        <SegmentedControl aria-label="Order of the lines" value={order} onChange={setOrder} options={[{ value: "result", label: "By result" }, { value: "bill", label: "As on the bill" }]} />
      </Head>
      <div className="grid grid-cols-[minmax(0,1fr)] items-start gap-6 px-7 pb-12 min-[1360px]:grid-cols-[minmax(0,1fr)_372px]">
        <div className="min-w-0">
          <table ref={body} className="w-full border-separate border-spacing-0 text-[14px]">
            <thead className="sticky top-0 z-10 bg-panel text-left text-[13px] text-ink-3 [&_th]:border-b [&_th]:border-line [&_th]:pb-2.5 [&_th]:font-medium [&_th]:whitespace-nowrap"><tr><th className="w-[74px] pl-3">{itemWord(project)}</th><th>Work</th><th className="pl-5 text-right">{f ? "Weight" : "Quantity"}</th><th className="pl-5 text-right">Rate Rs</th><th className="pl-5 text-right">Claimed Rs</th><th className="pr-3 pl-5 text-right">Difference Rs</th></tr></thead>
            {groups.map(([r, ls]) => (
              <tbody key={r ?? "all"}>
                {r && <tr><th scope="rowgroup" colSpan={4} className="pt-7 pb-2.5 pl-3 text-left text-[14px] font-semibold"><span className="flex items-center gap-2"><ResultMark result={r} word={false} />{HEADING[r]}<span className="font-normal text-ink-3">{count(ls.length, "line")}</span></span></th><td className="num pt-7 pb-2.5 pl-5 text-right text-ink-3">{amount(add(...ls.map((l) => l.claimed_amount)))}</td><td className={cn("num pt-7 pr-3 pb-2.5 pl-5 text-right font-semibold", r === "hold" && "text-hold")}>{r === "hold" ? amount(add(...ls.map(difference))) : ""}</td></tr>}
                {ls.map((l) => <Line key={l.id} l={l} project={project} on={l.id === at?.id} mark={!r} look={look} />)}
              </tbody>
            ))}
          </table>
          {!shown.length && <Empty title={`No line has "${text}" in it`}><Button onClick={() => setText("")}>Show all {count(lines.length, "line")}</Button></Empty>}
          {!!whole.length && (
            <section className="mt-12" aria-labelledby="whole"><h2 id="whole" className="mb-3 pl-3 text-[15px] font-semibold">Checks on the whole bill</h2>
              <ul>{whole.map((c) => <li key={c.id} className="relative flex items-center gap-3 rounded-[10px] px-3 py-3 hover:bg-hover"><ResultMark result={c.result} check word={false} /><a className="cover font-medium" href={href("p", project.id, "bill", "whole", c.id)}>{c.title}</a><span className="truncate text-ink-3">{c.steps.at(-1)}</span><span className="num ml-auto">{cmp(c.rupees, "0") ? rs(c.rupees) : ""}</span></li>)}</ul>
            </section>
          )}
        </div>
        {at && <Peek key={project.id} line={at} project={project} />}
      </div>
    </>
  );
}

/** One figure when the papers agree. Two when they do not: the bill's, and under it what the other paper says. */
function Pair({ mine, theirs, word, open, off }: { mine: string; theirs: string; word: string; open?: boolean; off: boolean }) {
  return <>{mine}{open ? <small className="block text-[13px] text-wait">{word} open</small> : off ? <small className="block text-[13px] font-medium text-hold" data-differs="true">{word} {theirs}</small> : null}</>;
}

function Line({ l, project, on, mark, look }: { l: BillLine; project: Project; on: boolean; mark: boolean; look: (id: string, now?: boolean) => void }) {
  const d = difference(l), f = freight(project), open = l.measured_qty === null || l.result === "ask", cell = cn("num py-3 pl-5 text-right align-top transition-colors", on ? "bg-hover" : "group-hover:bg-hover");
  return (
    <tr data-line={l.id} className="group relative" onPointerEnter={() => look(l.id)}>
      <td className={cn("num rounded-l-[10px] py-3 pl-3 align-top text-ink-2 transition-colors", on ? "bg-hover" : "group-hover:bg-hover")}><span className="flex items-center gap-2">{mark ? <ResultMark result={l.result} word={false} /> : <span className="result sr-only">{{ pass: "Pay", hold: "Hold", ask: "Ask", cannot_check: "Can't check", note: "Pay, with note" }[l.result]}</span>}{l.item_no}</span></td>
      <th scope="row" className={cn("py-3 text-left align-top font-normal transition-colors", on ? "bg-hover" : "group-hover:bg-hover")}><a className="cover line-clamp-2 font-medium" data-line={l.id} href={href("p", project.id, "bill", l.id)} onFocus={() => look(l.id, true)}>{l.description}</a>
        {(l.result !== "pass" || l.decision) && <span className="mt-0.5 flex items-center gap-1.5 text-[13.5px] text-ink-3">{l.decision ? <><Avatar name={l.decided_by ?? ""} size={15} />{DECISION[l.decision] ?? l.decision}. {l.reason}</> : l.reason}</span>}</th>
      <td className={cell}><Pair mine={`${qty(l.claimed_qty)} ${l.unit}`} theirs={qty(l.measured_qty)} word={f ? "receipt" : "book"} open={open} off={differ(l.claimed_qty, l.measured_qty)} /></td>
      <td className={cell}><Pair mine={amount(l.claimed_rate)} theirs={amount(l.agreed_rate)} word="agreed" off={differ(l.claimed_rate, l.agreed_rate)} /></td>
      <td className={cell}>{amount(l.claimed_amount)}</td>
      <td className={cn(cell, "rounded-r-[10px] pr-3", d && cmp(d, "0") !== 0 && "font-semibold text-hold")}>{d === null ? <span className="text-ink-3">{l.result === "cannot_check" ? "not known" : "open"}</span> : cmp(d, "0") === 0 ? <span className="text-ink-3">0.00</span> : amount(d)}</td>
    </tr>
  );
}

/** The ink behind the line under the pointer, so most lines never need opening. */
function Peek({ line, project }: { line: BillLine; project: Project }) {
  const load = useLoad(`line:${line.id}`, () => api.line(line.id)), ids = load.data ? Object.keys(load.data.pages).sort().join() : "", rows = useLoad<Row[]>(ids ? `rows:${ids}` : null, async () => (await Promise.all(ids.split(",").map((id) => api.page(id)))).flatMap((p) => p.rows));
  const check = [...(load.data?.checks ?? [])].sort((a, b) => ORDER.indexOf(a.result) - ORDER.indexOf(b.result) || cmp(b.rupees, a.rupees))[0], d = difference(line);
  return (
    <aside className="sticky top-1 hidden overflow-hidden rounded-[16px] bg-sunk min-[1360px]:block" aria-label={`${itemWord(project)} ${line.item_no} at a glance`}>
      <AnimatePresence mode="popLayout" initial={false}><motion.div key={line.id} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, transition: { duration: 0.08 } }} transition={{ duration: 0.22, ease: [0.22, 1, 0.36, 1] }} className="flex min-h-[330px] flex-col p-5">
        <p className="text-[13.5px] text-ink-3">{itemWord(project)} {line.item_no}</p>
        <h2 className="mt-0.5 text-[16px]/[22px] font-semibold tracking-[-0.012em]">{check?.title ?? line.reason}</h2>
        {check && load.data ? <><div className="mt-5"><Tally check={check} figures={check.figures.flatMap((id) => load.data!.figures[id] ?? [])} pages={load.data.pages} rows={rows.data ?? []} project={project} /></div>
          <ul className="mt-4 flex flex-col gap-1.5 text-[14px] text-ink-2">{check.steps.slice(0, 3).map((s, i) => <li key={i}>{s}</li>)}</ul></> : <div className="mt-5 flex flex-col gap-3"><span className="skeleton h-[52px] w-3/4" /><span className="skeleton h-5" /><span className="skeleton h-5 w-2/3" /></div>}
        <div className="mt-auto flex items-center justify-between pt-5"><p className="num text-[15px] font-semibold">{d && cmp(d, "0") ? <span className="text-hold">{rs(d)} too much</span> : rs(line.claimed_amount)}</p><Button href={href("p", project.id, "bill", line.id)} tabIndex={-1}>Open the proof</Button></div>
      </motion.div></AnimatePresence>
    </aside>
  );
}
