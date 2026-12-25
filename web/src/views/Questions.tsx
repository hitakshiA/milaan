import { useEffect, useRef, useState, type FormEvent } from "react";
import { AnimatePresence, motion } from "motion/react";
import type { BillLine, Project, Result } from "../types";
import { cn } from "../kit/cn";
import { TransitionPanel } from "../kit/motion-primitives/transition-panel";
import { api, type Bill, type QuestionPlus } from "../lib/api";
import { count, rs } from "../lib/format";
import { href } from "../lib/router";
import { peek, refresh, type Loaded } from "../lib/store";
import { Button, Empty, Failed, Key, Loading, Problem, ResultMark } from "../ui/bits";
import { itemWord, whereOf, whereShort } from "../ui/file";
import { ArrowRight, Users } from "../ui/icons";
import { Around, Ink } from "../ui/Ink";
import { difference } from "./BillView";

/** The answer to a page question when its rows are not alike. The server then asks about each row by itself. */
const DIFFERS = "not all the same";
interface Outcome { n: number; where: string; wrote: string | null; settled: number; second: boolean; pending: boolean; lines: { now: BillLine; was?: Result }[] }

export function Questions({ project, person, load }: { project: Project; person: string; load: Loaded<QuestionPlus[]> }) {
  const [later, setLater] = useState<string[]>([]), [text, setText] = useState(""), [busy, setBusy] = useState(false), [error, setError] = useState(""), [last, setLast] = useState<Outcome | null>(null), [done, setDone] = useState(0);
  const input = useRef<HTMLInputElement>(null), step = useRef({ id: "", n: 0 }), all = load.data ?? [], mine = all.filter((q) => !(q.second_person && q.first_answer_by === person)), others = all.length - mine.length;
  const line = [...mine.filter((q) => !later.includes(q.id)), ...later.flatMap((id) => mine.filter((q) => q.id === id))], q = line[0];
  if (q && step.current.id !== q.id) step.current = { id: q.id, n: step.current.n + 1 };
  useEffect(() => { setText(""); setError(""); input.current?.focus(); }, [q?.id]);

  const save = async (body: { text: string } | { cannot_read: true }) => {
    if (!q || busy) return;
    if ("text" in body && !body.text.trim()) { setError("Write what you see, or press ? if you can't read it."); return input.current?.focus(); }
    setBusy(true); setError("");
    const before = peek<Bill>(`bill:${project.id}`)?.lines ?? (await api.bill(project.id).catch(() => null))?.lines;
    try {
      const r = await api.answer(q.id, "text" in body ? { text: body.text.trim() } : body);
      setLast((was) => ({ n: (was?.n ?? 0) + 1, where: whereOf(project, q), wrote: "text" in body ? body.text.trim() : null, settled: r.settled.length, second: !!r.second_person, pending: !!r.pending, lines: r.changed_lines.map((now) => ({ now, was: before?.find((l) => l.id === now.id)?.result })) }));
      setDone((n) => n + (r.second_person || ("text" in body && body.text === DIFFERS) ? 0 : 1)); setLater((x) => x.filter((id) => id !== q.id));
      refresh(`questions:${project.id}`, `bill:${project.id}`, `project:${project.id}`, "line:", "rows:", "projects", `record:${project.id}`, `note:${project.id}`);
    } catch (e) { setError((e as Error).message); }
    setBusy(false);
  };
  const cant = () => void save({ cannot_read: true });
  useEffect(() => {
    const press = (e: KeyboardEvent) => {
      if (!q || e.metaKey || e.ctrlKey || e.altKey || document.querySelector("[role=dialog]")) return;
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
  if (!q) return (
    <div className="grid min-h-full place-items-center px-7 py-10"><div className="w-full max-w-[560px]"><Empty title={others ? "You have answered your part" : "No figure is waiting for an answer"}><p>{others ? `${count(others, "figure")} must be read by a second person, because the first answer did not match the ink.` : project.papers.length ? "Every figure that matters is proved or has been seen by a person." : "Questions appear here after papers are added and read."}</p><Button variant="primary" href={href("p", project.id, project.papers.length ? "bill" : "file")}>{project.papers.length ? "Go to the bill" : "Add papers"}</Button></Empty>{outcome}</div></div>
  );
  const whole = q.crop_url === q.context_url;      // no place on the page is known, so the page itself is shown
  const total = done + line.length, panels: React.ReactNode[] = [];
  panels[step.current.n] = (
    <div className="flex w-full flex-col items-center">
      <h1 className="text-center text-[24px]/[32px] font-semibold tracking-[-0.02em]">{q.text}</h1>
      {q.second_person && <p className="mt-2 flex items-center gap-2 font-medium text-wait"><Users size={17} weight="fill" />The first answer did not match the ink. Please read it fresh.</p>}
      <div className="mt-7 grid min-h-[178px] w-full place-items-center rounded-[18px] bg-white p-6 shadow-card"><Ink url={q.crop_url} alt="The cut-out ink" className={cn("crop max-w-full min-w-24 object-contain", whole ? "h-[max(320px,calc(100vh-470px))]" : "h-[132px]")} /></div>
    </div>
  );
  return (
    <div className="grid min-h-full grid-cols-[minmax(0,1fr)_340px] gap-10 px-7 max-[1180px]:grid-cols-1">
      <div className="mx-auto flex w-full max-w-[720px] flex-col justify-center py-10">
        <TransitionPanel activeIndex={step.current.n} transition={{ duration: 0.32, ease: [0.22, 1, 0.36, 1] }} variants={{ enter: { opacity: 0, x: 90, filter: "blur(5px)" }, center: { opacity: 1, x: 0, filter: "blur(0px)" }, exit: { opacity: 0, x: -90, filter: "blur(5px)" } }}>{panels}</TransitionPanel>
        <form className="mt-6 flex w-full flex-col items-center gap-3" onSubmit={(e: FormEvent) => { e.preventDefault(); if (!q.options.length) void save({ text }); }}>
          {q.options.length ? <div className="flex flex-wrap justify-center gap-3" role="group" aria-label="What the ink says">{q.options.map((o, i) => <Button key={o} size="lg" className="min-w-[132px]" face="num text-[18px] font-semibold" disabled={busy} onClick={() => void save({ text: o })}>{o}<Key>{i + 1}</Key></Button>)}{q.applies_to.length > 1 && <Button size="lg" disabled={busy} onClick={() => void save({ text: DIFFERS })}>Not all the same</Button>}</div>
            : <div className="flex w-full max-w-[520px] items-center gap-2 rounded-[16px] bg-hover p-1.5 pl-5 transition-shadow focus-within:shadow-[0_0_0_2px_var(--tie-line)]"><label className="flex-1"><span className="sr-only">What you see in the ink</span><input ref={input} autoFocus autoComplete="off" spellCheck={false} value={text} readOnly={busy} onChange={(e) => { setText(e.target.value); setError(""); }} placeholder="Write what you see" aria-invalid={!!error} aria-describedby="answer-error" className="num h-11 w-full bg-transparent text-[20px] font-medium outline-none placeholder:font-normal placeholder:text-ink-3" /></label><Button variant="primary" size="lg" type="submit" disabled={busy}>Save and next<Key on>↵</Key></Button></div>}
          <div className="flex gap-2"><Button variant="quiet" disabled={busy} onClick={cant}>Can't read<Key>?</Key></Button>{line.length > 1 && <Button variant="quiet" onClick={() => setLater((x) => [...x.filter((id) => id !== q.id), q.id])}>Later</Button>}</div>
          <Problem id="answer-error">{error}</Problem>
        </form>
        {whole ? <a className="mt-5 self-center text-[14px] text-ink-2 underline decoration-line-2 underline-offset-3 hover:text-ink" href={href("p", project.id, "page", q.crop_url.split("/")[3]!)}>{whereOf(project, q)}</a> : <div className="mt-3"><Around key={q.id} url={q.context_url} where={whereOf(project, q)} /></div>}
      </div>
      <aside aria-label="About these questions" className="flex flex-col gap-7 border-l border-line py-6 pl-7 max-[1180px]:border-l-0 max-[1180px]:pl-0">
        {outcome}
        <section aria-labelledby="queue"><div className="flex items-baseline justify-between"><h2 id="queue" className="text-[15px] font-semibold">What settles most first</h2><p className="num text-[13.5px] text-ink-3">{done + 1} of {total}</p></div>
          <div className="mt-3 h-1 overflow-hidden rounded-full bg-hover"><motion.i className="block h-full rounded-full bg-tie-line" initial={false} animate={{ width: `${(done / total) * 100}%` }} transition={{ type: "spring", bounce: 0, duration: 0.6 }} /></div>
          <ol className="queue mt-3"><AnimatePresence initial={false}>{line.slice(0, 14).map((x) => <motion.li layout key={x.id} exit={{ opacity: 0, x: -24 }} transition={{ type: "spring", bounce: 0, duration: 0.35 }} aria-current={x.id === q.id ? "true" : undefined} className={cn("-mx-3 flex justify-between gap-4 rounded-[10px] px-3 py-2.5 text-[14px]", x.id === q.id ? "bg-hover font-medium" : "text-ink-2")}><span className="line-clamp-2">{whereShort(project, x)}</span><span className="num">{rs(x.rupees).replace(/\.\d\d$/, "")}</span></motion.li>)}</AnimatePresence></ol>
          {line.length > 14 && <p className="pt-2 text-[13.5px] text-ink-3">and {count(line.length - 14, "more")}</p>}
          {others > 0 && <p className="pt-3 text-[13.5px] text-ink-3">{count(others, "more figure")} must be read by a second person.</p>}</section>
      </aside>
    </div>
  );
}

/** What one answer did to the bill. */
function Result({ last, project }: { last: Outcome; project: Project }) {
  return (
    <motion.section initial={{ opacity: 0, y: -14, scale: 0.97 }} animate={{ opacity: 1, y: 0, scale: 1 }} transition={{ type: "spring", stiffness: 380, damping: 30 }} className={cn("outcome rounded-[14px] p-4", last.second || last.wrote === null ? "bg-wait-soft" : "bg-tie-soft")} data-testid="outcome">
      <h2 className="text-[15px] font-semibold">{last.wrote === DIFFERS ? "Each row will be asked by itself" : last.second ? "A second person will be asked" : last.wrote === null ? "Marked as can't read" : <>Saved: <span className="num">{last.wrote}</span></>}</h2>
      <p className="mt-0.5 text-[14px] text-ink-2">{last.second ? `You wrote ${last.wrote}. It does not match what the ink looks like, so nothing has changed yet.` : last.wrote === null ? "It is not counted as agreed. The money stays open." : last.wrote === DIFFERS ? "Nothing has changed yet." : last.pending ? "The bill is being checked again." : `This settled ${count(last.settled, "figure")}.`}</p>
      {last.lines.map(({ now, was }) => <a key={now.id} href={href("p", project.id, "bill", now.id)} className="mt-3 block rounded-[10px] bg-raised p-3 shadow-card transition-transform hover:-translate-y-0.5"><span className="line-clamp-2 text-[14px] font-medium">{itemWord(project)} {now.item_no}, {now.description}</span><span className="change mt-1.5 flex items-center gap-2 text-[14px]">{was && was !== now.result && <><ResultMark result={was} /><ArrowRight size={14} className="text-ink-3" /></>}<ResultMark result={now.result} /></span><small className="mt-1 block text-[13px] text-ink-3">{now.reason}{difference(now) && now.result === "hold" ? `. Difference ${rs(difference(now))}` : ""}</small></a>)}
    </motion.section>
  );
}
