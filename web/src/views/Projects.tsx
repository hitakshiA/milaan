import { useEffect, useRef, useState, type FormEvent } from "react";
import { motion } from "motion/react";
import type { BillLine } from "../types";
import { cn } from "../kit/cn";
import { DecisionInbox, type Decision } from "../kit/affectui/decision-inbox";
import { SegmentedControl } from "../kit/affectui/segmented-control";
import { Dialog, DialogBackdrop, DialogPopup, DialogPortal, DialogTitle } from "../kit/animate-ui/dialog";
import { api, type ProjectSummary, type Sample, type Session } from "../lib/api";
import { count, isZero, minus, rs } from "../lib/format";
import { go, href } from "../lib/router";
import { refresh, useLoad } from "../lib/store";
import { STAGE } from "../lib/words";
import { Button, Failed, Loading, Problem, say, Thumb } from "../ui/bits";
import { Plus } from "../ui/icons";
import { Line, parts } from "../ui/Money";
import { Head } from "../ui/Shell";
import { difference } from "./BillView";

const stage = (p: ProjectSummary) => (p.progress.stage === "done" ? (isZero(p.claimed) ? "No bill in it yet" : p.questions ? `${count(p.questions, "figure")} to read` : "Checked") : `${STAGE.find(([k]) => k === p.progress.stage)?.[1] ?? p.progress.stage}, ${p.progress.done} of ${p.progress.total}`);

export function Projects({ person }: { person: Session }) {
  const load = useLoad("projects", api.projects), [open, setOpen] = useState(false), list = load.data;
  if (load.error && !list) return <Failed load={load} what="The files" />;
  return (
    <>
      <Head title="Files">{!!list?.length && <Button variant="primary" onClick={() => setOpen(true)}><Plus size={16} weight="bold" />New file</Button>}</Head>
      {!list ? <Loading what="files" rows={6} /> : !list.length ? <div className="mx-auto flex max-w-[720px] flex-col px-8 pt-16 pb-14"><h2 className="title">No files yet</h2><p className="mt-2 max-w-[460px] text-[15px]/[23px] text-ink-2">Make one file for each work. Then drop in the measurement book, the rates and the bill.</p><Button className="mt-5 self-start" variant="primary" size="lg" onClick={() => setOpen(true)}>New file</Button><Samples className="mt-12" /></div> : (
        <div className="grid grid-cols-[minmax(0,1fr)_360px] items-start gap-8 px-5 pb-10 max-[1180px]:grid-cols-1">
          <ul className="flex flex-col" aria-label="Files">{list.map((p) => <File key={p.id} p={p} />)}</ul>
          <div className="flex flex-col gap-10"><Waiting key={person.login} files={list} person={person} /><Samples have={list.map((p) => p.name)} /></div>
        </div>
      )}
      <NewFile open={open} setOpen={setOpen} />
    </>
  );
}

/** Papers that are already here, for a first look. One click makes a file of them. */
function Samples({ have = [], className }: { have?: string[]; className?: string }) {
  const load = useLoad("samples", api.samples), [busy, setBusy] = useState<string | null>(null), list = (load.data ?? []).filter((s) => s.ready && !have.includes(s.name));
  const open = async (s: Sample) => { setBusy(s.id); try { const p = await api.openSample(s.id); refresh("projects"); go("p", p.id, "file"); } catch (x) { say((x as Error).message); setBusy(null); } };
  return !list.length ? null : (
    <section className={className} aria-label="Sample files"><h2 className="text-[15px] font-semibold">{have.length ? "Open a sample" : "Or open a sample"}</h2>
      <ul className="mt-2 flex flex-col">{list.map((s) => (
        <li key={s.id} className="relative -mx-3 rounded-[12px] px-3 py-3 transition-colors hover:bg-hover"><div className="flex items-baseline justify-between gap-6"><button type="button" disabled={!!busy} onClick={() => void open(s)} className="cover text-left font-medium">{busy === s.id ? "Opening" : s.name}</button><span className="num text-[13.5px] text-ink-3">{count(s.pages, "page")}</span></div>
          <p className="mt-0.5 text-[13.5px]/[19px] text-ink-2">{s.about}.{s.real && s.credit ? ` Real papers. Source: ${s.credit}.` : ""}</p></li>))}</ul></section>
  );
}

function File({ p }: { p: ProjectSummary }) {
  const sums = parts(p).filter(([, , v]) => !isZero(v));
  return (
    <motion.li initial="rest" whileHover="fan" className="relative grid grid-cols-[104px_minmax(0,1fr)_minmax(220px,320px)] items-center gap-6 rounded-[14px] px-3 py-4 transition-colors hover:bg-hover">
      <Fan urls={p.cover ?? []} />
      <div className="min-w-0"><h2 className="text-[16px]/[23px] font-semibold tracking-[-0.012em]"><a className="cover line-clamp-2" href={href("p", p.id, "file")}>{p.name}</a></h2>
        <p className={cn("mt-1 text-[14px]", p.questions && p.progress.stage === "done" ? "text-wait" : "text-ink-3")}>{stage(p)}</p></div>
      {isZero(p.claimed) ? <span /> : <div className="num"><p className="text-right text-[17px] font-semibold tracking-[-0.01em]">{rs(p.claimed)}</p><Line of={p} className="my-2.5" />
        <p className="flex justify-end gap-4 text-[13px] text-ink-3">{sums.slice(0, 2).map(([r, word, v]) => <span key={r}>{word} <span className="text-ink-2">{rs(v).replace(/\.\d\d$/, "")}</span></span>)}</p></div>}
    </motion.li>
  );
}

/** The first pages of the file, held like a hand of papers. */
function Fan({ urls }: { urls: string[] }) {
  const n = urls.length;
  return (
    <div className="relative h-[84px] w-[104px]" aria-hidden="true">{n ? urls.map((u, i) => { const k = i - (n - 1) / 2; return (
      <motion.div key={u} className="absolute top-1.5 left-[22px] h-[76px] w-[58px] origin-bottom overflow-hidden rounded-[4px] bg-white shadow-paper" variants={{ rest: { rotate: k * 5, x: k * 9 }, fan: { rotate: k * 11, x: k * 17 } }} transition={{ type: "spring", stiffness: 340, damping: 22 }} style={{ zIndex: n - i }}><Thumb url={u} width={160} className="h-full w-full" /></motion.div>); })
      : <div className="absolute top-1.5 left-[22px] h-[76px] w-[58px] rounded-[4px] border border-dashed border-line-2" />}</div>
  );
}

/** What waits for this person, across all files. An engineer can hold a proved difference from here; a clerk is sent to the ink. */
function Waiting({ files, person }: { files: ProjectSummary[]; person: Session }) {
  const engineer = person.role === "engineer", mine = files.filter((p) => p.progress.stage === "done" && (engineer ? !isZero(p.held) : p.questions)).slice(0, 4), [shown, setShown] = useState<(Decision & { line?: BillLine; file: string })[] | null>(null);
  const ids = mine.map((p) => p.id).join();
  useEffect(() => {
    let live = true;
    void (async () => {
      const all = !engineer ? mine.map((p) => ({ id: p.id, file: p.id, title: `${count(p.questions!, "figure")} need a person to read the ink`, detail: `${p.name}\n${rs(minus(p.waiting, p.waiting_paper))} waits for them`, primary: "Start reading", secondary: "See the bill" }))
        : (await Promise.all(mine.map((p) => api.bill(p.id).then((b) => b.lines.filter((l) => l.result === "hold" && !l.decision && difference(l)).map((l) => ({ id: l.id, line: l, file: p.id, title: l.reason, detail: `${l.item_no}. ${l.description}\n${p.name}`, primary: `Hold ${rs(difference(l))}`, secondary: "See the proof" }))).catch(() => [])))).flat();
      if (live) setShown((was) => was ?? all.slice(0, 5).map((d, i) => ({ ...d, collapsed: i > 1 })));
    })();
    return () => { live = false; };
  }, [ids, engineer]);
  if (!shown) return mine.length ? <div className="skeleton h-64 rounded-[20px]" /> : null;
  return <DecisionInbox key={shown.map((d) => d.id).join()} className="max-w-none" decisions={shown} onDecide={(d, a) => {
    const { line, file } = d as (typeof shown)[number];
    if (!line) return go("p", file, a === "primary" ? "questions" : "bill");
    if (a === "secondary") return go("p", file, "bill", line.id);
    api.decide(line.id, "held", "").then(() => { say("Held. Saved in the record."); refresh("projects", `bill:${file}`, `project:${file}`, "line:", `record:${file}`, `note:${file}`); }).catch((e: Error) => say(e.message));
  }} />;
}

function NewFile({ open, setOpen }: { open: boolean; setOpen: (b: boolean) => void }) {
  const [name, setName] = useState(""), [pack, setPack] = useState("construction"), [error, setError] = useState(""), [busy, setBusy] = useState(false), input = useRef<HTMLInputElement>(null);
  const make = async (e: FormEvent) => {
    e.preventDefault();
    if (!name.trim()) { setError("Write the name of the work."); return input.current?.focus(); }
    setBusy(true);
    try { const p = await api.create(name.trim(), pack); refresh("projects"); setOpen(false); go("p", p.id, "file"); } catch (x) { setError((x as Error).message); }
    setBusy(false);
  };
  return (
    <Dialog open={open} onOpenChange={(o: boolean) => { setOpen(o); setError(""); setName(""); }}>
      <DialogPortal><DialogBackdrop className="fixed inset-0 z-40 bg-black/25" />
        <DialogPopup initialFocus={input} className="fixed top-[22vh] left-1/2 z-50 -ml-[230px] w-[460px] rounded-[20px] bg-raised p-6 shadow-float outline-none" transition={{ type: "spring", stiffness: 320, damping: 30 }}>
          <DialogTitle className="title">New file</DialogTitle>
          <form onSubmit={make} className="mt-5 flex flex-col gap-4">
            <SegmentedControl aria-label="Kind of bill" fullWidth value={pack} onChange={setPack} options={[{ value: "construction", label: "Contractor's bill" }, { value: "freight", label: "Freight bill" }]} />
            <label className="flex flex-col gap-1.5 text-[13.5px] font-medium">Name of work<input ref={input} className="field h-10 text-[15px] font-normal" value={name} onChange={(e) => { setName(e.target.value); setError(""); }} aria-invalid={!!error} aria-describedby="new-error" /></label>
            <Problem id="new-error">{error}</Problem>
            <div className="flex justify-end gap-2.5"><Button onClick={() => setOpen(false)}>Cancel</Button><Button variant="primary" type="submit" disabled={busy}>Make the file</Button></div>
          </form>
        </DialogPopup></DialogPortal>
    </Dialog>
  );
}
