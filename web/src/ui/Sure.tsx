import { useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";
import { Dialog, DialogBackdrop, DialogPopup, DialogPortal, DialogTitle } from "../kit/animate-ui/dialog";
import { Button, Problem } from "./bits";

/** One small window over the screen. Escape closes it, and the first field has the cursor. */
export function Window({ open, close, title, children, width = 460 }: { open: boolean; close: () => void; title: string; children: ReactNode; width?: number }) {
  return (
    <Dialog open={open} onOpenChange={(o: boolean) => { if (!o) close(); }}>
      <DialogPortal><DialogBackdrop className="fixed inset-0 z-40 bg-black/25" />
        <DialogPopup className="fixed top-[18vh] left-1/2 z-50 max-h-[72vh] -translate-x-1/2 overflow-auto rounded-[20px] bg-raised p-6 shadow-float outline-none narrow:top-4 narrow:max-h-[calc(100dvh-32px)] narrow:p-5" style={{ width: `min(${width}px, 100vw - 24px)` }} transition={{ type: "spring", stiffness: 320, damping: 30 }}>
          <DialogTitle className="title">{title}</DialogTitle>{children}</DialogPopup></DialogPortal>
    </Dialog>
  );
}

interface Step { title: string; text?: ReactNode; field?: { label: string; value?: string; empty: string; max?: number }; yes: string; danger?: boolean; run: (text: string) => Promise<unknown> }

/** Asks before something changes, or for one line of text. */
export function Sure({ step, close }: { step: Step | null; close: () => void }) {
  const [text, setText] = useState(""), [error, setError] = useState(""), [busy, setBusy] = useState(false), input = useRef<HTMLInputElement>(null), last = useRef(step);
  if (step) last.current = step;
  const s = step ?? last.current;
  useEffect(() => { if (step) { setText(step.field?.value ?? ""); setError(""); setBusy(false); setTimeout(() => input.current?.select(), 30); } }, [step]);
  const go = async (e: FormEvent) => {
    e.preventDefault();
    if (s?.field && !text.trim()) { setError(s.field.empty); return input.current?.focus(); }
    setBusy(true);
    try { await s?.run(text.trim()); close(); } catch (x) { setError((x as Error).message); setBusy(false); }
  };
  return (
    <Window open={!!step} close={close} title={s?.title ?? ""}>
      <form onSubmit={go} className="mt-3 flex flex-col gap-4">
        {s?.text && <p className="text-[14.5px]/[22px] text-ink-2">{s.text}</p>}
        {s?.field && <label className="mt-1 flex flex-col gap-1.5 text-[13.5px] font-medium">{s.field.label}<input ref={input} autoFocus maxLength={s.field.max ?? 200} className="field h-10 text-[15px] font-normal" value={text} onChange={(e) => { setText(e.target.value); setError(""); }} aria-invalid={!!error} aria-describedby="sure-error" /></label>}
        <Problem id="sure-error">{error}</Problem>
        <div className="flex flex-wrap justify-end gap-2.5"><Button onClick={close}>Cancel</Button><Button variant={s?.danger ? "danger" : "primary"} type="submit" disabled={busy}>{s?.yes}</Button></div>
      </form>
    </Window>
  );
}
export type { Step };
