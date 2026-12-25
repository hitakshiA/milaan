import { useEffect, useRef, type RefObject } from "react";
import type { Result } from "../types";

const TONE: Record<Result, string> = { pass: "var(--tie-line)", note: "var(--tie-line)", hold: "var(--hold-line)", ask: "var(--wait-line)", cannot_check: "var(--ink-3)" };

/** The part of the screen the knot can be seen in: when it has scrolled out of its column, the tapes go with it. */
const columns = new WeakMap<Element, Element>();
const column = (e: Element, room: Element) => { let c = columns.get(e); if (!c) { for (c = e.parentElement!; c !== room && !/auto|scroll/.test(getComputedStyle(c).overflowY); c = c.parentElement!); columns.set(e, c); } return c.getBoundingClientRect(); };

/** The file tape. It runs from each boxed figure on the pages to the sum beside them. When the papers agree every tape meets in one knot.
 *  When they do not, the tapes of each page stop apart from the others. An open figure has a dashed tape.
 *  A tape leaves a box at the bottom and follows the ruled line, at the share of the page's height that `under` gives; it runs under a page that lies in between.
 *  It reads the places of `[data-fig]` and `[data-knot]` inside `room`, so it follows any pan, zoom or resize. */
export function Thread({ room, result, ids, lead, under }: { room: RefObject<HTMLElement | null>; result: Result; ids: string[]; lead?: string | null; under: Record<string, number> }) {
  const svg = useRef<SVGSVGElement>(null), key = ids.join(), low = useRef(under); low.current = under;
  useEffect(() => {
    let frame = 0, was = "";
    const draw = () => {
      frame = requestAnimationFrame(draw);
      const box = room.current, el = svg.current, knot = box?.querySelector<HTMLElement>("[data-knot]");
      if (!box || !el) return;
      const r = box.getBoundingClientRect(), k = knot?.getBoundingClientRect(), panes = [...box.querySelectorAll<HTMLElement>(".pane")], open = result === "hold", lines: { d: string; id: string; x: number; y: number }[] = [];
      const seen = knot && column(knot, box), mid = k ? k.top + k.height / 2 : 0;
      if (k && seen && mid > Math.max(seen.top, r.top + 50) && mid < Math.min(seen.bottom, r.bottom - 20)) panes.forEach((pane, n) => {
        const p = pane.getBoundingClientRect(), last = n === panes.length - 1, end = panes.at(-1)!.getBoundingClientRect().right - r.left, edge = p.right - r.left;
        const ex = k.left - r.left - (open ? 5 : 0), ey = k.top + k.height / 2 - r.top + (open && panes.length > 1 ? (n - (panes.length - 1) / 2) * 20 : 0);
        const mine = [...pane.querySelectorAll<HTMLElement>("[data-fig]")].filter((m) => ids.includes(m.dataset.fig!)).slice(0, 7).map((m) => { const b = m.getBoundingClientRect(), q = m.parentElement!.getBoundingClientRect(); return { id: m.dataset.fig!, b, low: Math.max(b.bottom + 6, q.top + (low.current[m.dataset.fig!] ?? 0) * q.height) }; }).filter(({ b }) => b.right > p.left && b.left < p.right && b.bottom > p.top && b.top < p.bottom);
        for (const { id, b } of mine) {
          const y = b.top + b.height / 2 - r.top, right = Math.min(b.right, p.right) - r.left;
          let d: string;
          if (edge - right < 90) d = last ? `M${right.toFixed(1)} ${y.toFixed(1)}C${(right + Math.max(50, (ex - right) * 0.45)).toFixed(1)} ${y.toFixed(1)} ${(ex - Math.max(50, (ex - right) * 0.45)).toFixed(1)} ${ey.toFixed(1)} ${ex.toFixed(1)} ${ey.toFixed(1)}` : `M${right.toFixed(1)} ${y.toFixed(1)}H${edge.toFixed(1)}`;
          else {                                            // out at the bottom of the box and along the ruled line, so it never strikes a figure through
            const rail = Math.max(...mine.filter((o) => Math.abs(o.b.top + o.b.height / 2 - r.top - y) < 14).map((o) => o.low)) - r.top, x = Math.max(p.left - r.left + 8, (b.left + Math.min(b.right, p.right)) / 2 - r.left);
            d = `M${x.toFixed(1)} ${(b.bottom - r.top).toFixed(1)}V${(rail - 5).toFixed(1)}Q${x.toFixed(1)} ${rail.toFixed(1)} ${(x + 5).toFixed(1)} ${rail.toFixed(1)}H${(edge - (last ? 24 : 0)).toFixed(1)}` + (last ? `C${edge.toFixed(1)} ${rail.toFixed(1)} ${(edge - 14).toFixed(1)} ${ey.toFixed(1)} ${ex.toFixed(1)} ${ey.toFixed(1)}` : "");
          }
          if (!last) d += `M${(end - 20).toFixed(1)} ${ey.toFixed(1)}H${ex.toFixed(1)}`;      // it runs under the next page and comes out at its edge
          lines.push({ id, d, x: ex, y: ey });
        }
      });
      const now = JSON.stringify([lines, lead]);
      if (now === was) return;
      was = now;
      const ends = [...new Map(lines.map((l) => [`${l.x},${l.y}`, l])).values()];
      el.innerHTML = lines.map((l) => `<path d="${l.d}" data-on="${!lead || lead === l.id}"/>`).join("") + ends.map((l) => `<circle cx="${l.x}" cy="${l.y}" r="${open ? 3.5 : 4.5}"/>`).join("");
    };
    draw();
    return () => cancelAnimationFrame(frame);
  }, [room, result, key, lead]);
  return <svg ref={svg} className="thread noprint pointer-events-none absolute inset-0 z-10 h-full w-full" data-result={result} style={{ color: TONE[result] }} aria-hidden="true" />;
}
