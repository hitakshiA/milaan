/** Item 26 of a real bill, the floors of a school, as three papers have it. Every figure, place and certainty below is what Milaan read and found; nothing is made up for this page. */
export type At = [x: number, y: number, w: number, h: number];      // percent of the picture
const at = (x0: number, y0: number, x1: number, y1: number): At => [x0 * 100, y0 * 100, (x1 - x0) * 100, (y1 - y0) * 100];

export interface Room { id: string; name: string; length: string; breadth: string; quantity: string; box: At; sizes: [At, At, At]; sure: number }
export const ROOMS: Room[] = [
  { id: "r1", name: "Class room 1", length: "3.70", breadth: "4.40", quantity: "16.28", sure: 0.87, box: at(0.9, 0.165, 0.983, 0.212), sizes: [at(0.494, 0.182, 0.507, 0.211), at(0.59, 0.176, 0.655, 0.214), at(0.7, 0.172, 0.777, 0.207)] },
  { id: "r2", name: "Class room 2", length: "5.20", breadth: "4.40", quantity: "22.88", sure: 0.99, box: at(0.9, 0.217, 0.994, 0.26), sizes: [at(0.499, 0.238, 0.51, 0.264), at(0.588, 0.227, 0.658, 0.265), at(0.69, 0.234, 0.768, 0.268)] },
  { id: "r3", name: "Class room 3", length: "5.20", breadth: "4.40", quantity: "22.88", sure: 0.99, box: at(0.9, 0.27, 0.994, 0.312), sizes: [at(0.486, 0.291, 0.5, 0.323), at(0.58, 0.285, 0.65, 0.319), at(0.694, 0.274, 0.774, 0.316)] },
  { id: "r4", name: "Class room 4", length: "5.20", breadth: "4.40", quantity: "22.88", sure: 0.99, box: at(0.893, 0.323, 0.985, 0.368), sizes: [at(0.485, 0.358, 0.497, 0.392), at(0.58, 0.347, 0.643, 0.383), at(0.692, 0.334, 0.765, 0.371)] },
  { id: "r5", name: "Small room", length: "1.35", breadth: "4.40", quantity: "5.94", sure: 0.99, box: at(0.897, 0.38, 0.972, 0.428), sizes: [at(0.489, 0.42, 0.504, 0.449), at(0.59, 0.417, 0.661, 0.453), at(0.69, 0.389, 0.764, 0.43)] },
  { id: "r6", name: "Corridor", length: "22.30", breadth: "1.60", quantity: "35.68", sure: 0.99, box: at(0.885, 0.447, 0.985, 0.487), sizes: [at(0.495, 0.481, 0.507, 0.511), at(0.588, 0.463, 0.67, 0.507), at(0.698, 0.453, 0.76, 0.491)] },
];
/** Patram's first look at the first row, and how sure it was. The sum on the paper showed that it was wrong. */
export const FIRST = { id: "r1", text: "66.28", sure: 0.91 };
export const BEFORE = "117.46", TOTAL = "244.00", LIMIT = "243.80", RATE = "1261.40", BILLED = "307529.00";
export const PLACE = { total: at(0.881, 0.518, 0.985, 0.563), limit: at(0.877, 0.574, 0.992, 0.62), rate: at(0.51, 0.624, 0.822, 0.7) };
export const GRID = { x: [3, 9.42, 45.78, 57.77, 67.85, 77.84, 87.4, 100], y: [16.9, 22.3, 27.7, 33.7, 40.2, 45.9, 51.2, 57.1, 63.5], head: [1, 16.6] as const };
/** A misreading that happens with this ink: which figure another one is easily taken for. */
const SLIP: Record<string, string> = { "0": "6", "1": "7", "2": "7", "3": "8", "4": "9", "5": "6", "6": "0", "7": "1", "8": "3", "9": "4" };
export const misread = (s: string) => { const i = s.search(/[1-9]/); return s.slice(0, i) + SLIP[s[i]!] + s.slice(i + 1); };
