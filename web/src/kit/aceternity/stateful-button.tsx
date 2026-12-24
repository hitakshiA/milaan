// From ui.aceternity.com (free inside a product, not for resale as a kit). See src/kit/NOTICE.md.
// Changed for Milaan: Phosphor icons, the face of our own button, and a failed action shows no tick.
import { useState, type ReactNode } from "react";
import { AnimatePresence, motion } from "motion/react";
import { Check, CircleNotch } from "../../ui/icons";
import { TextureButton } from "../cult-ui/texture-button";

/** A button that turns while it works and ticks when it is done. `run` answers false when nothing was made. */
export function StatefulButton({ children, run, disabled, done = "Done" }: { children: ReactNode; run: () => Promise<boolean>; disabled?: boolean; done?: string }) {
  const [state, setState] = useState<"idle" | "busy" | "done">("idle");
  const click = async () => { if (state === "busy") return; setState("busy"); const ok = await run(); setState(ok ? "done" : "idle"); if (ok) setTimeout(() => setState("idle"), 2200); };
  return (
    <TextureButton variant="primary" disabled={disabled} aria-busy={state === "busy"} onClick={() => void click()}>
      <AnimatePresence initial={false} mode="popLayout">{state !== "idle" && <motion.span key={state} initial={{ width: 0, scale: 0 }} animate={{ width: 16, scale: 1 }} exit={{ width: 0, scale: 0 }} transition={{ duration: 0.2 }} className="grid place-items-center">{state === "busy" ? <CircleNotch size={16} weight="bold" className="animate-spin" /> : <Check size={16} weight="bold" />}</motion.span>}</AnimatePresence>
      <motion.span layout="position">{state === "done" ? done : children}</motion.span>
    </TextureButton>
  );
}
