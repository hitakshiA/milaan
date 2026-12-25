import { useEffect, useMemo, useRef, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import type { BillLine, Check, Figure, Project, Row } from "../types";
import { cn } from "../kit/cn";
import { ResizableHandle, ResizablePanel, ResizablePanelGroup } from "../kit/affectui/resizable";
import { api, type LineProof, type Session } from "../lib/api";
import { amount, cmp, count, minus, qty, rs } from "../lib/format";
import { go, href } from "../lib/router";
import { peek, refresh, useLoad } from "../lib/store";
import { DECISION, fieldName, PROOF, SLIP } from "../lib/words";
import { Avatar } from "../ui/Avatar";
import { Button, Empty, Failed, Glyph, IconButton, Key, Loading, Problem, ResultMark, say, StateMark, useKeys } from "../ui/bits";
import { freight, itemWord, pageShort, pageTitle, reading, rowBox } from "../ui/file";
import { ArrowLeft, ArrowRight, CaretDown, CaretUp, LockSimple } from "../ui/icons";
import { Tally } from "../ui/Tally";
import { Thread } from "../ui/Thread";
import { Viewer, type Mark, type Tone } from "../ui/Viewer";
import { difference, ORDER } from "./BillView";

const quiet = (c: Check) => c.result === "pass";

export function Proof({ project, lineId, checkId, person }: { project: Project; lineId: string; checkId?: string; person: Session }) {
  const whole = lineId === "whole", room = useRef<HTMLDivElement>(null);
  const bill = useLoad(`bill:${project.id}`, () => api.bill(project.id));
  const proof = useLoad<LineProof>(whole ? (bill.data ? `line:whole:${checkId}` : null) : `line:${lineId}`, async () => (whole ? api.check(checkId!) : api.line(lineId)));
  const data = proof.data, ids = data ? Object.keys(data.pages).sort().join() : "";
  const rows = useLoad<Row[]>(ids ? `rows:${ids}` : null, async () => (await Promise.all(ids.split(",").map((id) => api.page(id)))).flatMap((p) => p.rows));
  const checks = useMemo(() => [...(data?.checks ?? [])].sort((a, b) => ORDER.indexOf(a.result) - ORDER.indexOf(b.result) || cmp(b.rupees, a.rupees)), [data]);
  const [picked, setPicked] = useState<string | null>(null), [figure, setFigure] = useState<string | null>(null), [agreed, setAgreed] = useState(false);
  const check = checks.find((c) => c.id === picked) ?? checks[0];
  const choose = (id: string) => { setPicked(id); setFigure(null); };

  const lines = bill.data?.lines ?? [], at = lines.findIndex((l) => l.id === lineId);
  const jump = (by: number) => { const l = lines[at + by]; if (l) go("p", project.id, "bill", l.id); };
  const back = () => { if (figure) return setFigure(null); go("p", project.id, "bill"); };
  useEffect(() => { if (!whole) sessionStorage.setItem("milaan.line", lineId); }, [lineId, whole]);
  const near = (by: number) => (e: KeyboardEvent) => { const i = checks.findIndex((c) => c.id === check?.id), to = checks[i + by]; if (to) { e.preventDefault(); if (quiet(to)) setAgreed(true); choose(to.id); } };
  useKeys({ Escape: back, "[": () => jump(-1), "]": () => jump(1), j: near(1), k: near(-1) });

  if (proof.error && !data) return <Failed load={proof} what="The proof" />;
  if (!data) return <Loading what="proof" rows={9} />;
  if (!check) return <Empty title="No check was run on this line"><Button href={href("p", project.id, "bill")}>Back to the bill</Button></Empty>;

  const used = check.figures.flatMap((id) => (data.figures[id] ? [data.figures[id]] : []));
  const slips = (check.result === "cannot_check" || quiet(check) ? [] : rows.data ?? []).filter((r) => r.slip !== "none" && Object.values(r.figures).some((f) => check.figures.includes(f.id)));
  const named = [...new Set(used.flatMap((f) => (f.box ? [f.box.page_id] : [])))].filter((id) => data.pages[id]);
  // Pages with a wrong row come first, then the order the check gives.
  const pageIds = [...named].sort((a, b) => Number(slips.some((r) => r.page_id === b)) - Number(slips.some((r) => r.page_id === a)));
  const chosen = figure ? data.figures[figure]?.box?.page_id : undefined;
  const shown = chosen && !pageIds.slice(0, 2).includes(chosen) ? [pageIds[0]!, chosen] : pageIds.slice(0, 2);
  // Where the paper itself has a wrong row, its figures lead and the rest stay in the background.
  const wrong = new Set(slips.flatMap((r) => Object.values(r.figures).map((f) => f.id)));
  const tone = (f: Figure): Tone => (f.state !== "accept" ? "open" : check.result === "hold" ? (wrong.size && used.length > 2 && !wrong.has(f.id) ? "plain" : "bad") : check.result === "pass" ? "good" : "plain");
  const mark = (f: Figure): Mark => ({ id: f.id, box: f.box!, tone: tone(f), label: `${fieldName(f.field)}: ${reading(f) ?? "open"}` });
  const missing = check.result === "cannot_check", { line } = data, tied = wrong.size && !slips.some((r) => r.slip === "copied_wrong") ? used.filter((f) => wrong.has(f.id)).map((f) => f.id) : used.map((f) => f.id);

  const detail = (
    <section className="px-5 pb-5" aria-label={`Proof: ${check.title}`} data-testid="proof-detail">
      <div data-knot={used.length ? "" : undefined}><Tally check={check} figures={used} pages={data.pages} rows={rows.data ?? []} project={project} pick={setFigure} active={figure} /></div>
      <ol className="mt-4 flex flex-col gap-1.5 text-[14.5px]/[21px]">{check.steps.map((s, i) => <li key={i} className={i === check.steps.length - 1 && check.steps.length > 1 ? "font-medium" : "text-ink-2"}>{s}</li>)}</ol>
      {slips.map((r) => <div className="mt-4 rounded-[10px] bg-hold-soft px-4 py-3" key={r.id}><h2 className="font-semibold text-hold">{SLIP[r.slip]} on the paper</h2><p>{r.slip_text}</p><p className="mt-1 text-[13.5px] text-ink-2">The written figure stays as it is. Milaan never changes it.</p></div>)}
      {!!used.length && <table className="mt-5 w-full border-separate border-spacing-0 text-[13.5px]/[19px]"><caption className="pb-1.5 text-left font-medium text-ink-3">Why each figure can be trusted</caption><tbody>{used.map((f) => (
        <tr key={f.id} data-on={f.id === figure} className={cn("relative", f.id === figure ? "bg-hover" : "hover:bg-hover")}>
          <th scope="row" className="border-t border-line py-2 pr-3 text-left align-top font-medium"><button type="button" className="cover text-left" onClick={() => setFigure(f.id === figure ? null : f.id)}>{fieldName(f.field)}</button><small className="block text-[12.5px] font-normal text-ink-3">{pageShort(project, f.box ? data.pages[f.box.page_id] : undefined)}</small></th>
          <td className="num border-t border-line py-2 pr-4 text-right align-top font-semibold">{reading(f) ?? "open"}</td>
          <td className="border-t border-line py-2 align-top text-ink-2">{f.state === "accept" ? <><b className="font-medium text-ink">{f.proofs[0] ? PROOF[f.proofs[0].kind] : "Accepted"}.</b> {f.proofs.map((p) => p.text).join(". ")}</> : <><StateMark state={f.state} /> {f.blocker}</>}</td>
        </tr>
      ))}</tbody></table>}
      {check.result === "ask" && <Button variant="primary" className="mt-5" href={href("p", project.id, "questions")}>Answer the question<ArrowRight size={15} weight="bold" /></Button>}
    </section>
  );
  const item = (c: Check) => { const on = c.id === check.id; return (
    <div key={c.id} className={cn("transition-colors", on && "bg-panel")}>
      <button type="button" aria-expanded={on} onClick={() => choose(c.id)} className={cn("flex w-full items-start gap-2.5 px-5 py-3 text-left text-[14.5px]/[21px]", on ? "font-semibold" : "text-ink-2 hover:bg-hover hover:text-ink")}><span className="grid h-[21px] place-items-center"><ResultMark result={c.result} word={false} check /></span><span>{c.title}</span><span className="num ml-auto pl-3">{cmp(c.rupees, "0") ? amount(c.rupees) : ""}</span></button>
      <AnimatePresence initial={false}>{on && <motion.div key="d" initial={{ height: 0, opacity: 0 }} animate={{ height: "auto", opacity: 1 }} exit={{ height: 0, opacity: 0 }} transition={{ type: "spring", bounce: 0, duration: 0.4 }} className="overflow-hidden">{detail}</motion.div>}</AnimatePresence>
    </div>); };
  const loud = checks.filter((c) => !quiet(c) || whole), calm = whole ? [] : checks.filter(quiet), openCalm = agreed || quiet(check);
  const share = shown.length === 2 ? 34 : 66;

  return (
    <div ref={room} className="proof absolute inset-0 border-t border-line">
      <ResizablePanelGroup key={shown.length} className="h-full">
        {shown.flatMap((id, n) => {
          const page = data.pages[id]!, here = used.filter((f) => f.box?.page_id === id), bands = (rows.data ?? []).filter((r) => r.page_id === id && here.some((f) => Object.values(r.figures).some((g) => g.id === f.id))).flatMap((r) => rowBox(r) ?? []);
          return [<ResizablePanel key={id} defaultSize={share} minSize={18}><Viewer page={page} title={pageTitle(project, page)} marks={here.map(mark)} rows={bands} lead={[...wrong]} active={figure} onPick={setFigure} /></ResizablePanel>, <ResizableHandle key={`${id}-h`} aria-label={n === shown.length - 1 ? "Width of the proof" : "Width of the pages"} />];
        })}
        {!shown.length && [<ResizablePanel key="none" defaultSize={66} minSize={18}><div className="h-full bg-desk"><Empty missing title={missing ? check.title : "This check has no page to show"}>{missing && <><p>Add the paper, and Milaan runs this check again.</p><Button href={href("p", project.id, "file")}>Add papers</Button></>}</Empty></div></ResizablePanel>, <ResizableHandle key="h" aria-label="Width of the proof" />]}
        <ResizablePanel defaultSize={shown.length === 2 ? 32 : 34} minSize={27}>
          <div className="flex h-full min-w-0 flex-col">
            <div className="min-h-0 flex-1 overflow-auto">
              <div className="flex h-11 items-center justify-between pr-2 pl-3"><a href={href("p", project.id, "bill")} className="flex h-8 items-center gap-2 rounded-lg px-2 text-[13.5px] font-medium text-ink-2 hover:bg-hover hover:text-ink"><ArrowLeft size={16} />Bill</a>
                {!whole && at >= 0 && <span className="flex items-center text-[13.5px] text-ink-3"><span className="num mr-1">{at + 1} of {lines.length}</span><IconButton label="Line before" shortcut="[" disabled={at === 0} onClick={() => jump(-1)}><CaretUp size={16} /></IconButton><IconButton label="Next line" shortcut="]" disabled={at === lines.length - 1} onClick={() => jump(1)}><CaretDown size={16} /></IconButton></span>}</div>
              {line ? <Summary line={line} project={project} /> : <h1 className="title px-5 pt-2 pb-5">Check on the whole bill</h1>}
              <div className="divide-y divide-line border-y border-line bg-sunk">{loud.map(item)}
                {!!calm.length && <button type="button" aria-expanded={openCalm} onClick={() => setAgreed(!openCalm)} className="flex w-full items-center gap-2.5 px-5 py-3 text-left text-[14.5px] text-ink-2 hover:bg-hover hover:text-ink"><Glyph result="pass" />{count(calm.length, "check")} {calm.length === 1 ? "agrees" : "agree"}<CaretDown size={15} className={cn("ml-auto transition-transform", openCalm && "rotate-180")} /></button>}
                {openCalm && calm.map(item)}</div>
              {pageIds.length > 2 && <div className="flex flex-wrap items-center gap-2 px-5 py-4 text-[13.5px] text-ink-3">Also used{pageIds.filter((id) => !shown.includes(id)).map((id) => <Button key={id} size="sm" onClick={() => setFigure(used.find((f) => f.box?.page_id === id)!.id)}>{pageShort(project, data.pages[id])}</Button>)}</div>}
            </div>
            {line && <Decide line={line} project={project} person={person} />}
          </div>
        </ResizablePanel>
      </ResizablePanelGroup>
      <Thread room={room} result={check.result} ids={tied} lead={figure} />
    </div>
  );
}

/** What the item is. City items run to half a page, so four lines show and the rest opens. */
function Work({ no, text }: { no: string; text: string }) {
  const [all, setAll] = useState(false), long = text.length > 170;
  return <><h1 className={cn("text-[18px]/[25px] font-semibold tracking-[-0.016em]", long && !all && "line-clamp-4")}><span className="mr-2 text-ink-3">{no}</span>{text}</h1>{long && <button type="button" className="mt-1 text-[13.5px] font-medium text-ink-2 underline decoration-line-2 underline-offset-3 hover:text-ink" aria-expanded={all} onClick={() => setAll(!all)}>{all ? "Show less" : "Show all of it"}</button>}</>;
}

function Summary({ line, project }: { line: BillLine; project: Project }) {
  const d = difference(line), f = freight(project), waits = line.waiting_amount ?? "0", off = (a: string | null, b: string | null) => a !== null && b !== null && cmp(a, b) !== 0, open = line.measured_qty === null || line.result === "ask", n = "num py-1.5 pl-4 text-right";
  return (
    <div className="px-5 pt-1 pb-5">
      <Work no={line.item_no} text={line.description} />
      <table className="against mt-4 w-full text-[14px]"><thead className="text-[13px] text-ink-3"><tr><th className="text-left font-medium"><ResultMark result={line.result} className="text-[14px]" /></th><th className="pl-4 text-right font-medium">{line.unit === "tonne" ? "Weight" : "Quantity"}, {line.unit}</th><th className="pl-4 text-right font-medium">Rate Rs</th><th className="pl-4 text-right font-medium">Amount Rs</th></tr></thead><tbody>
        <tr><th scope="row" className="text-left font-normal text-ink-2">This bill</th><td className={n}>{qty(line.claimed_qty)}</td><td className={n}>{amount(line.claimed_rate)}</td><td className={n}>{amount(line.claimed_amount)}</td></tr>
        <tr><th scope="row" className="text-left font-normal text-ink-2">{f ? "Receipt, contract" : "Other papers"}</th><td className={cn(n, open ? "text-wait" : off(line.claimed_qty, line.measured_qty) && "font-semibold text-hold")}>{open ? "open" : qty(line.measured_qty)}</td><td className={cn(n, off(line.claimed_rate, line.agreed_rate) && "font-semibold text-hold")}>{amount(line.agreed_rate)}</td><td className={n}>{line.payable_amount === null ? <span className="text-wait">open</span> : ""}</td></tr>
        <tr className="font-semibold"><th scope="row" colSpan={3} className="border-t border-line py-2 text-left">Can be paid</th><td className={cn(n, "border-t border-line")}>{line.payable_amount === null ? "open" : amount(minus(line.payable_amount, waits))}</td></tr>
        {cmp(waits, "0") !== 0 && line.payable_amount !== null && <tr><th scope="row" colSpan={3} className="text-left font-normal text-wait">{line.waits_for === "paper" ? "Needs a paper that is not in the file" : "Needs a figure read by a person"}</th><td className={n}>{amount(waits)}</td></tr>}
        {d && cmp(d, "0") !== 0 && <tr className="text-hold"><th scope="row" colSpan={3} className="text-left font-normal">Difference</th><td className={cn(n, "font-semibold")}>{amount(d)}</td></tr>}
      </tbody></table>
    </div>
  );
}

function Decide({ line, project, person }: { line: BillLine; project: Project; person: Session }) {
  const [asking, setAsking] = useState<"held" | "accepted_with_reason" | null>(null), [reason, setReason] = useState(""), [error, setError] = useState(""), [busy, setBusy] = useState(false), [again, setAgain] = useState(false);
  const box = useRef<HTMLTextAreaElement>(null), engineer = person.role === "engineer", clean = line.result === "pass" || line.result === "note", open = engineer && (!line.decision || again), d = difference(line);
  const save = async (decision: "paid" | "held" | "accepted_with_reason", why = "") => {
    if (decision === "accepted_with_reason" && !why.trim()) { setError("Write a reason. It goes into the record with your name."); box.current?.focus(); return; }
    setBusy(true); setError("");
    try { await api.decide(line.id, decision, why.trim()); say(`${itemWord(project)} ${line.item_no} ${DECISION[decision]!.toLowerCase()}`); setAsking(null); setReason(""); setAgain(false); refresh(`bill:${project.id}`, `project:${project.id}`, "line:", "projects", `record:${project.id}`, `note:${project.id}`); } catch (e) { setError((e as Error).message); }
    setBusy(false);
  };
  const ask = (x: "held" | "accepted_with_reason") => { setAsking(x); setError(""); };
  useKeys(open && !asking ? { p: () => { if (clean) void save("paid"); }, h: () => (clean ? ask("held") : void save("held")), a: (e) => { if (!clean) { e.preventDefault(); ask("accepted_with_reason"); } } } : {});
  useEffect(() => { if (asking) box.current?.focus(); }, [asking]);
  const waiting = peek<unknown[]>(`questions:${project.id}`)?.length;
  return (
    <motion.section layout="size" className="decide shrink-0 border-t border-line bg-panel px-5 py-4" aria-label="Decision">
      {line.decision && !again ? <div className="flex items-center gap-3"><Avatar name={line.decided_by ?? ""} size={26} /><p className="min-w-0"><b className="font-semibold">{DECISION[line.decision] ?? line.decision}</b> by {line.decided_by}{line.decision_reason && <>. Reason: {line.decision_reason}</>}</p>{engineer && <Button className="ml-auto" onClick={() => setAgain(true)}>Change</Button>}</div>
        : !engineer ? <p className="flex items-center gap-2 text-ink-2"><LockSimple size={16} />An engineer decides money.{line.result === "ask" && waiting ? " You can answer the open question." : ""}</p>
        : asking ? (
          <form className="flex flex-col gap-2.5" onSubmit={(e) => { e.preventDefault(); void save(asking, reason); }} onKeyDown={(e) => { if (e.key === "Escape") { e.stopPropagation(); setAsking(null); setError(""); } }}>
            <label htmlFor="reason" className="font-medium">{asking === "held" ? "Why hold a line that agrees? You may leave this empty." : `Reason for accepting the full ${rs(line.claimed_amount)}`}</label>
            <textarea id="reason" ref={box} rows={2} className="field h-auto resize-none py-2" value={reason} onChange={(e) => { setReason(e.target.value); setError(""); }} aria-invalid={!!error} aria-describedby="reason-error" />
            <div className="flex gap-2.5"><Button variant="primary" type="submit" disabled={busy}>{asking === "held" ? "Hold the line" : "Accept with this reason"}</Button><Button onClick={() => setAsking(null)}>Cancel</Button></div>
          </form>
        ) : <div className="flex flex-wrap gap-2.5">{clean ? <><Button variant="primary" size="lg" disabled={busy} onClick={() => void save("paid")}>Pay {rs(line.claimed_amount)}<Key on>P</Key></Button><Button size="lg" onClick={() => ask("held")}>Hold<Key>H</Key></Button></>
          : <><Button variant="danger" size="lg" disabled={busy} onClick={() => void save("held")}>{line.result === "hold" && d ? `Hold ${rs(d)}` : "Hold for now"}<Key on>H</Key></Button><Button size="lg" onClick={() => ask("accepted_with_reason")}>Accept with a reason<Key>A</Key></Button></>}</div>}
      {error && <div className="mt-2"><Problem id="reason-error">{error}</Problem></div>}
    </motion.section>
  );
}
