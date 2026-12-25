import { useState } from "react";
import { motion } from "motion/react";
import { cn } from "../../kit/cn";
import { CheckCircle, MinusCircle } from "../../ui/icons";
import { loose } from "./Papers";
import { spot } from "./Stage";
import { picture, story } from "./story";

/** Real questions to the real file, with the answers the server gave: the first sentence large, the rest and the place below it. */
const cut = (t: string) => { const m = /^(.+?)(?: \(([^()]+)\)|, (.+?))?\.(?: (.*))?$/.exec(t); return m ? { said: m[1]!, more: [m[2] ?? m[3], m[4]].filter(Boolean).map((x) => x!.charAt(0).toUpperCase() + x!.slice(1)).join(". ") } : { said: t, more: "" }; };

export function Asks() {
  const [on, setOn] = useState(0), a = story.asked[on]!, { said, more } = cut(a.text), Mark = a.none ? MinusCircle : CheckCircle;
  return (
    <div className="grid grid-cols-[minmax(0,1fr)_minmax(0,1.1fr)] items-stretch gap-16 max-[1080px]:grid-cols-1 max-[1080px]:gap-8">
      <ul className="flex flex-col">{story.asked.map((k, i) => (
        <li key={k.q} className="border-t border-line first:border-0"><button type="button" lang={k.lang} aria-pressed={i === on} onClick={() => setOn(i)} onPointerEnter={() => setOn(i)} className={cn("w-full py-[19px] text-left text-[21px]/[30px] font-medium tracking-[-0.016em] transition-colors", i === on ? "text-ink" : "text-ink-3 hover:text-ink-2")}>{k.q}</button></li>))}</ul>
      <div className="flex min-h-[340px] flex-col justify-center rounded-[18px] bg-panel px-10 py-9 shadow-card" aria-live="polite">
        <motion.div key={on} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.28 }}>
          <p className="flex items-start gap-3 text-[30px]/[38px] font-semibold tracking-[-0.03em]"><Mark size={27} weight="fill" className={cn("mt-1.5 shrink-0", a.none ? "text-ink-3" : "text-tie")} aria-hidden="true" /><span>{said}</span></p>
          {more && <p className="mt-2 max-w-[460px] text-[16px]/[24px] text-ink-2">{more}</p>}
          {a.picture && <div className="relative mt-7 max-w-[440px] overflow-hidden rounded-[10px] bg-white shadow-card"><img src={picture(a.picture)} alt="" width={a.picture.w} height={a.picture.h} className="block w-full" draggable={false} /><span className="ink-spot good" style={spot(loose(a.picture.at))} /></div>}
        </motion.div>
      </div>
    </div>
  );
}
