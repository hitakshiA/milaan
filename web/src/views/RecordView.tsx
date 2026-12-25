import { useMemo, useRef, useState } from "react";
import type { Project } from "../types";
import { cn } from "../kit/cn";
import { SegmentedControl } from "../kit/affectui/segmented-control";
import { TracingBeam } from "../kit/aceternity/tracing-beam";
import { api } from "../lib/api";
import { clock, count } from "../lib/format";
import { useLoad } from "../lib/store";
import { fieldName, RESULT } from "../lib/words";
import { Avatar } from "../ui/Avatar";
import { Empty, Failed, Loading, Tooltip } from "../ui/bits";
import { itemWord } from "../ui/file";
import { ArrowRight, LockSimple, SealCheck } from "../ui/icons";
import { Head, Mark } from "../ui/Shell";

const WHAT: Record<string, string> = { read: "Read", solved: "Proved figures on", answered: "Answered", decided: "Decided", exported: "Sent out", release_changed: "Changed the release", uploaded: "Added", checked: "Checked", created: "Made the file", read_failed: "Could not read", set_aside: "Set aside, not read,", opened: "Made the file", read_anyway: "Asked to read after all" };
const NAMES: Record<string, string> = { ...RESULT, paid: "Paid", held: "Held", accepted_with_reason: "Accepted with a reason" };
const say = (s: string | null) => { if (!s) return ""; if (/[0-9a-f]{24}/.test(s)) return s.replace(/([0-9a-f]{8})[0-9a-f]{16,}/g, "$1").replace(/:(?=\S)/g, " ").replace(/ (?=(check|questions) )/g, ", "); const [, word = s, why = ""] = /^(\w+)(: .*)?$/s.exec(s) ?? []; return (NAMES[word] ?? word) + why; };
const machine = (who: string) => !who.includes("@") && /milaan|system/i.test(who);

export function RecordView({ project }: { project: Project }) {
  const bill = useLoad(`bill:${project.id}`, () => api.bill(project.id)), load = useLoad(`record:${project.id}`, () => api.record(project.id)), [only, setOnly] = useState<"all" | "people" | "machine">("all"), scroller = useRef<HTMLDivElement>(null);
  // The record names lines and figures by their id. People know them by item and page.
  const rows = useMemo(() => new Map(project.papers.flatMap((p) => p.rows.flatMap((r) => Object.values(r.figures).map((f) => [f.id, `${p.title}, ${r.description || r.kind.replace(/_/g, " ")}, ${fieldName(f.field).toLowerCase()}`] as const)))), [project]);
  if (load.error && !load.data) return <Failed load={load} what="The record" />;
  if (!load.data) return <Loading what="record" />;
  const { sealed, problem } = load.data, events = [...load.data.events].reverse(), shown = events.filter((e) => only === "all" || machine(e.who) === (only === "machine"));
  const about = (s: string) => { const m = /^(line|figure|page) (\S+)(?: \(\w+ \d+\))?$/.exec(s); if (!m) return s; const l = bill.data?.lines.find((x) => x.id === m[2]); if (m[1] === "page") { const p = project.papers.find((x) => x.page_ids.includes(m[2]!)); return p ? `${p.title}${p.page_ids.length > 1 ? `, page ${p.page_ids.indexOf(m[2]!) + 1} of ${p.page_ids.length}` : ""}` : s; } return m[1] === "line" ? (l ? `${itemWord(project)} ${l.item_no}, ${l.description}` : s) : rows.get(m[2]!) ?? s; };
  const days = [...new Set(shown.map((e) => clock(e.at).slice(0, 10)))];
  return (
    <div ref={scroller} className="absolute inset-0 overflow-auto">
      <Head title="Record">{events.length > 0 && <SegmentedControl aria-label="Whose lines" value={only} onChange={setOnly} options={[{ value: "all", label: "Everything" }, { value: "people", label: "People" }, { value: "machine", label: "Milaan" }]} />}</Head>
      {!events.length ? <Empty title="Nothing has happened yet"><p>Every reading, answer and decision will be listed here, with who and when.</p></Empty> : (
        <div className="record mx-7 mb-14 max-w-[980px]">
          <p className={cn("mb-8 flex items-center gap-3 rounded-[14px] px-4 py-3 text-[14.5px]", sealed ? "bg-tie-soft" : "bg-hold-soft text-hold")}>{sealed ? <SealCheck size={22} weight="fill" className="shrink-0 text-tie" /> : <LockSimple size={22} weight="fill" className="shrink-0" />}<span><b className="font-semibold">{sealed ? "The record is whole." : "The seal is broken."}</b> {sealed ? "Each line carries the seal of the line before it, so a changed line would show." : `${problem ?? "A line was changed after it was written"}.`}</span></p>
          <TracingBeam scroller={scroller} broken={!sealed}>
            {days.map((d) => <section key={d} className="pb-6 pl-9"><h2 className="num mb-2 text-[14px] font-semibold text-ink-3">{d}</h2>
              <ol aria-label={`${count(shown.length, "line")} in the record`}>{shown.filter((e) => clock(e.at).startsWith(d)).map((e) => { const after = say(e.after), before = say(e.before); return (
                <li key={e.seal} className="group -ml-3 grid grid-cols-[52px_24px_minmax(0,1fr)_auto] items-start gap-3 rounded-[10px] py-2.5 pr-3 pl-3 hover:bg-hover"><time className="num text-[13.5px]/[24px] text-ink-3">{clock(e.at).slice(11)}</time>{machine(e.who) ? <span className="grid size-6 place-items-center"><Mark size={18} /></span> : <Avatar name={e.who} />}
                  <p className="min-w-0 text-[14.5px]/[24px]"><span className="text-ink-2">{e.who}</span> <b className="font-semibold">{(WHAT[e.what] ?? e.what).toLowerCase()}</b> {about(e.about)}{(before || after) && <span className="ml-2 inline-flex items-center gap-1.5 rounded-md bg-hover px-2 text-[13.5px]">{before && <><span className="text-ink-3">{before}</span><ArrowRight size={12} className="text-ink-3" /></>}<b className="font-semibold">{after}</b></span>}</p>
                  <Tooltip content={`Seal ${e.seal.slice(0, 24)}, release ${e.release}`} side="left"><span tabIndex={0} className="num rounded text-[13px]/[24px] text-ink-3">{e.seal.slice(0, 8)}</span></Tooltip></li>); })}</ol></section>)}
          </TracingBeam>
        </div>
      )}
    </div>
  );
}
