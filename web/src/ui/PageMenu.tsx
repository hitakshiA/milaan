import type { LivePage } from "../lib/api";
import { api } from "../lib/api";
import { DropdownMenu, type DropdownMenuItem } from "../kit/affectui/dropdown-menu";
import { refresh } from "../lib/store";
import { PAPER } from "../lib/words";
import type { PaperKind } from "../types";
import { IconButton, say } from "./bits";
import { ArrowClockwise, ArrowCounterClockwise, DotsThree, EyeSlash, Eye, Tag, ArrowsDownUp, Rows, CheckCircle } from "./icons";

const KINDS: PaperKind[] = ["running_bill", "measurement_book", "agreement", "last_bill", "test_report", "invoice", "other"], FREIGHT: PaperKind[] = ["freight_bill", "lorry_receipt", "rate_contract", "other"];

/** What a person can put right on a page: which way up it is, which paper it is, and whether it belongs here at all. */
export function PageMenu({ project, pack, page, kind, pages = 1, className }: { project: string; pack: string; page: Pick<LivePage, "id" | "state" | "said_kind" | "rows_missing">; kind?: string; pages?: number; className?: string }) {
  const fix = (body: Parameters<typeof api.fixPage>[1], done: string) => void api.fixPage(page.id, body).then(() => { say(done); refresh(`project:${project}`, `pages:${project}`, `bill:${project}`, `questions:${project}`, `record:${project}`, "rows:", "line:", "reading:", "projects"); }).catch((e: Error) => say(e.message));
  const busy = page.state === "waiting" || page.state === "reading", items: DropdownMenuItem[] = page.state === "out" ? [{ label: "Put it back", icon: <Eye size={17} />, onSelect: () => fix({ out: false }, "The page counts again") }] : [
    { label: "Turn right", icon: <ArrowClockwise size={17} />, disabled: busy || page.state === "aside", onSelect: () => fix({ turn: 90 }, "Turned. The page is read again.") },
    { label: "Turn left", icon: <ArrowCounterClockwise size={17} />, disabled: busy || page.state === "aside", onSelect: () => fix({ turn: 270 }, "Turned. The page is read again.") },
    { label: "Turn upside down", icon: <ArrowsDownUp size={17} />, disabled: busy || page.state === "aside", onSelect: () => fix({ turn: 180 }, "Turned. The page is read again.") },
    { label: pages > 1 ? "This paper is" : "This page is", icon: <Tag size={17} />, divider: true, disabled: busy, submenu: [...(pack === "freight" ? FREIGHT : KINDS).map((k) => ({ label: PAPER[k], type: "radio" as const, checked: k === kind, onSelect: () => fix({ kind: k, whole_paper: pages > 1 }, `Sorted as: ${PAPER[k].toLowerCase()}`) })), ...(page.said_kind ? [{ label: "Let Milaan decide", divider: true, onSelect: () => fix({ kind: "", whole_paper: pages > 1 }, "Milaan decides again") }] : [])] },
    page.rows_missing ? { label: "Every row is there now", icon: <CheckCircle size={17} />, disabled: busy, onSelect: () => fix({ rows_missing: false }, "Saved in the history") } : { label: "A row is missing here", description: "Then nothing is held for what this page lacks", icon: <Rows size={17} />, disabled: busy, onSelect: () => fix({ rows_missing: true }, "Saved. The bill is checked again.") },
    { label: "Leave this page out", description: "It stays in the history", icon: <EyeSlash size={17} />, divider: true, disabled: busy, onSelect: () => fix({ out: true }, "Left out. The bill is checked again.") },
    ...(pages > 1 ? [{ label: `Leave all ${pages} pages of this paper out`, icon: <EyeSlash size={17} />, disabled: busy, onSelect: () => fix({ out: true, whole_paper: true }, "Left out. The bill is checked again.") }] : [])];
  return <DropdownMenu align="end" width={270} aria-label="Put this page right" items={items} trigger={({ triggerProps }) => <IconButton {...triggerProps} label="Put this page right" className={className}><DotsThree size={20} weight="bold" /></IconButton>} />;
}
