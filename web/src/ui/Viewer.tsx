import { useCallback, useEffect, useLayoutEffect, useRef, useState, type CSSProperties, type KeyboardEvent, type PointerEvent, type ReactNode } from "react";
import type { Box, Page } from "../types";
import { usePicture } from "../lib/store";
import { Dialog, DialogBackdrop, DialogPopup, DialogPortal, DialogTitle } from "../kit/animate-ui/dialog";
import { cn } from "../kit/cn";
import { IconButton, Loading, useNarrow } from "./bits";
import { ArrowsHorizontal, CornersOut, MagnifyingGlassMinus, MagnifyingGlassPlus, X } from "./icons";

export type Tone = "bad" | "good" | "open" | "plain";
export interface Mark { id: string; label: string; box: Box; tone: Tone }
interface View { z: number; x: number; y: number }

const union = (bs: Box[]) => bs.reduce((a, b) => ({ ...a, x0: Math.min(a.x0, b.x0), y0: Math.min(a.y0, b.y0), x1: Math.max(a.x1, b.x1), y1: Math.max(a.y1, b.y1) }));

interface Props { className?: string; over?: ReactNode; lead?: string[]; /** What has to be in sight beside the marks. */ around?: Box[]; page: Page; title: string; marks: Mark[]; rows?: Box[]; active?: string | null; onPick?: (id: string) => void; start?: "marks" | "page"; /** On a phone, in place of the title. */ head?: ReactNode; /** Set while a person marks a place: the next drag draws a box and gives it here, left, top, right and bottom as shares of the page. */ draw?: (box: number[]) => void; /** A place that a person marked. */ area?: number[] | null }

/** One page on the desk. On a phone it has a part of the screen, and a button opens it over the whole of it. */
export function Viewer(p: Props) {
  const narrow = useNarrow(), [open, setOpen] = useState(false);
  if (!narrow) return <Desk {...p} />;
  return <><Desk {...p} grow={() => setOpen(true)} />
    <Dialog open={open} onOpenChange={setOpen}><DialogPortal><DialogBackdrop className="fixed inset-0 z-40 bg-black/35" /><DialogPopup className="fixed inset-0 z-50 bg-desk outline-none" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.18 }}>
      <DialogTitle className="sr-only">{p.title}</DialogTitle><Desk {...p} head={undefined} className={undefined} close={() => setOpen(false)} /></DialogPopup></DialogPortal></Dialog></>;
}

function Desk({ page, title, marks, rows = [], active, onPick, start = "marks", lead = [], around = [], over, className, head, draw, area, grow, close }: Props & { grow?: () => void; close?: () => void }) {
  const slim = !!grow || !!close, pane = useRef<HTMLDivElement>(null), hands = useRef(new Map<number, { x: number; y: number; free: boolean }>());
  const [size, setSize] = useState({ w: 0, h: 0 }), [view, setView] = useState<View>({ z: 0.4, x: 0, y: 0 }), [glide, setGlide] = useState(false);
  const { src, failed } = usePicture(page.image_url), [pen, setPen] = useState<{ id: number; from: [number, number]; to: [number, number] } | null>(null);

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

  const show = useCallback((b: Box | null, near: number, low = 0) => {
    if (!size.w) return;
    setGlide(true);
    if (!b) return setView(keep({ z: wide, x: 0, y: 16 }));
    const bw = (b.x1 - b.x0) * page.width, bh = (b.y1 - b.y0) * page.height;
    // On a phone the ring takes about half of the width, so that its neighbours are in sight too.
    const z = Math.max(wide, Math.min(near, Math.max(low / bh, size.w / (slim ? bw * 1.7 + 40 : bw + 90)), size.h / (bh + 160)));
    // A whole row can't be read at the width of a phone. It is shown larger then, from its right end, where the figures stand.
    setView(keep({ z, x: low && bw * z > size.w - 24 ? size.w - 24 - b.x1 * page.width * z : size.w / 2 - ((b.x0 + b.x1) / 2) * page.width * z, y: size.h * 0.42 - ((b.y0 + b.y1) / 2) * page.height * z }));
  }, [keep, page, size, wide, slim]);

  // With a wrong row on the page, that row is shown first.
  const main = marks.some((m) => lead.includes(m.id)) ? marks.filter((m) => lead.includes(m.id)) : marks;
  const target = active ? marks.find((m) => m.id === active) : undefined, ids = main.map((m) => m.id).join();
  useEffect(() => {
    if (target) show(target.box, 1.15, slim ? 24 : 0);
    else show(start === "marks" && main.length ? union([...main.map((m) => m.box), ...around]) : null, slim ? 1.15 : 0.74);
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
  // One hand moves the page, two fingers also zoom it. A finger that comes down on a ring picks it, unless it starts to move.
  const hold = (e: PointerEvent, id: number) => { hands.current.get(id)!.free = true; e.currentTarget.setPointerCapture(id); };
  const spot = (e: PointerEvent): [number, number] => { const r = pane.current!.getBoundingClientRect(), at = (v: number, len: number) => Math.min(1, Math.max(0, v / (view.z * len))); return [at(e.clientX - r.left - view.x, page.width), at(e.clientY - r.top - view.y, page.height)]; };
  const drawn = pen ? [Math.min(pen.from[0], pen.to[0]), Math.min(pen.from[1], pen.to[1]), Math.max(pen.from[0], pen.to[0]), Math.max(pen.from[1], pen.to[1])] : area;
  const down = (e: PointerEvent) => {
    if (draw) { if (e.button) return; e.preventDefault(); e.currentTarget.setPointerCapture(e.pointerId); const p = spot(e); return setPen({ id: e.pointerId, from: p, to: p }); }
    const ring = !!(e.target as HTMLElement).closest("button"), h = hands.current; if (e.button || (ring && e.pointerType === "mouse") || h.size > 1) return;
    h.set(e.pointerId, { x: e.clientX, y: e.clientY, free: false });
    if (h.size === 2) [...h.keys()].forEach((id) => hold(e, id)); else if (!ring) hold(e, e.pointerId);
  };
  const move = (e: PointerEvent) => {
    if (pen) { if (e.pointerId === pen.id) setPen({ ...pen, to: spot(e) }); return; }
    const h = hands.current, a = h.get(e.pointerId), b = [...h].find(([id]) => id !== e.pointerId)?.[1], x = e.clientX, y = e.clientY; if (!a || (!a.free && Math.hypot(x - a.x, y - a.y) < 8)) return;
    if (!a.free) hold(e, e.pointerId);
    if (b) { const r = pane.current!.getBoundingClientRect(); pan((x - a.x) / 2, (y - a.y) / 2); zoom(Math.hypot(x - b.x, y - b.y) / Math.max(1, Math.hypot(a.x - b.x, a.y - b.y)), (x + b.x) / 2 - r.left, (y + b.y) / 2 - r.top, false); } else pan(x - a.x, y - a.y);
    h.set(e.pointerId, { x, y, free: true });
  };
  const up = (e: PointerEvent) => { if (pen && e.pointerId === pen.id) { setPen(null); if (drawn && drawn[2]! - drawn[0]! > 0.01 && drawn[3]! - drawn[1]! > 0.004) draw?.(drawn); return; } hands.current.delete(e.pointerId); };
  const place = (b: Box): CSSProperties => ({ left: `${b.x0 * 100}%`, top: `${b.y0 * 100}%`, width: `${(b.x1 - b.x0) * 100}%`, height: `${(b.y1 - b.y0) * 100}%` });

  return (
    <figure className={cn("viewer flex h-full min-w-0 flex-col bg-desk", className)}>
      <figcaption className="flex h-11 shrink-0 items-center justify-between gap-3 pr-2 pl-4 narrow:h-auto narrow:min-h-11 narrow:gap-2 narrow:pr-1">
        {head ?? <span className="truncate text-[13.5px] font-medium narrow:line-clamp-2 narrow:text-balance narrow:py-1 narrow:leading-[18px] narrow:whitespace-normal" title={title}>{title}</span>}
        {grow ? <IconButton label="Open the page over the whole screen" onClick={grow}><CornersOut size={20} /></IconButton> : <span className="flex">
          <IconButton label="Zoom out" onClick={() => zoom(0.8)}><MagnifyingGlassMinus size={17} /></IconButton>
          <IconButton label="Zoom in" onClick={() => zoom(1.25)}><MagnifyingGlassPlus size={17} /></IconButton>
          <IconButton label="Show the whole width" onClick={() => show(null, 1)}>{close ? <ArrowsHorizontal size={19} /> : <CornersOut size={17} />}</IconButton>
          {close && <IconButton label="Close" onClick={close}><X size={19} /></IconButton>}
        </span>}
      </figcaption>
      <div className={cn("pane relative min-h-0 flex-1 touch-none overflow-hidden", draw ? "cursor-crosshair" : "cursor-grab active:cursor-grabbing")} ref={pane} tabIndex={0} role="group" aria-label={`${title}. Arrow keys move the page, plus and minus zoom, 0 shows the whole width.`} onKeyDown={press} onPointerDown={down} onPointerMove={move} onPointerUp={up} onPointerCancel={up}>
        {failed ? <p className="p-8 text-ink-2" role="alert">The picture of this page could not be loaded.</p> : !src ? <Loading what="page picture" rows={5} /> : (
          <div className="paper" data-glide={glide} style={{ width: page.width, height: page.height, transform: `translate(${view.x}px, ${view.y}px) scale(${view.z})`, "--z": view.z } as CSSProperties}>
            <img src={src} alt={`Picture of ${title}`} width={page.width} height={page.height} draggable={false} />
            {over}
            {rows.map((b, i) => <span key={i} className="band" style={place(b)} />)}
            {drawn && <span className="mark open pointer-events-none" data-on="true" data-testid="area" style={place({ page_id: page.id, x0: drawn[0]!, y0: drawn[1]!, x1: drawn[2]!, y1: drawn[3]! })} />}
            {marks.map((m) => <button key={m.id} className={`mark ${m.tone}`} data-fig={m.id} data-on={m.id === active} style={place(m.box)} aria-label={`${m.label}. Show it larger.`} onClick={() => onPick?.(m.id)}><span>{m.label}</span></button>)}
          </div>
        )}
      </div>
      {page.quality === "retake" && <p className="bg-wait-soft px-4 py-2.5 text-[13.5px] text-wait"><strong>Please take this photo again.</strong> {page.quality_reason}</p>}
    </figure>
  );
}
