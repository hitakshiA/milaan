import { useEffect, useRef, useState, type FormEvent } from "react";
import { motion } from "motion/react";
import type { BillLine } from "../types";
import { cn } from "../kit/cn";
import { DecisionInbox, type Decision } from "../kit/affectui/decision-inbox";
import { DropdownMenu, type DropdownMenuItem } from "../kit/affectui/dropdown-menu";
import { SegmentedControl } from "../kit/affectui/segmented-control";
import { Dialog, DialogBackdrop, DialogPopup, DialogPortal, DialogTitle } from "../kit/animate-ui/dialog";
import { api, type ApiError, playsSaved, REPLAY, type Needs, type Order, type ProjectSummary, type Sample, type Session, type Show } from "../lib/api";
import { clock, count, isZero, rs } from "../lib/format";
import { go, href } from "../lib/router";
import { refresh, useLoad } from "../lib/store";
import { brief, STAGE } from "../lib/words";
import { Button, Failed, Glyph, IconButton, Loading, Problem, say, Thumb } from "../ui/bits";
import { ArrowsDownUp, ArrowUUpLeft, CaretDown, CheckCircle, DotsThree, DownloadSimple, FunnelSimple, MagnifyingGlass, PencilSimple, Plus, Trash } from "../ui/icons";
import { Line, parts, whole as money } from "../ui/Money";
import { Head } from "../ui/Shell";
import { Sure, type Step } from "../ui/Sure";
import { difference, standing } from "./BillView";

const stage = (p: ProjectSummary) => (p.progress.stage === "done" ? (isZero(p.claimed) ? (p.open_points?.some((t) => t.includes("no amount beside")) ? "No amount was found on the bill" : "No bill that can be read in the pile yet") : p.questions ? `${count(p.questions, "number")} for a person to read` : "Checked") : `${STAGE.find(([k]) => k === p.progress.stage)?.[1] ?? p.progress.stage}, ${p.progress.done} of ${count(p.progress.total, p.progress.stage === "prepare" ? "file" : "page")}`);

const SHOW: { value: Show; label: string }[] = [{ value: "open", label: "Open" }, { value: "done", label: "Finished" }, { value: "bin", label: "Bin" }];
const NEEDS: Record<Needs, string> = { "": "All of them", person: "Needs a person to read", paper: "Needs a missing paper", engineer: "Ready for an engineer" };
const ORDERS: Record<Order, string> = { new: "Newest first", old: "Oldest first", name: "By name", money: "Most money first", questions: "Most questions first" };
const NONE: Record<Show, [string, string]> = { open: ["No open bill", "Finished bills are under Finished."], done: ["Nothing is finished yet", "Mark a bill as finished when its money is settled. It leaves this list and stays searchable."], bin: ["The bin is empty", "A bill you put here can be taken out again until it is deleted."] };

export function Projects({ person }: { person: Session }) {
  const [show, setShow] = useState<Show>("open"), [needs, setNeeds] = useState<Needs>(""), [order, setOrder] = useState<Order>("new"), [text, setText] = useState(""), [q, setQ] = useState(""), [most, setMost] = useState(200), [open, setOpen] = useState(false), [step, setStep] = useState<Step | null>(null);
  useEffect(() => { const t = setTimeout(() => setQ(text.trim()), 220); return () => clearTimeout(t); }, [text]);
  const plain = show === "open" && !needs && !q, first = plain && order === "new" && most === 200, load = useLoad(first ? "projects" : `projects:${show}:${needs}:${order}:${most}:${q}`, () => api.projects(show, q, order, needs, most)), last = useRef(load.data), office = useLoad(REPLAY ? null : "office", api.office).data, days = office?.bin_days, fresh = !!office && !office.counts.open && !office.counts.done && !office.counts.bin;
  if (load.data) last.current = load.data;
  const list = load.data ?? last.current;      // the old list stays while the next one is on its way
  if (load.error && !load.data) return <Failed load={load} what="The bills" />;
  const none = !!list && !list.length, blank = none && plain;
  return (
    <>
      <Head title="Bills to check" note="Each one is a contractor's bill with the pile of papers behind it. Open one to see what the papers prove.">{!blank && <Button variant="primary" onClick={() => setOpen(true)}><Plus size={16} weight="bold" />New bill</Button>}</Head>
      {!list ? <Loading what="bills" rows={6} /> : (
        <div className="flex flex-col gap-10 px-7 pb-12 narrow:px-4">
          {!REPLAY && !(blank && fresh) && <div className="-mt-1 -mb-4 flex flex-wrap items-center gap-2.5">
            <label className="relative flex items-center narrow:w-full"><span className="sr-only">Search the bills</span><MagnifyingGlass size={16} className="absolute left-3 text-ink-3" /><input type="search" className="field h-[34px] w-[280px] pl-9 narrow:w-full" placeholder="Search names, papers and items" value={text} onChange={(e) => setText(e.target.value)} /></label>
            <SegmentedControl aria-label="Which bills" value={show} onChange={(v: Show) => { setShow(v); setNeeds(""); }} options={SHOW} />
            {show === "open" && <DropdownMenu align="start" width={230} aria-label="What the bills wait for" items={(Object.keys(NEEDS) as Needs[]).map((k) => ({ label: NEEDS[k], type: "radio" as const, checked: k === needs, onSelect: () => setNeeds(k) }))} trigger={({ triggerProps }) => <Button {...triggerProps} aria-label={`What the bills wait for: ${NEEDS[needs]}`}><FunnelSimple size={16} />{NEEDS[needs]}<CaretDown size={13} className="text-ink-3" /></Button>} />}
            <DropdownMenu align="start" width={210} aria-label="Order" items={(Object.keys(ORDERS) as Order[]).map((k) => ({ label: ORDERS[k], type: "radio" as const, checked: k === order, onSelect: () => setOrder(k) }))} trigger={({ triggerProps }) => <Button {...triggerProps} aria-label={`Order of the list: ${ORDERS[order]}`}><ArrowsDownUp size={16} />{ORDERS[order]}<CaretDown size={13} className="text-ink-3" /></Button>} />
          </div>}
          {blank ? <div className="max-w-[720px]"><p className="max-w-[460px] text-[15px]/[23px] text-ink-2">Nothing here yet. Start a bill, then drop in its papers: the bill itself, the measurements and the agreed prices.</p><Button className="mt-5" variant="primary" size="lg" onClick={() => setOpen(true)}>New bill</Button></div>
            : none && <div className="max-w-[460px] py-6"><h2 className="text-[17px]/[24px] font-semibold tracking-[-0.014em]">{q ? `No bill has "${q}" in it` : needs ? "No bill waits for this" : NONE[show][0]}</h2><p className="mt-1 text-[15px]/[23px] text-ink-2">{q ? "The search looks in names, paper numbers, parties and the lines of the bills." : needs ? "Choose another view above." : NONE[show][1]}</p></div>}
          {!!list.length && <ul className="-mx-3 flex flex-col gap-1" aria-label="Bills">{list.map((p) => <File key={p.id} p={p} big={list.length === 1 && plain} show={show} days={days} person={person} ask={setStep} />)}</ul>}
          {list.length === most && <Button className="w-fit" onClick={() => setMost((n) => n + 200)}>Show more</Button>}
          {plain && <Waiting key={person.login} files={list} person={person} />}
          {plain && <Samples have={list.map((p) => p.name)} />}
        </div>
      )}
      <NewFile open={open} setOpen={setOpen} recorded={REPLAY ? list?.[0]?.id : undefined} />
      <Sure step={step} close={() => setStep(null)} />
    </>
  );
}

/** What can be done with a whole bill. Nothing here is lost at once: a bill waits in the bin first. */
function Row({ p, show, person, ask }: { p: ProjectSummary; show: Show; person: Session; ask: (s: Step) => void }) {
  const done = (text: string) => { say(text); refresh("projects", "office", `project:${p.id}`, `record:${p.id}`); }, now = (run: Promise<unknown>, text: string) => void run.then(() => done(text)).catch((e: Error) => say(e.message));
  // A finished bill leaves the list, so what is still open on it is told first, and the reason stays with it.
  const why = (points: string[]) => ask({ title: "This bill still has open points", text: <>{points.map((t) => <span key={t} className="mb-1.5 block">{t}</span>)}<span className="mt-3 block">You can finish it all the same. The reason and these points go into the history, and the list of finished bills shows them.</span></>, field: { label: "Why is it finished anyway?", empty: "Write down why.", max: 400 }, yes: "Finish it anyway", run: async (text) => { await api.change(p.id, { done: true, why: text }); done("Finished with open points. You find it under Finished."); } });
  const finish = () => (p.open_points?.length ? why(p.open_points) : void api.change(p.id, { done: true }).then(() => done("Finished. You find it under Finished.")).catch((e: ApiError) => (e.code === "still_open" ? why([e.message.replace(/ To finish this bill anyway.*$/, "")]) : say(e.message))));
  const zip = async () => { say("Putting everything into one file"); const url = URL.createObjectURL(await api.bundle(p.id)), a = Object.assign(document.createElement("a"), { href: url, download: `${p.name.replace(/[^\w ]+/g, "").trim() || "bill"}.zip` }); a.click(); setTimeout(() => URL.revokeObjectURL(url), 5000); };
  const items: DropdownMenuItem[] = show === "bin" ? [{ label: "Take it out of the bin", icon: <ArrowUUpLeft size={17} />, onSelect: () => now(api.restore(p.id), "Back in the list") },
    ...(person.is_admin ? [{ label: "Delete for good", icon: <Trash size={17} />, danger: true, divider: true, onSelect: () => ask({ title: `Delete “${p.name}” for good?`, text: "Its papers, readings and answers are deleted now. This can't be undone. Only its history stays, and copies in old backups or in the inbox folder.", yes: "Delete for good", danger: true, run: async () => { await api.binForGood(p.id); done("Deleted"); } }) }] : [])] : [
    { label: "Change the name", icon: <PencilSimple size={17} />, onSelect: () => ask({ title: "Change the name", field: { label: "What was the work?", value: p.name, empty: "Write a name.", max: 200 }, yes: "Save", run: async (name) => { await api.change(p.id, { name }); done("Saved"); } }) },
    show === "done" ? { label: "Take up again", icon: <ArrowUUpLeft size={17} />, onSelect: () => now(api.change(p.id, { done: false }), "Back in the open bills") } : { label: "Mark as finished", icon: <CheckCircle size={17} />, onSelect: finish },
    { label: "Save everything as a zip", description: p.progress.stage === "done" ? "Papers, Excel file, letter, history" : "The papers and the history so far", icon: <DownloadSimple size={17} />, onSelect: () => void zip().catch((e: Error) => say(e.message)) },
    { label: "Put in the bin", icon: <Trash size={17} />, danger: true, divider: true, onSelect: () => ask({ title: `Put “${p.name}” in the bin?`, text: "You can take it out again until it is deleted.", yes: "Put in the bin", danger: true, run: async () => { const r = await api.bin(p.id); done(`In the bin. It is deleted after ${count(r.days, "day")}.`); } }) }];
  return <DropdownMenu align="end" width={270} aria-label={`Change ${p.name}`} items={items} trigger={({ triggerProps }) => <IconButton {...triggerProps} label="More" aria-label={`More for ${p.name}`} className="relative z-10 -my-1 -mr-1.5"><DotsThree size={20} weight="bold" /></IconButton>} />;
}

/** Papers that are already here, for a first look. One click makes a file of them. */
function Samples({ have = [], className }: { have?: string[]; className?: string }) {
  const load = useLoad("samples", api.samples), [busy, setBusy] = useState<string | null>(null), list = (load.data ?? []).filter((s) => s.ready && !have.includes(s.name));
  const open = async (s: Sample) => { setBusy(s.id); try { const p = await api.openSample(s.id); refresh("projects"); go("p", p.id, "file"); } catch (x) { say((x as Error).message); setBusy(null); } };
  return !list.length ? null : (
    <section className={cn("max-w-[720px]", className)} aria-label="Sample bills"><h2 className="text-[17px]/[24px] font-semibold tracking-[-0.014em]">{REPLAY ? "See it work" : have.length ? "Open a sample" : "Or open a sample"}</h2>
      <ul className="mt-2 flex flex-col">{list.map((s) => (
        <li key={s.id} className="relative -mx-3 rounded-[12px] px-3 py-3 transition-colors hover:bg-hover"><div className="flex items-baseline justify-between gap-6"><button type="button" disabled={!!busy} onClick={() => void open(s)} className="cover text-left font-medium">{busy === s.id ? "Opening" : s.name}</button><span className="num text-[13.5px] text-ink-3">{count(s.pages, "page")}</span></div>
          <p className="mt-0.5 text-[13.5px]/[19px] text-ink-2">{s.about}.{s.real && s.credit ? ` Real papers. Source: ${s.credit}.` : ""}</p></li>))}</ul></section>
  );
}

function File({ p, big, show, days, person, ask }: { p: ProjectSummary; big: boolean; show: Show; days?: number; person: Session; ask: (s: Step) => void }) {
  const sums = parts(p).filter(([, , v]) => !isZero(v)), ready = p.progress.stage === "done", whole = useLoad(big && ready ? `project:${p.id}` : null, () => api.project(p.id)).data;
  return (
    <motion.li initial="rest" whileHover="fan" data-tour="bill" className={cn("relative grid items-center gap-x-9 gap-y-5 rounded-[18px] transition-colors max-md:grid-cols-1", big ? "mx-3 grid-cols-[150px_minmax(0,1fr)] bg-sunk px-7 py-7 hover:bg-hover max-md:mx-0 max-md:px-5" : "grid-cols-[104px_minmax(0,1fr)] px-3 py-4 hover:bg-hover")}>
      <div className={cn(big && "origin-left scale-[1.4] self-start pt-1 max-md:w-fit max-md:pb-6")}><Fan urls={p.cover ?? []} /></div>
      <div className="min-w-0"><div className={cn("flex items-start justify-between gap-x-8 gap-y-3", big && "max-md:flex-wrap")}><h2 className={cn("min-w-0 font-semibold tracking-[-0.018em]", big ? "text-[21px]/[28px]" : "text-[16px]/[23px]")}><a className="cover line-clamp-2 narrow:line-clamp-none" href={href("p", p.id, ready ? "bill" : "file")}>{p.name}</a></h2>{(big && ready || !REPLAY) && <span className="flex shrink-0 items-center gap-2.5">{big && ready && <Button className="pointer-events-none" variant="primary" tabIndex={-1} aria-hidden="true">See the result</Button>}{!REPLAY && <Row p={p} show={show} person={person} ask={ask} />}</span>}</div>
        <p className="mt-0.5 text-[14.5px] text-ink-2 max-md:mt-2">{show === "bin" && p.gone_at ? <>In the bin since {clock(p.gone_at).slice(0, 10)}{days ? `, deleted on ${clock(new Date(+new Date(p.gone_at) + days * 86400000).toISOString()).slice(0, 10)}` : ""}. </> : show === "done" && p.done_at ? <>Finished on {clock(p.done_at).slice(0, 10)}{p.open_points?.length ? <b className="font-medium text-wait"> with open points: {p.open_points[0]}{p.open_points.length > 1 && ` And ${p.open_points.length - 1} more.`}</b> : "."} </> : null}{isZero(p.claimed) ? (p.unsure_lines ? <>The bill asks for about Rs {money(p.unsure ?? "0")}. A person has to confirm that before Milaan can count it.</> : stage(p)) : <>The {p.pack === "freight" ? "transporter" : "contractor"} asks for Rs {money(p.claimed)}. {ready ? `${standing(p, p.questions, whole)}${p.unsure_lines ? ` The amounts on ${count(p.unsure_lines, "more line")} are read but not confirmed yet.` : ""}` : `${stage(p)}.`}</>}</p>
        {!isZero(p.claimed) && <><Line of={p} className="mt-4 h-2" /><ul className="mt-3 flex flex-wrap gap-x-8 gap-y-2 text-[14px] text-ink-2">{sums.map(([r, word, v]) => <li key={r} className="flex items-center gap-1.5"><Glyph result={r} size={15} />{word} <b className="num font-semibold text-ink">Rs {money(v)}</b></li>)}</ul></>}</div>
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

/** What waits for an engineer, across all bills: a proved difference can be held from here. A clerk is sent to the questions by the bill itself. */
function Waiting({ files, person }: { files: ProjectSummary[]; person: Session }) {
  const engineer = person.role === "engineer", mine = files.filter((p) => engineer && p.progress.stage === "done" && !isZero(p.held)).slice(0, 4), [shown, setShown] = useState<(Decision & { line: BillLine; file: string })[] | null>(null);
  const ids = mine.map((p) => p.id).join();
  useEffect(() => {
    let live = true;
    void Promise.all(mine.map((p) => api.bill(p.id).then((b) => b.lines.filter((l) => l.result === "hold" && !l.decision && difference(l)).map((l) => ({ id: l.id, line: l, file: p.id, title: l.reason.replace(/\. Still open: .*$/, ""), detail: `${[l.item_no, brief(l.description) || l.where].filter(Boolean).join(". ")}\n${p.name}`, primary: `Hold ${rs(difference(l))}`, secondary: "See why" }))).catch(() => []))).then((all) => { if (live) setShown((was) => was ?? all.flat().slice(0, 5).map((d, i) => ({ ...d, collapsed: i > 1 }))); });
    return () => { live = false; };
  }, [ids]);
  if (!mine.length) return null;
  if (shown?.length === 0) return null;
  if (!shown) return <div className="skeleton h-64 max-w-[560px] rounded-[20px]" />;
  return <DecisionInbox key={shown.map((d) => d.id).join()} className="max-w-[560px]" decisions={shown} onDecide={(d, a) => {
    const { line, file } = d as (typeof shown)[number];
    if (a === "secondary") return go("p", file, "bill", line.id);
    api.decide(line.id, "held", "", line.version).then(() => { say("On hold. Saved in the history."); refresh("projects", `bill:${file}`, `project:${file}`, "line:", `record:${file}`, `note:${file}`); }).catch((e: Error) => say(e.message));
  }} />;
}

function NewFile({ open, setOpen, recorded }: { open: boolean; setOpen: (b: boolean) => void; /** The bill of the online copy, which can't read another one. */ recorded?: string }) {
  const [name, setName] = useState(""), [pack, setPack] = useState("construction"), [error, setError] = useState(""), [busy, setBusy] = useState(false), input = useRef<HTMLInputElement>(null);
  const make = async (e: FormEvent) => {
    e.preventDefault();
    if (!name.trim()) { setError("Write what the work was, such as the name of the building."); return input.current?.focus(); }
    setBusy(true);
    try { const p = await api.create(name.trim(), pack); refresh("projects"); setOpen(false); go("p", p.id, "file"); } catch (x) { setError((x as Error).message); }
    setBusy(false);
  };
  return (
    <Dialog open={open} onOpenChange={(o: boolean) => { setOpen(o); setError(""); setName(""); }}>
      <DialogPortal><DialogBackdrop className="fixed inset-0 z-40 bg-black/25" />
        <DialogPopup initialFocus={input} className="fixed top-[22vh] left-1/2 z-50 w-[min(460px,100vw-24px)] -translate-x-1/2 rounded-[20px] bg-raised p-6 shadow-float outline-none narrow:top-4 narrow:p-5" transition={{ type: "spring", stiffness: 320, damping: 30 }}>
          <DialogTitle className="title">{recorded ? "No new bill in this online copy" : playsSaved() ? "No new bill in this edition" : "New bill"}</DialogTitle>
          {recorded ? <><p className="mt-2 text-[15px]/[23px] text-ink-2">It runs without a graphics card, so it can't read new papers. The same program reads them on your own machine. Here you can open a real bill that Milaan has read already.</p>
            <div className="mt-5 flex flex-wrap justify-end gap-2.5"><Button onClick={() => setOpen(false)}>Close</Button><Button variant="primary" onClick={() => { setOpen(false); go("p", recorded, "bill"); }}>Open the recorded bill</Button></div></> : playsSaved() ? <><p className="mt-2 text-[15px]/[23px] text-ink-2">This is the edition for looking around, with papers that Patram read before. It can't read new ones, also on a machine that has a graphics card. For that, stop it and run <code className="rounded bg-hover px-1.5 py-0.5 text-[13.5px]">./milaan.sh setup</code>. Until then, open one of the sample bills in the list.</p>
            <div className="mt-5 flex justify-end"><Button variant="primary" onClick={() => setOpen(false)}>Back to the samples</Button></div></> : <form onSubmit={make} className="mt-5 flex flex-col gap-4">
            <SegmentedControl aria-label="Kind of bill" fullWidth value={pack} onChange={setPack} options={[{ value: "construction", label: "Contractor's bill" }, { value: "freight", label: "Freight bill" }]} />
            <label className="flex flex-col gap-1.5 text-[13.5px] font-medium">What was the work?<input ref={input} className="field h-10 text-[15px] font-normal" value={name} onChange={(e) => { setName(e.target.value); setError(""); }} aria-invalid={!!error} aria-describedby="new-error" /></label>
            <Problem id="new-error">{error}</Problem>
            <div className="flex justify-end gap-2.5"><Button onClick={() => setOpen(false)}>Cancel</Button><Button variant="primary" type="submit" disabled={busy}>Start</Button></div>
          </form>}
        </DialogPopup></DialogPortal>
    </Dialog>
  );
}
