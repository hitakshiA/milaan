import data from "../../assets/story/story.json";

/** One item of a real bill as Milaan read and proved it. samples/story.py writes the file from a running server; nothing here is typed by hand. */
export type At = [left: number, top: number, width: number, height: number];      // percent of the picture
interface Cut { image: string; w: number; h: number }
export interface Row { id: string; name: string; sizes: { text: string; at: At }[]; quantity: string; at: At }
export interface Sheet extends Cut { title: string; figures: { text: string; at: At }[] }
interface Story {
  file: { name: string; about: string; pages: number; credit: string; source: string };
  item: string; what: string; unit: string;
  book: Cut & { title: string; rows: Row[]; before: string; total: { text: string; at: At }; open: { name: string; at: At }[]; grid: { x: number[]; y: [number, number][]; head: number } };
  first: { id: string; text: string; sure: number } | null;      // the first look that was surest of itself and wrong
  agreed: Sheet; billed: Sheet;
  asked: { q: string; lang: string; text: string; none: boolean; picture: (Cut & { at: At }) | null }[];
}
export const story = data as unknown as Story;
const files = import.meta.glob<string>("../../assets/story/*.jpg", { eager: true, import: "default" });
export const picture = (c: Cut) => files[`../../assets/story/${c.image}`]!;

/** A misreading that happens with this ink: which figure another one is easily taken for. */
const SLIP: Record<string, string> = { "0": "6", "1": "7", "2": "7", "3": "8", "4": "9", "5": "6", "6": "0", "7": "1", "8": "3", "9": "4" };
export const misread = (s: string) => { const i = s.search(/[1-9]/); return s.slice(0, i) + SLIP[s[i]!] + s.slice(i + 1); };
export const sizes = (r: Row) => r.sizes.map((s) => s.text).join(" × ");
