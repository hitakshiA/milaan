import { useRef, useState, type ReactNode } from "react";
import { cn } from "../kit/cn";
import { StickyScroll } from "../kit/aceternity/sticky-scroll";
import { api } from "../lib/api";
import { go, href } from "../lib/router";
import { useLoad } from "../lib/store";
import { Button, IconButton } from "../ui/bits";
import { Check, Copy, Moon, Sun } from "../ui/icons";
import { Mark } from "../ui/Shell";
import { Tape } from "../ui/Tape";
import { Trade } from "./QualityView";
import { Asks } from "./welcome/Asks";
import { BookPage } from "./welcome/Page";
import { Papers } from "./welcome/Papers";
import { Pipeline } from "./welcome/Pipeline";
import { Stage } from "./welcome/Stage";
import { story } from "./welcome/story";

const { first, book, file } = story, slip = first && book.rows.find((r) => r.id === first.id);

const STEPS = [
  { title: "First the lines", text: "Our own code finds the ruled lines and cuts the page into boxes. So the place of a figure is measured, never guessed by a model." },
  { title: "Then each figure alone", text: <>Patram looks at one small piece at a time and cannot guess a figure from its neighbours. {first && slip && <>Here it read <b className="num font-semibold text-hold">{first.text}</b> where the ink says {slip.quantity}, and was {Math.round(first.sure * 100)}% sure.</>}</> },
  { title: "Then the sums decide", text: "The sizes of a row must give its quantity, and all rows must give the total. One reading of the page fits, so its figures are proved. What no sum can prove goes to a person." },
];
const Part = ({ id, title, text, children, wide = false }: { id: string; title: string; text?: ReactNode; children: ReactNode; wide?: boolean }) => (
  <section id={id} aria-labelledby={`${id}-h`} className="mx-auto w-full max-w-[1440px] px-10 pt-[132px] max-[1080px]:px-6 max-[1080px]:pt-20">
    <h2 id={`${id}-h`} className="max-w-[900px] text-[44px]/[50px] font-semibold tracking-[-0.036em] max-[1080px]:text-[34px]/[40px]">{title}</h2>{text && <p className="mt-4 max-w-[640px] text-[18px]/[28px] text-ink-2">{text}</p>}<div className={wide ? "mt-10" : "mt-14"}>{children}</div>
  </section>
);
const LINKS: [string, string][] = [["read", "How it reads"], ["results", "Results"], ["ask", "Ask"], ["inside", "Inside"], ["run", "Run it"]];

function Command({ text, note }: { text: string; note: string }) {
  const [done, setDone] = useState(false), copy = () => { void navigator.clipboard.writeText(text).then(() => { setDone(true); setTimeout(() => setDone(false), 1600); }); };
  return <li className="flex items-center gap-5 border-t border-white/15 py-5"><div className="min-w-0 flex-1"><code className="block truncate text-[17px] font-medium">{text}</code><p className="mt-1 text-[14.5px] text-white/75">{note}</p></div>
    <button type="button" onClick={copy} aria-label={`Copy ${text}`} className="grid size-10 shrink-0 place-items-center rounded-[11px] text-white/80 transition-colors hover:bg-white/12 hover:text-white">{done ? <Check size={18} weight="bold" /> : <Copy size={18} />}</button></li>;
}

/** The first page: one real item, live, and what stands behind it. */
export function Welcome({ theme, flip }: { theme: string; flip: () => void }) {
  const main = useRef<HTMLElement>(null), q = useLoad("quality", api.quality).data, jump = (id: string) => document.getElementById(id)?.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
  const real = q?.real.reduce((a, p) => ({ figures: a.figures + p.figures, accepted: a.accepted + p.accepted, wrong: a.wrong + p.wrong }), { figures: 0, accepted: 0, wrong: 0 });
  return (
    <main id="main" ref={main} tabIndex={-1} className="relative h-dvh overflow-x-hidden overflow-y-auto bg-canvas outline-none">
      <header className="sticky top-0 z-30 bg-canvas/88 backdrop-blur-md"><div className="mx-auto flex h-16 max-w-[1440px] items-center gap-8 px-10 max-[1080px]:px-6">
        <a href={href("welcome")} className="flex items-center gap-2.5 text-[17px] font-semibold tracking-[-0.022em]"><Mark size={24} />Milaan</a>
        <nav aria-label="On this page" className="ml-6 flex gap-1 max-[900px]:hidden">{LINKS.map(([id, word]) => <button key={id} type="button" onClick={() => jump(id)} className="rounded-lg px-3 py-1.5 text-[14.5px] font-medium text-ink-2 transition-colors hover:bg-hover hover:text-ink">{word}</button>)}</nav>
        <div className="ml-auto flex items-center gap-2"><IconButton label={theme === "dark" ? "Light screen" : "Dark screen"} onClick={flip}>{theme === "dark" ? <Sun size={18} /> : <Moon size={18} />}</IconButton><Button variant="primary" onClick={() => go()}>Open the files</Button></div>
      </div></header>

      <section aria-label="Milaan" className="mx-auto w-full max-w-[1440px] px-10 pt-12 max-[1080px]:px-6">
        <div className="mb-10 flex flex-wrap items-end justify-between gap-x-16 gap-y-6"><h1 className="max-w-[720px] text-[72px]/[72px] font-semibold tracking-[-0.052em] max-[1080px]:text-[52px]/[54px]">Every rupee, traced to the ink</h1>
          <p className="max-w-[460px] pb-1.5 text-[19px]/[29px] tracking-[-0.012em] text-ink-2">Milaan reads the papers behind a contractor's bill, handwriting included, and says for every line: pay, hold or ask.</p></div>
        <Stage />
      </section>

      <Part id="read" title="A model reads. The paper itself proves it." wide><StickyScroll scroller={main} steps={STEPS}>{(n) => <BookPage step={n} />}</StickyScroll></Part>

      <Part id="papers" title="One figure, three papers" text="What was agreed, what was measured and what is billed stand in three papers, often from three hands. Milaan sets them side by side and holds the line when they part."><Papers /></Part>

      {q && real && <Part id="results" title="Being sure is not being right" text={<>On a real city file, {q.real_file.name}, Milaan accepted {real.accepted} of {real.figures} figures without a person, and {real.wrong ? `${real.wrong} of them were wrong` : "none of them was wrong"}. The chart is a harder test: receipts it had never seen.</>}><div className="rounded-[18px] bg-panel p-10 shadow-card max-[1080px]:p-5"><Trade t={q.trade} /></div></Part>}

      <Part id="ask" title="Ask the file. In your own language."><Asks /></Part>

      <Part id="inside" title="From a phone photo to a decision" wide><Pipeline measured={q ? [...q.search, ...q.speed] : []} /></Part>

      <section id="run" aria-labelledby="run-h" className="relative mt-[132px] overflow-hidden bg-[#0b3a2a] text-white max-[1080px]:mt-20">
        <Tape className="!absolute inset-0 opacity-45" /><div className="relative mx-auto grid max-w-[1440px] grid-cols-2 items-center gap-20 px-10 py-[104px] max-[1080px]:grid-cols-1 max-[1080px]:gap-10 max-[1080px]:px-6 max-[1080px]:py-16">
          <div><h2 id="run-h" className="text-[44px]/[50px] font-semibold tracking-[-0.036em]">On your own machine. No page leaves it.</h2><div className="mt-8"><Button variant="primary" size="lg" onClick={() => go()}>Open the files</Button></div></div>
          <ul className="rounded-[18px] bg-[#0b3a2a]/90 px-7 py-2 shadow-[0_0_0_0.5px_rgb(255_255_255/0.2)] [&>li:first-child]:border-0"><Command text="deploy/local.sh" note="On a laptop, with saved readings of the sample papers" /><Command text="HF_TOKEN=hf_… deploy/gpu.sh" note="With Patram on one graphics card, for papers of your own" /></ul></div>
      </section>
      <footer className={cn("mx-auto flex max-w-[1440px] flex-wrap justify-between gap-x-16 gap-y-3 px-10 py-9 text-[13.5px]/[21px] text-ink-3 max-[1080px]:px-6")}>
        <p className="max-w-[640px]">The page and the rows are extracts from {file.name}: {file.credit}, published on {new URL(file.source).host}. They show figures only.</p><p className="max-w-[520px]">Milaan reader is fine-tuned from BharatGen Patram 1.5 7B. BharatGen does not endorse this product. Apache 2.0.</p></footer>
    </main>
  );
}
