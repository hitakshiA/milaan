import { useEffect, useRef, useSyncExternalStore, type CSSProperties, type ReactNode } from "react";
import { AnimatePresence, motion } from "motion/react";
import type { Page, Box, Result, State } from "../types";
import { cn } from "../kit/cn";
import { Tooltip } from "../kit/affectui/tooltip";
import { TextureButton } from "../kit/cult-ui/texture-button";
import { RESULT, RESULT_HELP } from "../lib/words";
import { usePicture, type Loaded } from "../lib/store";
import { CheckCircle, Info, MinusCircle, PauseCircle, Question } from "./icons";

export { TextureButton as Button } from "../kit/cult-ui/texture-button";
export { Tooltip };

const media = (query: string) => { const m = matchMedia(query), watch = (f: () => void) => { m.addEventListener("change", f); return () => m.removeEventListener("change", f); }; return () => useSyncExternalStore(watch, () => m.matches); };
/** A phone or a small tablet: what app.css calls narrow. */
export const useNarrow = media("screen and (width < 900px)");
/** A screen worked with a finger. There a field is not given the cursor by itself, because the keyboard would cover the paper. */
export const finger = () => matchMedia("screen and (width < 900px), (pointer: coarse)").matches;
export const tap = () => (finger() ? "Tap" : "Click");

/** Shape and word first, colour last. */
const LOOK: Record<Result, [typeof Info, string]> = { pass: [CheckCircle, "text-tie"], hold: [PauseCircle, "text-hold"], ask: [Question, "text-wait"], cannot_check: [MinusCircle, "text-ink-3"], note: [Info, "text-tie"] };
const CHECK: Partial<Record<Result, string>> = { pass: "Agrees", note: "A remark", hold: "Disagrees", ask: "Not clear yet", cannot_check: "Can't be compared" };
export const Glyph = ({ result, size = 16 }: { result: Result | "kept"; size?: number }) => { const [Icon, tone] = LOOK[result === "kept" ? "hold" : result]; return <Icon className={cn("shrink-0", tone)} size={size} weight="fill" aria-hidden="true" />; };
export const ResultMark = ({ result, word = true, check = false, className }: { result: Result; word?: boolean; check?: boolean; className?: string }) => (
  <span className={cn("result inline-flex items-center gap-1.5 font-medium whitespace-nowrap", LOOK[result][1], className)} title={RESULT_HELP[result]}><Glyph result={result} /><span className={word ? undefined : "sr-only"}>{(check && CHECK[result]) || RESULT[result]}</span></span>
);
const STATE: Record<State, [string, Result]> = { accept: ["Proved", "pass"], review: ["Not clear yet", "ask"], cannot_read: ["Can't read", "cannot_check"], blank: ["Blank on the paper", "cannot_check"], paper_missing: ["Paper missing", "cannot_check"] };
export const StateMark = ({ state }: { state: State }) => <span className={cn("inline-flex items-center gap-1 font-medium", LOOK[STATE[state][1]][1])}><Glyph result={STATE[state][1]} size={14} />{STATE[state][0]}</span>;

export const Key = ({ children, on = false }: { children: ReactNode; on?: boolean }) => <kbd className={cn("inline-grid h-[18px] min-w-[18px] place-items-center rounded-[5px] px-1 font-sans text-[11px] font-medium", on ? "bg-white/18 text-white" : "bg-press text-ink-2")}>{children}</kbd>;

export function IconButton({ label, children, side = "bottom", shortcut, className, ...rest }: { label: string; children: ReactNode; side?: "top" | "bottom" | "left" | "right"; shortcut?: string; className?: string } & React.ButtonHTMLAttributes<HTMLButtonElement>) {
  const narrow = useNarrow();      // no tips there, and a hidden one would still take the first Escape
  return <Tooltip content={label} side={side} shortcut={shortcut} disabled={narrow}><button type="button" aria-label={label} className={cn("grid size-8 shrink-0 place-items-center rounded-lg text-ink-2 touch:size-11 transition-colors hover:bg-hover hover:text-ink active:bg-press disabled:opacity-35 disabled:hover:bg-transparent", className)} {...rest}>{children}</button></Tooltip>;
}

export function Empty({ title, children, missing = false }: { title: string; children?: ReactNode; missing?: boolean }) {
  return <div className="state mx-auto flex max-w-[460px] flex-col items-start gap-2 px-8 py-20 narrow:px-4 narrow:py-12" data-state={missing ? "missing" : "empty"}><h2 className="title">{title}</h2>{children && <div className="flex flex-col items-start gap-5 text-[15px]/[23px] text-ink-2">{children}</div>}</div>;
}
export function Failed({ load, what }: { load: Loaded<unknown>; what: string }) {
  return <div className="state mx-auto flex max-w-[460px] flex-col items-start gap-2 px-8 py-20 narrow:px-4 narrow:py-12" data-state="error" role="alert"><h2 className="title">{what} could not be loaded</h2><p className="text-[15px]/[23px] text-ink-2">{load.error?.message}</p><TextureButton className="mt-4" onClick={load.reload}>Try again</TextureButton></div>;
}
export const Loading = ({ what, rows = 8 }: { what: string; rows?: number }) => (
  <div className="flex w-full flex-col gap-4 px-8 py-8 narrow:px-4" data-state="loading" role="status"><span className="sr-only">Loading {what}</span>{Array.from({ length: rows }, (_, i) => <i key={i} className="skeleton block h-5" style={{ width: `${82 - ((i * 17) % 38)}%` }} />)}</div>
);
export const Problem = ({ id, children }: { id?: string; children: ReactNode }) => <p id={id} role="alert" className="min-h-5 text-[13.5px] font-medium text-hold narrow:empty:min-h-0">{children}</p>;

/** A piece of ink cut from the page picture by its box. */
export function Cut({ page, box, height = 46, maxWidth = 190, label, className }: { page: Page; box: Box; height?: number; maxWidth?: number; label: string; className?: string }) {
  const { src } = usePicture(page.image_url), bw = (box.x1 - box.x0) * page.width, bh = (box.y1 - box.y0) * page.height;
  const pad = bh * 0.14, z = Math.min(height / (bh + 2 * pad), maxWidth / (bw + 2 * pad));
  return (
    <span className={cn("relative block overflow-hidden rounded-[5px] bg-white", className)} role="img" aria-label={label} style={{ width: (bw + 2 * pad) * z, height: (bh + 2 * pad) * z }}>
      {src && <img src={src} alt="" draggable={false} className="absolute max-w-none" style={{ width: page.width * z, height: page.height * z, left: -(box.x0 * page.width - pad) * z, top: -(box.y0 * page.height - pad) * z }} />}
    </span>
  );
}

/** A whole page, small. */
export function Thumb({ url, className, alt = "", width = 320, style }: { url?: string; className?: string; alt?: string; width?: number; style?: CSSProperties }) {
  const { src, failed } = usePicture(url && !/[?]/.test(url) && url.startsWith("/api") ? `${url}?w=${width}` : url);
  return src ? <img src={src} alt={alt} draggable={false} style={style} className={cn("block bg-white object-cover object-top", className)} /> : <span style={style} className={cn("block", failed ? "bg-press" : "skeleton", className)} />;
}

/** Keyboard shortcuts for a view. Quiet while typing, or when a modifier is held. */
export function useKeys(keys: Record<string, (e: KeyboardEvent) => void>) {
  const now = useRef(keys);
  now.current = keys;
  useEffect(() => {
    const press = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement;
      if (e.defaultPrevented || e.metaKey || e.ctrlKey || e.altKey || document.querySelector("[role=dialog],[role=menu]") || (/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName) && e.key !== "Escape")) return;
      const run = now.current[e.key.length === 1 ? e.key.toLowerCase() : e.key];
      if (run) run(e);
    };
    addEventListener("keydown", press);
    return () => removeEventListener("keydown", press);
  }, []);
}

let message = "";
const ears = new Set<() => void>();
let timer = 0;
export function say(text: string) { message = text; ears.forEach((f) => f()); clearTimeout(timer); timer = window.setTimeout(() => { message = ""; ears.forEach((f) => f()); }, 4600); }
/** One dark pill that grows out of the lower edge, after Cult UI's Dynamic Island. */
export function Notice() {
  const text = useSyncExternalStore((f) => { ears.add(f); return () => { ears.delete(f); }; }, () => message), narrow = useNarrow();
  return (
    <div className="noprint pointer-events-none fixed inset-x-0 bottom-6 z-50 grid place-items-center narrow:top-[70px] narrow:bottom-auto narrow:px-3" role="status">
      <AnimatePresence>{text && (
        <motion.div layout initial={{ width: 44, height: 20, opacity: 0, y: 18 }} animate={{ width: "auto", height: narrow ? "auto" : 42, opacity: 1, y: 0 }} exit={{ width: 44, height: 20, opacity: 0, y: 18 }} transition={{ type: "spring", stiffness: 400, damping: 32 }} className="flex items-center overflow-hidden rounded-full bg-[#171717] text-[14px] font-medium whitespace-nowrap text-white shadow-float narrow:rounded-[21px] narrow:whitespace-normal">
          <motion.span initial={{ opacity: 0, filter: "blur(6px)" }} animate={{ opacity: 1, filter: "blur(0px)", transition: { delay: 0.12 } }} className="flex items-center gap-2 px-5 narrow:py-[11px]"><CheckCircle size={17} weight="fill" className="shrink-0 text-[#6cc7a0]" />{text}</motion.span>
        </motion.div>)}
      </AnimatePresence>
    </div>
  );
}
