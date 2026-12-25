import { useEffect, useState } from "react";
import type { Figure, Page } from "../types";
import { cn } from "../kit/cn";
import { api } from "../lib/api";
import { useLoad, usePicture } from "../lib/store";
import { fieldName } from "../lib/words";
import { Viewer } from "./Viewer";

/** The whole page with the place to read ringed. It is seen whole for a moment, then the ring comes closer, so the reader knows what the figure belongs to and can read it. A click goes there and back.
 *  figure is the id of the figure, and starts with the id of its page; url is the page itself when no place on it is known. */
export function OnPage({ figure, url, where, className }: { figure: string; url: string; where: string; className?: string }) {
  const known = !url.includes("/pages/"), id = known ? figure.split(".")[0]! : url.split("/")[3]!, [near, setNear] = useState(false), load = useLoad(`page:${id}`, () => api.page(id));
  const ready = !!load.data; useEffect(() => { if (!ready) return; const t = setTimeout(() => setNear(true), matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 1100); return () => clearTimeout(t); }, [ready]);
  const box = known ? load.data?.rows.flatMap((r) => Object.values(r.figures)).find((f) => f.id === figure)?.box : null;
  if (load.error && !load.data) return <p className="py-16 text-center font-medium text-hold" role="alert">This page could not be loaded.</p>;
  return (
    <div className={cn("onpage w-full overflow-hidden", className)} data-tour="ring">{!load.data ? <span className="skeleton block h-full" /> : known && !box ? <Cutout url={url} />
      : <Viewer page={load.data.page} title={where} start="page" marks={box ? [{ id: figure, label: "The number to read", box, tone: "open" }] : []} active={near ? figure : null} onPick={() => setNear(!near)} />}</div>
  );
}
/** Only for a figure whose place is not in the rows of its page. */
function Cutout({ url }: { url: string }) {
  const { src, failed } = usePicture(url);
  return failed ? <p className="py-16 text-center font-medium text-hold" role="alert">This picture could not be loaded.</p> : <span className="grid h-full place-items-center bg-white p-6">{src && <img src={src} alt="The figure to read" className="max-h-[150px] max-w-full" />}</span>;
}

/** Whole pages, small, with the figures of a check marked on them. */
export function Leaves({ figures, pages, bad, name }: { figures: Figure[]; pages: Record<string, Page>; bad: boolean; name: (p: Page) => string }) {
  const ids = [...new Set(figures.flatMap((f) => (f.box && pages[f.box.page_id] ? [f.box.page_id] : [])))].slice(0, 2);
  return !ids.length ? null : <div className="mt-4 flex flex-col gap-3">{ids.map((id) => <Leaf key={id} page={pages[id]!} name={name(pages[id]!)} marks={figures.filter((f) => f.box?.page_id === id)} bad={bad} />)}</div>;
}
function Leaf({ page, name, marks, bad }: { page: Page; name: string; marks: Figure[]; bad: boolean }) {
  const { src } = usePicture(`${page.image_url}${page.image_url.startsWith("/api") ? "?w=960" : ""}`);
  return (
    <figure><div className="relative overflow-hidden rounded-[8px] bg-white shadow-card" style={{ aspectRatio: `${page.width} / ${page.height}` }}>{src && <img src={src} alt={`${name}, the whole page`} className="block w-full" draggable={false} />}
      {marks.map((f) => <span key={f.id} title={fieldName(f.field)} className={cn("absolute rounded-full border-2", bad ? "border-hold-line" : f.state === "accept" ? "border-tie-line" : "border-wait-line")} style={{ left: `calc(${f.box!.x0 * 100}% - 5px)`, top: `calc(${f.box!.y0 * 100}% - 4px)`, width: `calc(${(f.box!.x1 - f.box!.x0) * 100}% + 10px)`, height: `calc(${(f.box!.y1 - f.box!.y0) * 100}% + 8px)` }} />)}</div>
      <figcaption className="mt-1.5 text-[13px] text-ink-3">{name}</figcaption></figure>
  );
}
