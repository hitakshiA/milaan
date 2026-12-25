import { Key } from "./bits";
import { Window } from "./Sure";

export const APPLE = /Mac|iPhone|iPad/.test(navigator.platform);
/** Every key that does something, in one place. */
export const KEYS: [string, [string[], string][]][] = [
  ["Everywhere", [[[APPLE ? "⌘" : "Ctrl", "K"], "Find a bill, screen, line or page"], [["Shift", "?"], "This list"], [["Esc"], "Back, or close"]]],
  ["A line of the bill", [[["["], "Line before"], [["]"], "Next line"], [["J"], "Next check"], [["K"], "Check before"], [["P"], "Approve a line on which the papers agree"], [["H"], "Hold it"], [["A"], "Approve it anyway, with a reason"]]],
  ["A page", [[["["], "Page before"], [["]"], "Next page"]]],
  ["Questions for you", [[["Enter"], "Save what you typed"], [["1"], "Take the first choice, and so on"], [["?"], "I can't read it"]]],
];

export const KeyList = () => (
  <div className="grid grid-cols-2 gap-x-10 gap-y-7 max-[700px]:grid-cols-1">{KEYS.map(([where, rows]) => <section key={where}><h2 className="text-[14.5px] font-semibold">{where}</h2><dl className="mt-1.5">{rows.map(([keys, what]) => <div key={what} className="flex items-center justify-between gap-4 py-1.5 text-[14px]"><dt className="text-ink-2">{what}</dt><dd className="flex gap-1">{keys.map((k) => <Key key={k}>{k}</Key>)}</dd></div>)}</dl></section>)}</div>);

export const Keys = ({ open, close }: { open: boolean; close: () => void }) => <Window open={open} close={close} title="Keyboard" width={640}><div className="mt-5"><KeyList /></div></Window>;
