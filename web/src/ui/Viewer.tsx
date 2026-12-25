import { useCallback, useEffect, useLayoutEffect, useRef, useState, type CSSProperties, type KeyboardEvent, type PointerEvent, type ReactNode } from "react";
import type { Box, Page } from "../types";
import { usePicture } from "../lib/store";
import { cn } from "../kit/cn";
import { IconButton, Loading } from "./bits";
import { CornersOut, MagnifyingGlassMinus, MagnifyingGlassPlus } from "./icons";

export type Tone = "bad" | "good" | "open" | "plain";
export interface Mark { id: string; label: string; box: Box; tone: Tone }
interface View { z: number; x: number; y: number }

const union = (bs: Box[]) => bs.reduce((a, b) => ({ ...a, x0: Math.min(a.x0, b.x0), y0: Math.min(a.y0, b.y0), x1: Math.max(a.x1, b.x1), y1: Math.max(a.y1, b.y1) }));

export function Viewer({ page, title, marks, rows = [], active, onPick, start = "marks", lead = [], around = [], over, className }: { className?: string; over?: ReactNode; lead?: string[]; /** What has to be in sight beside the marks. */ around?: Box[]; page: Page; title: string; marks: Mark[]; rows?: Box[]; active?: string | null; onPick?: (id: string) => void; start?: "marks" | "page" }) {
  const pane = useRef<HTMLDivElement>(null), drag = useRef<{ x: number; y: number; id: number } | null>(null);
  const [size, setSize] = useState({ w: 0, h: 0 }), [view, setView] = useState<View>({ z: 0.4, x: 0, y: 0 }), [glide, setGlide] = useState(false);
  const { src, failed } = usePicture(page.image_url);

  useLayoutEffect(() => {
    const el = pane.current!, see = new ResizeObserver(([r]) => setSize({ w: r!.contentRect.width, h: r!.contentRect.height }));
    see.observe(el);
    return () => see.disconnect();
  }, []);

  const keep = useCallback((v: View): View => {
    const w = page.width * v.z, h = page.height * v.z, edge = 60;
    const hold = (p: number, len: number, room: number) => (len <= room ? (room - len) / 2 : Math.min(edge, Math.max(room - len - edge, p)));
    return { z: v.z, x: hold(v.x, w, size.w), y: h <= size.h ? 16 : hold(v.y, h, size.h) };
  }, [page, size]);
  const wide = size.w ? (size.w - 24) / page.width : 0.4;

  const show = useCallback((b: Box | null, near: number) => {
    if (!size.w) return;
    setGlide(true);
    if (!b) return setView(keep({ z: wide, x: 0, y: 16 }));
    const bw = (b.x1 - b.x0) * page.width, bh = (b.y1 - b.y0) * page.height;
    const z = Math.max(wide, Math.min(near, size.w / (bw + 90), size.h / (bh + 160)));
    setView(keep({ z, x: size.w / 2 - ((b.x0 + b.x1) / 2) * page.width * z, y: size.h * 0.42 - ((b.y0 + b.y1) / 2) * page.height * z }));
  }, [keep, page, size, wide]);

  // With a wrong row on the page, that row is shown first.
  const main = marks.some((m) => lead.includes(m.id)) ? marks.filter((m) => lead.includes(m.id)) : marks;
  const target = active ? marks.find((m) => m.id === active) : undefined, ids = main.map((m) => m.id).join();
  useEffect(() => {
    if (target) show(target.box, 1.15);
    else show(start === "marks" && main.length ? union([...main.map((m) => m.box), ...around]) : null, 0.74);
    // Only a new page, a new size, new marks or a new pick should move the page, never a re-render.
  }, [page.id, size.w, size.h, ids, target?.id]);

  const zoom = useCallback((by: number, cx = size.w / 2, cy = size.h / 2, soft = true) => {
    setGlide(soft);
    setView((v) => { const z = Math.min(3, Math.max(Math.min(wide, 0.3), v.z * by)), k = z / v.z; return keep({ z, x: cx - (cx - v.x) * k, y: cy - (cy - v.y) * k }); });
  }, [keep, size, wide]);
  const pan = (dx: number, dy: number, soft = false) => { setGlide(soft); setView((v) => keep({ ...v, x: v.x + dx, y: v.y + dy })); };

  const wheel = useRef<(e: WheelEvent) => void>(() => {});
  wheel.current = (e) => {
    e.preventDefault();
    const r = pane.current!.getBoundingClientRect();
    if (e.ctrlKey || e.metaKey) zoom(Math.exp(-e.deltaY * 0.01), e.clientX - r.left, e.clientY - r.top, false);
    else pan(e.shiftKey ? -e.deltaY : -e.deltaX, e.shiftKey ? 0 : -e.deltaY);
  };
  useEffect(() => { const el = pane.current!, f = (e: WheelEvent) => wheel.current(e); el.addEventListener("wheel", f, { passive: false }); return () => el.removeEventListener("wheel", f); }, []);

  const press = (e: KeyboardEvent) => {
    const step = 80, moves: Record<string, () => void> = { ArrowLeft: () => pan(step, 0, true), ArrowRight: () => pan(-step, 0, true), ArrowUp: () => pan(0, step, true), ArrowDown: () => pan(0, -step, true), "+": () => zoom(1.25), "=": () => zoom(1.25), "-": () => zoom(0.8), "0": () => show(null, 1) };
    if (e.ctrlKey || e.metaKey || !moves[e.key]) return;
    e.preventDefault(); e.stopPropagation(); moves[e.key]!();
  };
  const down = (e: PointerEvent) => { if ((e.target as HTMLElement).closest("button") || e.button) return; drag.current = { x: e.clientX, y: e.clientY, id: e.pointerId }; e.currentTarget.setPointerCapture(e.pointerId); };
  const move = (e: PointerEvent) => { const d = drag.current; if (!d || d.id !== e.pointerId) return; pan(e.clientX - d.x, e.clientY - d.y); drag.current = { ...d, x: e.clientX, y: e.clientY }; };
  const place = (b: Box): CSSProperties => ({ left: `${b.x0 * 100}%`, top: `${b.y0 * 100}%`, width: `${(b.x1 - b.x0) * 100}%`, height: `${(b.y1 - b.y0) * 100}%` });

  return (
    <figure className={cn("viewer flex h-full min-w-0 flex-col bg-desk", className)}>
      <figcaption className="flex h-11 shrink-0 items-center justify-between gap-3 pr-2 pl-4">
        <span className="truncate text-[13.5px] font-medium" title={title}>{title}</span>
        <span className="flex">
          <IconButton label="Zoom out" onClick={() => zoom(0.8)}><MagnifyingGlassMinus size={17} /></IconButton>
          <IconButton label="Zoom in" onClick={() => zoom(1.25)}><MagnifyingGlassPlus size={17} /></IconButton>
          <IconButton label="Show the whole width" onClick={() => show(null, 1)}><CornersOut size={17} /></IconButton>
        </span>
      </figcaption>
      <div className="pane relative min-h-0 flex-1 cursor-grab touch-none overflow-hidden active:cursor-grabbing" ref={pane} tabIndex={0} role="group" aria-label={`${title}. Arrow keys move the page, plus and minus zoom, 0 shows the whole width.`} onKeyDown={press} onPointerDown={down} onPointerMove={move} onPointerUp={() => (drag.current = null)} onPointerCancel={() => (drag.current = null)}>
        {failed ? <p className="p-8 text-ink-2" role="alert">The picture of this page could not be loaded.</p> : !src ? <Loading what="page picture" rows={5} /> : (
          <div className="paper" data-glide={glide} style={{ width: page.width, height: page.height, transform: `translate(${view.x}px, ${view.y}px) scale(${view.z})`, "--z": view.z } as CSSProperties}>
            <img src={src} alt={`Picture of ${title}`} width={page.width} height={page.height} draggable={false} />
            {over}
            {rows.map((b, i) => <span key={i} className="band" style={place(b)} />)}
            {marks.map((m) => <button key={m.id} className={`mark ${m.tone}`} data-fig={m.id} data-on={m.id === active} style={place(m.box)} aria-label={`${m.label}. Show it larger.`} onClick={() => onPick?.(m.id)}><span>{m.label}</span></button>)}
          </div>
        )}
      </div>
      {page.quality === "retake" && <p className="bg-wait-soft px-4 py-2.5 text-[13.5px] text-wait"><strong>Please take this photo again.</strong> {page.quality_reason}</p>}
    </figure>
  );
}
