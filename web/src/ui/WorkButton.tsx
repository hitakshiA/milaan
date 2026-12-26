import { useEffect, useRef, useState, type ReactNode } from "react";
import { cn } from "../kit/cn";
import { TextureButton } from "../kit/cult-ui/texture-button";
import { Check, CircleNotch } from "./icons";

/** A button for something that takes a moment. The three faces lie on top of each other, so the button keeps the width of the longest and nothing beside it moves. `run` answers false when nothing was made: then no tick is shown. */
export function WorkButton({ children, run, disabled, busy = "One moment", done = "Done" }: { children: ReactNode; run: () => Promise<boolean>; disabled?: boolean; busy?: string; done?: string }) {
  const [face, setFace] = useState<"rest" | "busy" | "done">("rest"), back = useRef(0);
  useEffect(() => () => window.clearTimeout(back.current), []);
  const press = () => {
    if (face === "busy") return;
    window.clearTimeout(back.current); setFace("busy");
    void run().catch(() => false).then((made) => { setFace(made ? "done" : "rest"); if (made) back.current = window.setTimeout(() => setFace("rest"), 2200); });
  };
  const side = (is: typeof face, inside: ReactNode) => <span aria-hidden={face !== is} className={cn("col-start-1 row-start-1 inline-flex items-center justify-center gap-2 transition-opacity duration-150", face === is ? "opacity-100" : "opacity-0")}>{inside}</span>;
  return (
    <TextureButton variant="primary" disabled={disabled} aria-busy={face === "busy"} onClick={press}>
      <span className="grid" aria-live="polite">
        {side("rest", children)}
        {side("busy", <><CircleNotch size={16} weight="bold" className={face === "busy" ? "animate-spin" : ""} />{busy}</>)}
        {side("done", <><Check size={16} weight="bold" />{done}</>)}
      </span>
    </TextureButton>
  );
}
