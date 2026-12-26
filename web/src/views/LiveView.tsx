import { useEffect, useState } from "react";
import { ArrowUpRight } from "../ui/icons";

/** The same model and the same steps on a graphics card at Hugging Face. */
export const SPACE = "https://akashmnd-milaan.hf.space/?site=1", HUB = "https://huggingface.co/spaces/AkashMnd/Milaan";
/** The Space sleeps when nobody was there for two days. A visitor who is still on the first page wakes it. */
export const wake = () => void fetch(SPACE, { mode: "no-cors" }).catch(() => {});

/** The live part of the website: a page is read while the visitor watches. It stays in the window once it was opened, so a reading goes on while somebody looks at another screen. */
export function LiveView({ on }: { on: boolean }) {
  const [here, setHere] = useState(false), [slow, setSlow] = useState(false);
  useEffect(() => { if (here) return; const t = setTimeout(() => setSlow(true), 9000); return () => clearTimeout(t); }, [here]);
  return (
    <div hidden={!on} className={on ? "absolute inset-0 flex flex-col" : undefined}>
      <div className="flex shrink-0 flex-wrap items-center gap-x-4 gap-y-1 px-7 py-3 narrow:px-4 narrow:py-2.5"><h1 className="flex items-center gap-2.5 text-[16px] font-semibold tracking-[-0.015em]"><i className="size-2.5 rounded-full bg-tie-line" aria-hidden="true" />Live demo</h1><p className="text-[14px]/[20px] text-ink-2 narrow:order-3 narrow:w-full">Pick a page or add your own, and watch Patram read it on a graphics card, step by step.</p><a href={HUB} target="_blank" rel="noreferrer" className="ml-auto flex items-center gap-1.5 text-[14px] font-medium text-tie hover:underline">Open on Hugging Face<ArrowUpRight size={15} aria-hidden="true" /></a></div>
      <div data-tour="live" className="relative min-h-0 flex-1 bg-sunk">
        {!here && <div role="status" className="absolute inset-0 grid place-items-center px-6 text-center"><p className="max-w-[30em] text-[15px]/[23px] text-ink-2">{slow ? "The live demo is waking up. After a quiet day this can take two or three minutes. The recorded bill under All bills is ready now." : "Opening the live demo."}</p></div>}
        <iframe src={SPACE} title="Live demo of Milaan on Hugging Face" allow="clipboard-write; camera" onLoad={() => setHere(true)} className="relative block h-full w-full border-0" />
      </div>
    </div>
  );
}
