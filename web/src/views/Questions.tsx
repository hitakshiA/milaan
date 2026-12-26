import { useEffect, useMemo, useRef, useState, type FormEvent } from "react";
import { AnimatePresence, motion } from "motion/react";
import type { BillLine, Project, Result } from "../types";
import { cn } from "../kit/cn";
import { api, REPLAY, type Bill, type QuestionPlus } from "../lib/api";
import { count, rs } from "../lib/format";
import { href } from "../lib/router";
import { peek, refresh, useLoad, type Loaded } from "../lib/store";
import { brief, fieldName, unit, why } from "../lib/words";
import { Button, Empty, Failed, finger, Key, Loading, Problem, ResultMark, useNarrow } from "../ui/bits";
import { itemWord, lineName, nameOf, resultOf, whereOf, whereShort } from "../ui/file";
import { ArrowRight, Users } from "../ui/icons";
import { OnPage } from "../ui/Ink";
import { whole as money } from "../ui/Money";
import { difference } from "./BillView";

/** Where a figure stands, for whoever has never seen such a bill. */
const IN_WORDS: Record<string, (unit: string) => string> = { amount: () => ", the rupees asked for this row", rate: (u) => `, the price of one ${u || "unit"}`, quantity: (u) => `${u && ` in ${u}`}, how much was done`, total: () => ", the sum below the rows" };
/** The answer to a page question when its rows are not alike. The server then asks about each row by itself. */
const DIFFERS = "not all the same";
interface Outcome { n: number; where: string; wrote: string | null; settled: number; second: boolean; pending: boolean; said?: string; lines: { now: BillLine; was?: Result }[] }

export function Questions({ project, person, load }: { project: Project; person: string; load: Loaded<QuestionPlus[]> }) {
  const [later, setLater] = useState<string[]>([]), [text, setText] = useState(""), [busy, setBusy] = useState(false), [error, setError] = useState(""), [last, setLast] = useState<Outcome | null>(null), [done, setDone] = useState(0), [again, setAgain] = useState(false);
  const bill = useLoad(`bill:${project.id}`, () => api.bill(project.id)).data?.lines, about = useMemo(() => { const by = new Map(bill?.map((l) => [l.item_no, l])); return new Map(project.papers.flatMap((p) => p.rows.flatMap((r) => { const l = r.item_no ? by.get(r.item_no) : undefined; return l ? Object.values(r.figures).map((f) => [f.id, l] as const) : []; }))); }, [project, bill]);
  const narrow = useNarrow(), input = useRef<HTMLInputElement>(null), gone = useLoad(REPLAY ? null : `unreadable:${project.id}`, () => api.unreadable(project.id)).data ?? [], all = [...(load.data ?? []), ...(again ? gone : [])], mine = all.filter((q) => !(q.second_person && q.first_answer_by === person)), others = all.length - mine.length;
  const line = [...mine.filter((q) => !later.includes(q.id)), ...later.flatMap((id) => mine.filter((q) => q.id === id))], q = line[0];
  useEffect(() => { setText(""); setError(""); if (!finger()) input.current?.focus(); }, [q?.id]);

  const save = async (body: { text: string } | { cannot_read: true }) => {
    if (!q || busy) return;
    if ("text" in body && !body.text.trim()) { setError("Type what you see, or press “I can't read it”."); return input.current?.focus(); }
    setBusy(true); setError("");
    const before = peek<Bill>(`bill:${project.id}`)?.lines ?? (await api.bill(project.id).catch(() => null))?.lines;
    try {
      const r = await api.answer(q.id, "text" in body ? { text: body.text.trim() } : body);
      setLast((was) => ({ n: (was?.n ?? 0) + 1, where: whereOf(project, q), wrote: "text" in body ? body.text.trim() : null, settled: r.settled.length, second: !!r.second_person, pending: !!r.pending, said: r.said, lines: r.changed_lines.map((now) => ({ now, was: before?.find((l) => l.id === now.id)?.result })) }));
      setDone((n) => n + (r.second_person || ("text" in body && body.text === DIFFERS) ? 0 : 1)); setLater((x) => x.filter((id) => id !== q.id));
      refresh(`questions:${project.id}`, `unreadable:${project.id}`, `bill:${project.id}`, `project:${project.id}`, "line:", "rows:", "projects", `record:${project.id}`, `note:${project.id}`);
    } catch (e) { setError((e as Error).message); }
    setBusy(false);
  };
  const cant = () => void save({ cannot_read: true });
  useEffect(() => {
    const press = (e: KeyboardEvent) => {
      if (!q || e.metaKey || e.ctrlKey || e.altKey || document.querySelector("[role=dialog],[role=menu]")) return;
      if (e.key === "?") { e.preventDefault(); cant(); return; }
      const typing = /^(INPUT|TEXTAREA|SELECT)$/.test((e.target as HTMLElement).tagName), option = q.options[Number(e.key) - 1];
      if (option && !typing) { e.preventDefault(); void save({ text: option }); }
    };
    addEventListener("keydown", press);
    return () => removeEventListener("keydown", press);
  });

  if (load.error && !load.data) return <Failed load={load} what="The questions" />;
  if (!load.data) return <Loading what="questions" rows={5} />;
  const outcome = <div className="min-h-0" aria-live="polite">{last && <Result key={last.n} last={last} project={project} />}</div>;
  // while pages are being read there is nothing to ask yet, which is not the same as nothing being unclear
  if (!q && !others && !gone.length && project.progress.stage !== "done") return <div className="absolute inset-0 grid place-items-center overflow-auto px-7 py-10 narrow:px-0"><div className="w-full max-w-[560px]"><Empty title="The papers are still being read"><p>Questions appear here when that is done.</p><Button variant="primary" href={href("p", project.id, "file")}>Watch the reading</Button></Empty>{outcome}</div></div>;
  if (!q) return (
    <div className="absolute inset-0 grid place-items-center overflow-auto px-7 py-10 narrow:px-0"><div className="w-full max-w-[560px]"><Empty title={others ? "You have read your part" : gone.length ? `${count(gone.length, "number")} nobody could read so far` : "Nothing is unclear any more"}><p>{others ? `${count(others, "number")} must be read by a second person. Change who you are ${narrow ? "in the menu" : "at the bottom left"} to go on.` : gone.length ? `${[...new Set(gone.map((x) => nameOf(x.given_up_by ?? "")))].join(" and ")} looked and could not read ${gone.length === 1 ? "it" : "them"}, so the money stays on hold. Anybody who works on this bill can look again. A sharper picture of the page helps too: add it under Papers.` : project.papers.length ? "Every number that matters is proved by a sum or was read by a person." : "Questions appear here after papers are added and read."}</p>{!others && gone.length > 0 && <Button variant="primary" onClick={() => { setAgain(true); setLast(null); setDone(0); }}>Look at {gone.length === 1 ? "it" : "them"} again</Button>}<Button variant={gone.length && !others ? "secondary" : "primary"} href={href("p", project.id, project.papers.length ? "bill" : "file")}>{project.papers.length ? "See the result" : "Add papers"}</Button></Empty>{outcome}</div></div>
  );
  const total = done + line.length, item = about.get(q.figure_id), next = line.slice(1, 40);
  const belongs = <p className="mt-1.5 text-[14.5px]/[21px] text-ink-2 narrow:mt-0">{item?.claimed_amount ? <>It belongs to {itemWord(project).toLowerCase()} {item.item_no}, {brief(item.description).toLowerCase()}. The bill asks for Rs {money(item.claimed_amount)} for it.</> : <>Rs {money(q.rupees)} of the bill waits for it.</>}</p>;
  return (
    <div className="absolute inset-0 grid grid-cols-[minmax(0,1fr)_410px] border-t border-line max-[1000px]:grid-cols-[minmax(0,1fr)_350px] narrow:flex narrow:flex-col narrow:border-t-0">
      <OnPage key={q.id} figure={q.figure_id} url={q.crop_url} where={whereOf(project, q)} className="h-full narrow:h-[45%] narrow:shrink-0" />
      <aside aria-label="The question" className="flex min-h-0 flex-col border-l border-line narrow:relative narrow:flex-1 narrow:overflow-auto narrow:border-t narrow:border-l-0">
        <div className="shrink-0 px-6 pt-5 pb-5 narrow:px-4 narrow:pt-3 narrow:pb-4">
          <div className="flex items-center gap-3 text-[13.5px] text-ink-3"><p className="num">Question {done + 1} of {total}</p><div className="h-1 flex-1 overflow-hidden rounded-full bg-hover"><motion.i className="block h-full rounded-full bg-tie-line" initial={false} animate={{ width: `${(done / total) * 100}%` }} transition={{ type: "spring", bounce: 0, duration: 0.6 }} /></div></div>
          <h1 data-tour="question" className="mt-4 text-[23px]/[30px] font-semibold tracking-[-0.022em] narrow:mt-2.5 narrow:text-[19px]/[25px]">{q.text}</h1>
          {!!q.field && !q.options.length && <p className="mt-2 text-[14.5px]/[21px]" data-testid="column">It is the <b className="font-semibold">{fieldName(q.field).toLowerCase()}</b>{IN_WORDS[q.field]?.(unit(q.unit)) ?? (q.unit && q.field !== "item_no" ? ` in ${unit(q.unit)}` : "")}. Leave out every other number near it.</p>}
          {!narrow && belongs}
          {q.given_up_by && <p className="mt-2.5 text-[14px]/[20px] text-ink-2">{nameOf(q.given_up_by)} could not read it.</p>}
          {q.second_person && <p className="mt-2.5 flex items-start gap-2 text-[14px]/[20px] font-medium text-wait"><Users size={17} weight="fill" className="mt-px shrink-0" />A second person has to read this one, without knowing what the first one wrote.</p>}
          <form className="mt-4 flex flex-col gap-2.5 narrow:mt-3" onSubmit={(e: FormEvent) => { e.preventDefault(); if (!q.options.length || q.labels.length) void save({ text }); }}>
            {q.labels.length ? <><ul className="flex max-h-[38vh] flex-col gap-1.5 overflow-auto narrow:max-h-none" aria-label="Items of the bill">{q.options.map((o, i) => <li key={o}><button type="button" disabled={busy} onClick={() => void save({ text: o })} className="flex w-full items-baseline gap-3 rounded-[10px] bg-hover px-3.5 py-2.5 text-left text-[14px]/[19px] transition-colors hover:bg-press disabled:opacity-50"><b className="num shrink-0 font-semibold">{o}</b><span className="line-clamp-2 text-ink-2 narrow:line-clamp-none">{q.labels[i]}</span>{i < 9 && <span className="ml-auto"><Key>{i + 1}</Key></span>}</button></li>)}</ul>
              <div className="flex items-center gap-2"><label className="min-w-0 flex-1"><span className="sr-only">Another item number</span><input ref={input} autoComplete="off" spellCheck={false} value={text} readOnly={busy} onChange={(e) => { setText(e.target.value); setError(""); }} placeholder="Another item number" aria-invalid={!!error} aria-describedby="answer-error" className="field num h-9 text-[15px]" /></label><Button type="submit" disabled={busy || !text.trim()}>Save</Button></div></>
              : q.options.length ? <div className="flex flex-wrap gap-2.5" role="group" aria-label="What is written">{q.options.map((o, i) => <Button key={o} size="lg" className="min-w-[110px]" face="num text-[18px] font-semibold" disabled={busy} onClick={() => void save({ text: o })}>{o}<Key>{i + 1}</Key></Button>)}{q.applies_to.length > 1 && <Button size="lg" disabled={busy} onClick={() => void save({ text: DIFFERS })}>Not all the same</Button>}</div>
              : <div data-tour="type" className="flex w-full items-center gap-2 rounded-[14px] bg-hover p-1.5 pl-4 transition-shadow focus-within:shadow-[0_0_0_2px_var(--tie-line)]"><label className="min-w-0 flex-1"><span className="sr-only">What you see in the ring</span><input ref={input} autoFocus={!finger()} autoComplete="off" spellCheck={false} value={text} readOnly={busy} onChange={(e) => { setText(e.target.value); setError(""); }} placeholder="Type what you see" aria-invalid={!!error} aria-describedby="answer-error" className="num h-10 w-full bg-transparent text-[19px] touch:h-11 font-medium outline-none placeholder:text-[16px] placeholder:font-normal placeholder:text-ink-3" /></label><Button variant="primary" size="lg" type="submit" disabled={busy}>Save<Key on>↵</Key></Button></div>}
            <Problem id="answer-error">{error}</Problem>
            <div className="-mt-1 flex gap-2"><Button disabled={busy} onClick={cant}>I can't read it</Button>{line.length > 1 && <Button variant="quiet" onClick={() => setLater((x) => [...x.filter((id) => id !== q.id), q.id])}>Skip</Button>}</div>
          </form>
        </div>
        <div className="min-h-0 flex-1 overflow-auto overscroll-contain border-t border-line px-6 pt-4 pb-6 narrow:flex-none narrow:overflow-visible narrow:px-4" data-testid="queue">
          {outcome}{narrow && <div className={last ? "mt-4 mb-2" : "mb-2"}>{belongs}</div>}
          {!last && <p className="text-[14px]/[21px] text-ink-2">Patram read this number several times, and no sum could settle it. Milaan never guesses, so it asks you. What you type counts as proof, with your name beside it.</p>}
          {!!next.length && <section aria-labelledby="queue" className="mt-6"><h2 id="queue" className="text-[14px] font-semibold">Coming up</h2>
            <ol className="queue mt-1.5"><AnimatePresence initial={false}>{next.map((x) => { const l = about.get(x.figure_id); return <motion.li layout key={x.id} exit={{ opacity: 0, x: -24 }} transition={{ type: "spring", bounce: 0, duration: 0.35 }} className="grid grid-cols-[minmax(0,1fr)_auto] gap-x-4 border-t border-line py-2 text-[13.5px]/[19px] first:border-t-0"><span className="truncate narrow:whitespace-normal">{l ? brief(l.description) : "The final amount"}</span><span className="num text-ink-3">Rs {money(l?.claimed_amount ?? x.rupees)}</span><span className="col-span-2 truncate text-ink-3 narrow:whitespace-normal">{whereShort(project, x)}</span></motion.li>; })}</AnimatePresence></ol>
            {line.length > next.length + 1 && <p className="pt-2 text-[13.5px] text-ink-3">and {line.length - next.length - 1} more</p>}
            {others > 0 && <p className="pt-3 text-[13.5px] text-ink-3">{count(others, "more number")} must be read by a second person.</p>}</section>}
        </div>
      </aside>
    </div>
  );
}

/** What one answer did to the bill. */
function Result({ last, project }: { last: Outcome; project: Project }) {
  return (
    <motion.section initial={{ opacity: 0, y: -14, scale: 0.97 }} animate={{ opacity: 1, y: 0, scale: 1 }} transition={{ type: "spring", stiffness: 380, damping: 30 }} className={cn("outcome rounded-[14px] p-4", last.second || last.wrote === null ? "bg-wait-soft" : "bg-tie-soft")} data-testid="outcome">
      <h2 className="text-[15px] font-semibold">{last.wrote === DIFFERS ? "Each row will be asked by itself" : last.second ? "A second person will be asked too" : last.wrote === null ? "Noted: you could not read it" : <>Saved: <span className="num">{last.wrote}</span></>}</h2>
      <p className="mt-0.5 text-[14px] text-ink-2">{last.said ?? (last.second ? `You wrote ${last.wrote}. A lot of money hangs on it, or it does not look like the handwriting, so somebody else has to read the same.` : last.wrote === null ? "The money stays on hold. When this list is done, the number comes back for another look." : last.wrote === DIFFERS ? "Nothing has changed yet." : last.pending ? "The bill is being checked again." : last.settled > 1 ? `With it, the sums prove ${count(last.settled - 1, "more number")}.` : "It counts as proof now.")}</p>
      {last.lines.map(({ now, was }) => <a key={now.id} href={href("p", project.id, "bill", now.id)} className="mt-3 block rounded-[10px] bg-raised p-3 shadow-card transition-transform hover:-translate-y-0.5"><span className="line-clamp-2 text-[14px] font-medium">{lineName(project, now)}{now.claimed_amount !== null && `, Rs ${money(now.claimed_amount)}`}</span><span className="change mt-1.5 flex items-center gap-2 text-[14px]">{was && was !== now.result && <><ResultMark result={was} /><ArrowRight size={14} className="text-ink-3" /></>}<ResultMark result={resultOf(now)} /></span><small className="mt-1 block text-[13px] text-ink-3">{why(now.reason)}{difference(now) && now.result === "hold" ? `. Difference ${rs(difference(now))}` : ""}</small></a>)}
    </motion.section>
  );
}
