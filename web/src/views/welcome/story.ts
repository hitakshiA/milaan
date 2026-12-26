import data from "../../assets/story/story.json";
import { amount } from "../../lib/format";
import { brief, unit } from "../../lib/words";
export { brief, unit };

/** A real file as Milaan read, proved and checked it, with its whole pages. samples/story.py writes them from a running server; no figure and no answer is typed here. */
export type At = [left: number, top: number, width: number, height: number];      // percent of the picture
export interface Cut { image: string; w: number; h: number }
export interface Page extends Cut { title: string; figures: { key: string; text: string; at: At }[] }
interface Bill { item_no: string; description: string; unit: string; claimed_qty: string; claimed_rate: string; agreed_rate: string; claimed_amount: string; result: string; payable_amount: string | null; waiting_amount: string | null }
export interface Sums { claimed: string; payable: string; held: string; waiting: string }
interface Story {
  file: { name: string; about: string; pages: number; credit: string; source: string };
  wall: Cut & { pages: { kind: string; at: At }[] };
  lines: Bill[]; money: Sums; names: Record<string, string>;
  read: { text: string; at: At }[];
  agree: { line: Bill; book: Page; bill: Page; agreement: Page; limit: string };
  clash: { line: Bill; held: string; why: string; ends: string };
  checks: { asks: string; stage: string }[];
  tries: (Bill & { measured: string; limit: string })[];
  wanted: Cut & { at: At; text: string; where: string; rupees: string; said: string; by: string[]; before: Sums; after: Sums; line: Bill };
  asked: { q: string; lang: string; text: string; none: boolean; picture: (Cut & { at: At }) | null }[];
}
export const story = data as unknown as Story;
const files = import.meta.glob<string>("../../assets/story/*.{jpg,webp}", { eager: true, import: "default" });
export const picture = (name: string) => files[`../../assets/story/${name}`]!;

export const stem = (file: string) => file.replace(/\.\w+$/, "");

/** Whole rupees, as on the page. */
export const rupees = (s: string | null) => amount(s).replace(/\.00$/, "");
export const WORD: Record<string, "pay" | "hold" | "ask"> = { pass: "pay", note: "pay", hold: "hold", ask: "ask", cannot_check: "ask" };
export const called = (l: { item_no: string; description: string }) => story.names[l.item_no] ?? brief(l.description);
