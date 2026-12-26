import { useMemo, useState, type FormEvent } from "react";
import type { Project, Row } from "../types";
import { brief } from "../lib/words";
import { rs } from "../lib/format";
import { Button, Problem } from "./bits";
import { itemWord, nameOf } from "./file";
import { setRight } from "./right";

/** The item of the agreement that a row belongs to, said by a person. Milaan names the one with exactly the same rate, and never links it by itself. */
export function WhichItem({ project, row, hint, className }: { project: Project; row: Row; hint?: string | null; className?: string }) {
  const book = row.kind === "measurement", said = book ? (row.item_no && row.figures.item_no?.read_by === "person" ? row.item_no : null) : row.said_item;
  const items = useMemo(() => {
    const of = (kind: string) => project.papers.filter((p) => p.kind === kind).flatMap((p) => p.rows.filter((r) => r.item_no && (r.kind === "rate_line" || r.kind === "bill_line"))), seen = new Set<string>();
    return [...of("agreement"), ...(book ? of("running_bill") : [])].filter((r) => !seen.has(r.item_no!) && !!seen.add(r.item_no!));
  }, [project, book]);
  const [pick, setPick] = useState(said ?? hint ?? ""), [busy, setBusy] = useState(false), [error, setError] = useState(""), word = itemWord(project).toLowerCase(), who = /^(.+?) said/.exec(row.figures.item_no?.proofs.find((p) => p.kind === "person")?.text ?? "")?.[1];
  if (!items.length) return null;
  const save = async (item_no: string) => {
    setBusy(true); setError("");
    try { await setRight(project.id, row.page_id, { item: { row_id: row.id, item_no } }, item_no ? "Saved. The bill is checked again." : "Milaan decides again"); } catch (e) { setError((e as Error).message); }
    setBusy(false);
  };
  return (
    <form className={className} onSubmit={(e: FormEvent) => { e.preventDefault(); if (!pick) return setError(`Choose the ${word} first.`); void save(pick); }} aria-label={`Which ${word} is this?`} data-testid="which-item">
      <label className="flex flex-col gap-1.5 text-[14px]/[20px]"><span className="font-semibold">Which {word} of the agreement is this?</span>
        <span className="text-ink-2">{said ? `${who ? nameOf(who) : "Somebody"} said that it is ${word} ${said}.` : hint ? `${word.replace(/^./, (c) => c.toUpperCase())} ${hint} has exactly the same rate. Say so if that is the one.` : book ? "The rows below it without a number go with it, down to the next number." : "Compare its rate and unit with the agreement, then choose."}</span>
        <select className="field mt-1 h-9 w-full text-[14px]" value={pick} onChange={(e) => { setPick(e.target.value); setError(""); }}><option value="">Choose the {word}</option>{items.map((r) => <option key={r.item_no} value={r.item_no!}>{r.item_no}. {brief(r.description) || "No words"}{r.figures.rate?.state === "accept" && r.figures.rate.value ? `, ${rs(r.figures.rate.value)}` : ""}</option>)}</select></label>
      <div className="mt-2.5 flex flex-wrap gap-2"><Button type="submit" variant={said === pick ? "secondary" : "primary"} disabled={busy || said === pick}>{busy ? "Saving" : "Save"}</Button>{said && <Button disabled={busy} onClick={() => { setPick(""); void save(""); }}>Take this back</Button>}</div>
      <Problem>{error}</Problem>
    </form>
  );
}
