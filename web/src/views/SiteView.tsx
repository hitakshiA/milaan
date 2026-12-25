import { useState } from "react";
import type { Project } from "../types";
import { SegmentedControl } from "../kit/affectui/segmented-control";
import { api, type SiteList } from "../lib/api";
import { amount, count, rs } from "../lib/format";
import { href } from "../lib/router";
import { useLoad } from "../lib/store";
import { Button, Empty, Failed, Loading } from "../ui/bits";
import { byPage, itemWord } from "../ui/file";
import { Printer } from "../ui/icons";
import { Head } from "../ui/Shell";

const OFFICER: Record<string, string> = { assistant_engineer: "Assistant engineer", engineer_in_charge: "Engineer in charge" };
const why = (s: string) => (s === "random" ? "Picked by chance" : s.replace(/^risk: (.)/, (_, c: string) => c.toUpperCase()).replace("clear that nothing was measured twice", "clear whether anything was measured twice"));

/** On the screen the frame of the program stands still and only the list moves. On paper that would keep every page but the first. */
const PAPER = "html.locked, html.locked body { height: auto; overflow: visible } .app { position: static } tr { break-inside: avoid } .ui-seg, .app > a { display: none !important }";

/** Which measurements to take again at the site. The riskiest rows first, the rest by chance, so nobody can know the list before. */
export function SiteView({ project }: { project: Project }) {
  const load = useLoad(`site:${project.id}`, () => api.sitePlan(project.id)), [who, setWho] = useState("0");
  if (load.error && !load.data) return <Failed load={load} what="The site list" />;
  if (!load.data) return <Loading what="site list" />;
  const plan = load.data, list: SiteList | undefined = plan.lists[Number(who)];
  if (!list?.picks.length) return <Empty title="Nothing to measure again yet"><p>The list appears when the measurements in this file are read and have a rate.</p></Empty>;
  const got = Number(list.percent_covered), want = Number(list.percent_wanted);
  return (
    <><style media="print">{PAPER}</style>
      <Head title="Check at the site" note={<>Papers can agree and still be wrong. So an engineer measures some of the work again. Milaan picks the riskiest places and a few by chance, so nobody can know the list before.<span className="print:hidden"> The printed list has room to write down what was found there.</span><b className="mt-3 hidden font-semibold text-black print:block">{project.name}. List for the {(OFFICER[list.officer] ?? list.officer).toLowerCase()}.</b></>}>
        <SegmentedControl aria-label="Who goes to the site" value={who} onChange={setWho} options={plan.lists.map((l, i) => ({ value: String(i), label: OFFICER[l.officer] ?? l.officer }))} />
        <Button className="print:hidden" onClick={() => print()}><Printer size={16} />Print the list</Button></Head>
      <div className="px-7 pb-12 narrow:px-4">
        <div className="mb-6 flex items-center gap-8 rounded-[16px] bg-sunk px-6 py-5 narrow:gap-5 narrow:px-4"><p className="num text-[34px]/[40px] font-semibold tracking-[-0.03em]">{got}%</p>
          <div className="min-w-0 flex-1"><p className="text-[15px]">of the measured work is on this list: {count(list.picks.length, "place")}, worth {rs(list.value_covered).replace(/\.\d\d$/, "")}</p>
            <div className="relative mt-3 h-1.5 rounded-full bg-press"><i className="block h-full rounded-full bg-tie-line" style={{ width: `${Math.min(100, got)}%` }} /><i className="absolute -top-1 h-3.5 w-0.5 rounded-full bg-ink" style={{ left: `${want}%` }} /></div><p className="mt-2 text-[13.5px] text-ink-3">The rule of the office is {want}%.</p></div></div>
        {/* On a phone every place is a block of its own, with the names of the columns beside the values. The printed list stays a table. */}
        <table className="w-full border-separate border-spacing-0 text-[14px] narrow:block"><caption className="sr-only">Places to measure again</caption>
          <thead className="sticky top-0 z-10 bg-panel narrow:hidden text-left text-[13px] text-ink-3 [&_th]:border-b [&_th]:border-line [&_th]:pb-2.5 [&_th]:font-medium"><tr><th className="pl-3">Where it is written</th><th className="px-4">{itemWord(project)}</th><th>What was measured</th><th className="px-5 text-right">Worth, Rs</th><th>Why this one</th><th className="write hidden w-[150px] pl-5 print:table-cell">Found at site</th></tr></thead>
          <tbody className="narrow:block">{list.picks.map((p) => <tr key={p.row_id} className="relative hover:bg-hover narrow:grid narrow:grid-cols-[minmax(0,1fr)_auto] narrow:gap-x-4 narrow:gap-y-0.5 narrow:border-t narrow:border-line narrow:py-3 [&>td]:border-b [&>td]:border-line [&>td]:py-3 narrow:[&>td]:border-0 narrow:[&>td]:p-0"><td className="pl-3 whitespace-nowrap narrow:whitespace-normal"><a className="cover font-medium" href={href("p", project.id, "page", p.page_id)}>{byPage(project, p.page_id, p.where).replace(/^./, (c) => c.toUpperCase())}</a></td><td className="num px-4 narrow:order-1 narrow:col-span-2"><span className="hidden narrow:inline">{itemWord(project)} </span>{p.item_no}</td><td className="narrow:order-2 narrow:col-span-2">{p.description}</td><td className="num px-5 text-right"><span className="hidden narrow:inline">Worth Rs </span>{amount(p.value)}</td><td className="text-ink-2 narrow:order-3 narrow:col-span-2">{why(p.why)}</td><td className="write hidden print:table-cell" /></tr>)}</tbody></table>
        <p className="mt-6 max-w-[80ch] text-[14px] text-ink-3">{!!plan.not_priced.length && `${count(plan.not_priced.length, "measurement")} ${plan.not_priced.length === 1 ? "is" : "are"} not on this list, because a number in ${plan.not_priced.length === 1 ? "it" : "them"} is not clear yet. `}{plan.text}</p>
      </div>
    </>
  );
}
