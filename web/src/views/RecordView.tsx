import { useMemo, useRef, useState } from "react";
import type { Event as Entry, Project } from "../types";
import { cn } from "../kit/cn";
import { SegmentedControl } from "../kit/affectui/segmented-control";
import { api, REPLAY } from "../lib/api";
import { clock, count, rs } from "../lib/format";
import { useLoad } from "../lib/store";
import { brief, fieldName, PAPER_SHORT, RESULT } from "../lib/words";
import { Avatar } from "../ui/Avatar";
import { Empty, Failed, finger, IconButton, Loading } from "../ui/bits";
import { Spine } from "../ui/Spine";
import { lineTag, nameOf, pageTitle, paperOf } from "../ui/file";
import { ArrowRight, CaretDown, LockSimple, SealCheck } from "../ui/icons";
import { Notes } from "../ui/Notes";
import { Head, Mark } from "../ui/Shell";

const WHAT: Record<string, string> = { read: "Read", solved: "Proved numbers on", answered: "Gave an answer for", decided: "Decided", exported: "Downloaded", shadow: "Would have approved", renamed: "Gave another name to", finished: "Finished", taken_up_again: "Took up again", put_in_bin: "Put in the bin", taken_from_bin: "Took out of the bin", deleted_for_good: "Deleted for good", page_turned: "Turned", paper_named: "Sorted", page_left_out: "Left out", page_put_back: "Put back", row_missing: "Missed a row on", row_typed: "Typed a row on", row_taken_out: "Took a typed row out of", item_named: "Said which item it is, on", rows_complete: "Found every row on", noted: "Wrote a note on", release_changed: "Changed the program version for", uploaded: "Added", added: "Added", checked: "Checked", created: "Opened", read_failed: "Could not read", set_aside: "Set aside, not read,", opened: "Opened", read_anyway: "Asked to read after all" };
const NAMES: Record<string, string> = { ...PAPER_SHORT, ...RESULT, paid: "Approved", held: "Held", accepted_with_reason: "Approved with a reason" };
const SEALED = /(?:\b(\w+):)?\b([0-9a-f]{64})\b/g, OF: Record<string, string> = { sha256: "Fingerprint of the file", papers: "Fingerprint of the papers", check: "Fingerprint of the check", questions: "Fingerprint of the questions" };
/** The value of a line in words. Fingerprints are kept behind its lock. */
const say = (s: string | null) => { const t = (s ?? "").replace(SEALED, "").trim(), [, word = t, why = ""] = /^(\w+)(: .*)?$/s.exec(t) ?? []; return (NAMES[word] ?? word) + why; };
const machine = (who: string) => !who.includes("@") && /milaan|patram|system/i.test(who);
/** Many pages or files, one after the other, by the same hand: one line that opens. What a person answered or decided always keeps its own line. */
const BULK = /^(page|file) /, runs = (list: Entry[]) => list.reduce<Entry[][]>((all, e) => { const run = all.at(-1), was = run?.[0]; if (was && was.who === e.who && was.what === e.what && BULK.test(e.about) && BULK.exec(was.about)?.[1] === BULK.exec(e.about)![1]) run!.push(e); else all.push([e]); return all; }, []).flatMap((r) => (r.length > 2 ? [r] : r.map((e) => [e])));

export function RecordView({ project }: { project: Project }) {
  const bill = useLoad(`bill:${project.id}`, () => api.bill(project.id)), load = useLoad(`record:${project.id}`, () => api.record(project.id)), [only, setOnly] = useState<"all" | "people" | "machine">("all"), scroller = useRef<HTMLDivElement>(null);
  // The record names lines, figures and files by their id. People know them by item, page and file name.
  const figures = useMemo(() => new Map(project.papers.flatMap((p) => [...Object.values(p.fields).map((f) => [f.id, `${pageTitle(project, { id: f.box?.page_id ?? p.page_ids[0] ?? "", number: 1 })}, ${fieldName(f.field).toLowerCase()}`] as const), ...p.rows.flatMap((r) => Object.values(r.figures).map((f) => [f.id, `${pageTitle(project, { id: r.page_id, number: 1 })}, ${r.description ? brief(r.description) : fieldName(r.kind).toLowerCase()}${Object.keys(r.figures).length > 1 ? `, ${fieldName(f.field).toLowerCase()}` : ""}`] as const))])), [project]);
  if (load.error && !load.data) return <Failed load={load} what="The history" />;
  if (!load.data) return <Loading what="history" />;
  const { sealed, problem } = load.data, events = [...load.data.events].reverse(), shown = events.filter((e) => only === "all" || machine(e.who) === (only === "machine")), files = new Map(events.flatMap((e) => (e.what === "added" && e.after ? [[e.about, say(e.after)] as const] : [])));
  // What a visitor of the online copy does is put behind the recording, so it is younger than the build. The server never checked such a line.
  const loose = new Set(REPLAY ? events.filter((e) => +new Date(e.at) > parseInt(__BUILD__, 36)) : []);
  const about = (e: Entry) => {
    const [, kind = "", id = "", more = ""] = /^(line|figure|page|file|result|project|\d+ figures from)\b(?: ([^\s,]+))?(?: \(\w+ \d+)?(.*?)\)?$/.exec(e.about) ?? [];
    if (e.what === "shadow") { const m = /(\d+) lines, ([\d.]+)$/.exec(e.after ?? ""); return m ? `${count(+m[1]!, "line")}, ${rs(m[2]!)}` : ""; }
    if (kind === "project") return "this bill";
    if (kind === "result") return `the result${+id > 1 ? `, version ${id}` : ""}`;
    if (kind === "file") return files.get(e.about) ?? "a file";
    if (kind === "page") return paperOf(project, id) ? pageTitle(project, { id, number: 1 }) : "a page";
    if (kind === "line") { const l = bill.data?.lines.find((x) => x.id === id); return l ? [lineTag(project, l).replace(/^./, (c) => c.toLowerCase()), brief(l.description)].filter(Boolean).join(", ") : "a line of the bill"; }
    if (kind) return `${kind === "figure" ? "" : `${kind.split(" ")[0]} numbers, the first in `}${figures.get(id) ?? "a number"}${more.replace(/^, does not match the ink, a/, "; it does not match the ink, so a").replace(/^, the/, "; the")}`;
    return e.about;
  };
  const line = (e: Entry, inside = false) => <Line key={`${e.at} ${e.seal} ${e.about}`} e={e} about={about(e)} loose={loose.has(e)} inside={inside} />;
  const days = [...new Set(shown.map((e) => clock(e.at).slice(0, 10)))];
  return (
    <div ref={scroller} className="absolute inset-0 overflow-auto">
      <Head title="History" note="Everything that happened to this bill, newest first: what Milaan read, what people answered, and what was decided.">{events.length > 0 && <SegmentedControl aria-label="Whose lines" value={only} onChange={setOnly} options={[{ value: "all", label: "Everything" }, { value: "people", label: "By people" }, { value: "machine", label: "By Milaan" }]} />}</Head>
      {!events.length ? <Empty title="Nothing has happened yet"><p>Every reading, answer and decision will be listed here, with who and when.</p></Empty> : (
        <div className="record mx-7 mb-14 max-w-[980px] narrow:mx-4">
          <p className={cn("mb-8 flex items-center gap-3 rounded-[14px] px-4 py-3 text-[14.5px]", sealed ? "bg-tie-soft" : "bg-hold-soft text-hold")}>{sealed ? <SealCheck size={22} weight="fill" className="shrink-0 text-tie" /> : <LockSimple size={22} weight="fill" className="shrink-0" />}<span><b className="font-semibold">{sealed ? "Nothing was changed afterwards." : "A line was changed afterwards."}</b> {sealed ? "Each line is locked to the one before it, so a later change would show at once." : `${problem ?? "A line was changed after it was written"}.`}{sealed && !!loose.size && ` ${count(loose.size, "line")} from your own visit ${loose.size === 1 ? "was" : "were"} added and locked in this browser only.`}</span></p>
          {!REPLAY && <Notes project={project.id} className="mb-9 max-w-[640px]" />}
          <Spine scroller={scroller} broken={!sealed}>
            {days.map((d) => { const today = shown.filter((e) => clock(e.at).startsWith(d)); return <section key={d} className="pb-6 pl-9 narrow:pl-7"><h2 className="num mb-2 text-[14px] font-semibold text-ink-3">{d}</h2>
              <ol aria-label={`${count(today.length, "line")} on ${d}`}>{runs(today).map((r) => (r.length > 1 ? <Run key={`${r.at(-1)!.at} ${r.at(-1)!.seal}`} list={r} line={line} /> : line(r[0]!)))}</ol></section>; })}
          </Spine>
        </div>
      )}
    </div>
  );
}

const ROW = "grid grid-cols-[52px_24px_minmax(0,1fr)_32px] items-start gap-3 rounded-[10px] px-3 py-2.5 touch:grid-cols-[42px_24px_minmax(0,1fr)_44px] narrow:gap-2";
const Who = ({ who }: { who: string }) => (machine(who) ? <span className="grid size-6 place-items-center"><Mark size={18} /></span> : <Avatar name={who} />);
const Did = ({ e, children }: { e: Entry; children: string }) => <><span className="text-ink-2" title={machine(e.who) ? undefined : e.who}>{nameOf(e.who)}</span> <b className="font-semibold">{(/^result/.test(e.about) && e.what === "solved" ? "Worked out" : e.what === "exported" && /^note/.test(e.after ?? "") ? "Copied or printed" : WHAT[e.what] ?? e.what.replace(/_/g, " ")).toLowerCase()}</b> {children}</>;
const Value = ({ before = "", after }: { before?: string; after: string }) => (after ? <span className="ml-2 inline-flex items-center gap-1.5 rounded-md bg-hover px-2 text-[13.5px] narrow:ml-0 narrow:flex narrow:w-fit">{before && <><span className="text-ink-3">{before}</span><ArrowRight size={12} className="text-ink-3" /></>}<b className="font-semibold">{after}</b></span> : null);

/** One line of the record. Its lock opens to the fingerprints, for whoever has to compare them. */
function Line({ e, about, loose, inside }: { e: Entry; about: string; loose: boolean; inside: boolean }) {
  const [open, setOpen] = useState(false), quiet = e.what === "shadow" || e.what === "release_changed" || e.what === "added";
  const prints: [string, string][] = [["Lock of this line", loose ? `${e.seal} (made in your browser, not part of the recording)` : e.seal], ...[...(e.after ?? "").matchAll(SEALED)].map((m): [string, string] => [OF[m[1] ?? ""] ?? "Fingerprint of the reading", m[2]!]), ...(e.what === "release_changed" && e.before ? [["Program version before", e.before] as [string, string]] : []), ["Program version", e.release], ...(finger() && !machine(e.who) ? [["Sign-in name", e.who] as [string, string]] : [])];
  return (
    <li className="-mx-3"><div className={cn(ROW, "hover:bg-hover")}><time className="num text-[13.5px]/[24px] text-ink-3">{clock(e.at).slice(11)}</time>{inside ? <span /> : <Who who={e.who} />}
      <div className="min-w-0 text-[14.5px]/[24px]"><p>{inside ? about : <Did e={e}>{about}</Did>}{!quiet && <Value before={say(e.before)} after={say(e.after)} />}</p>
        {open && <dl className="num mt-1.5 mb-1 grid grid-cols-[170px_minmax(0,1fr)] gap-x-4 gap-y-1 text-[13px]/[19px] narrow:grid-cols-1 narrow:gap-y-0">{prints.map(([k, v]) => <div key={k} className="contents"><dt className="text-ink-3">{k}</dt><dd className="break-all whitespace-normal text-ink-2 narrow:mb-2">{v}</dd></div>)}</dl>}</div>
      <IconButton label={open ? "Close the lock" : "The lock of this line"} side="left" aria-expanded={open} className="-my-1 text-ink-3 touch:-my-2.5" onClick={() => setOpen(!open)}><LockSimple size={14} /></IconButton></div></li>
  );
}

function Run({ list, line }: { list: Entry[]; line: (e: Entry, inside?: boolean) => React.ReactNode }) {
  const [open, setOpen] = useState(false), e = list[0]!, to = clock(e.at).slice(11), from = clock(list.at(-1)!.at).slice(11), all = new Set(list.map((x) => say(x.after))), kind = BULK.exec(e.about)![1]!;
  return (
    <li className="-mx-3"><button type="button" aria-expanded={open} onClick={() => setOpen(!open)} className={cn(ROW, "w-full text-left hover:bg-hover")}><time className="num text-[13.5px]/[24px] text-ink-3">{to}</time><Who who={e.who} />
      <span className="min-w-0 text-[14.5px]/[24px]"><Did e={e}>{count(list.length, kind)}</Did>{from !== to && <span className="num text-ink-3">, from {from} to {to}</span>}{all.size === 1 && <Value after={[...all][0]!} />}</span>
      <span className="grid h-6 place-items-center text-ink-3"><CaretDown size={14} className={cn("transition-transform", !open && "-rotate-90")} /></span></button>
      {open && <ol aria-label={count(list.length, kind)} className="px-3 pb-2">{list.map((x) => line(x, true))}</ol>}</li>
  );
}
