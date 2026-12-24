/** Money and quantities arrive as strings and stay strings. Sums use whole numbers, never floats. */
const SCALE = 6;

export function toInt(s: string): bigint {
  const m = /^(-?)(\d*)(?:\.(\d*))?$/.exec(s.trim());
  if (!m) return 0n;
  const n = BigInt((m[2] || "0") + (m[3] ?? "").slice(0, SCALE).padEnd(SCALE, "0"));
  return m[1] ? -n : n;
}
export function fromInt(n: bigint, places = 2): string {
  const cut = 10n ** BigInt(SCALE - places), neg = n < 0n, a = ((neg ? -n : n) + cut / 2n) / cut, s = a.toString().padStart(places + 1, "0");
  return (neg && a !== 0n ? "-" : "") + (places ? `${s.slice(0, -places)}.${s.slice(-places)}` : s);
}
export const add = (...xs: (string | null | undefined)[]) => fromInt(xs.reduce((t, x) => t + toInt(x ?? "0"), 0n));
export const minus = (a: string, b: string) => fromInt(toInt(a) - toInt(b));
export const cmp = (a: string, b: string) => { const d = toInt(a) - toInt(b); return d < 0n ? -1 : d > 0n ? 1 : 0; };
export const isZero = (s: string | null | undefined) => !s || toInt(s) === 0n;
export const share = (part: string, whole: string) => (isZero(whole) ? 0 : Number((toInt(part) * 100000n) / toInt(whole)) / 1000);

/** 1234567.00 -> 12,34,567.00 */
export function group(s: string): string {
  const m = /^(-?)(\d+)(\.\d+)?$/.exec(s);
  if (!m) return s;
  const [, sign, whole, rest = ""] = m;
  const w = whole.length > 3 ? `${whole.slice(0, -3).replace(/\B(?=(\d{2})+$)/g, ",")},${whole.slice(-3)}` : whole;
  return (sign ? "\u2212" : "") + w + rest;
}
export const paise = (s: string) => fromInt(toInt(s));
export const amount = (s: string | null | undefined) => (s == null ? "—" : group(paise(s)));
export const rs = (s: string | null | undefined) => (s == null ? "—" : `Rs ${amount(s)}`);
export const qty = (s: string | null | undefined) => (s == null ? "—" : group(s));

export const day = (s: string | null | undefined) => { const m = /^(\d{4})-(\d\d)-(\d\d)/.exec(s ?? ""); return m ? `${m[3]}-${m[2]}-${m[1]}` : s ?? ""; };
export const clock = (s: string) => { const d = new Date(s); return Number.isNaN(+d) ? s : `${String(d.getDate()).padStart(2, "0")}-${String(d.getMonth() + 1).padStart(2, "0")}-${d.getFullYear()} ${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`; };
export const count = (n: number, one: string, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;
