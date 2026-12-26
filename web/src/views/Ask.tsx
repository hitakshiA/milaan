import { useEffect, useRef, useState, type FormEvent } from "react";
import { motion } from "motion/react";
import { ThinkingOrb } from "thinking-orbs";
import type { Answer, Project } from "../types";
import { cn } from "../kit/cn";
import { ResizableHandle, ResizablePanel, ResizablePanelGroup } from "../kit/affectui/resizable";
import { api, REPLAY } from "../lib/api";
import { href } from "../lib/router";
import { useLoad } from "../lib/store";
import { Button, Empty, Failed, finger, Loading, Problem, useKeys, useNarrow } from "../ui/bits";
import { pageTitle } from "../ui/file";
import { ArrowUp, CaretDown } from "../ui/icons";
import { Viewer } from "../ui/Viewer";
import { Worked } from "../ui/Worked";

const kept = new Map<string, { list: Answer[]; at: number }>();

export function Ask({ project, first }: { project: Project; first?: string }) {
  const was = kept.get(project.id), [list, setList] = useState<Answer[]>(was?.list ?? []), [at, setAt] = useState(was?.at ?? 0), [text, setText] = useState(""), [busy, setBusy] = useState<string | null>(null), [error, setError] = useState(""), [hit, setHit] = useState(0), [near, setNear] = useState("");
  const box = useRef<HTMLInputElement>(null), narrow = useNarrow(), now = busy ? undefined : list[at], silent = !!now?.not_found && near !== now.question, found = silent ? [] : now?.found ?? [], on = found[hit];      // without an answer no page stands beside the question, or it would look like one
  useEffect(() => { kept.set(project.id, { list, at }); }, [project.id, list, at]);
  const pages = useLoad(found.length ? `rows:ask:${[...new Set(found.map((f) => f.page_id))].join()}` : null, async () => Object.fromEntries((await Promise.all([...new Set(found.map((f) => f.page_id))].map((id) => api.page(id)))).map((p) => [p.page.id, p.page])));
  const saved = useLoad(REPLAY ? `saved:${project.id}` : null, () => api.saved(project.id)).data, means = (q: string) => saved?.find((x) => x.question === q)?.means;
  const put = async (question: string) => {
    if (!question.trim()) return box.current?.focus();
    setBusy(question.trim()); setError("");
    try { const a = await api.ask(project.id, question.trim()); setList((l) => [a, ...l.filter((x) => x.question !== a.question)].slice(0, 12)); setAt(0); setHit(0); setText(""); } catch (e) { setError((e as Error).message); }
    setBusy(null);
  };
  useEffect(() => { if (first && kept.get(project.id)?.list[0]?.question !== first) void put(first); }, [first]);
  const step = (by: number) => (e: KeyboardEvent) => { if (!found.length) return; e.preventDefault(); setHit((i) => Math.max(0, Math.min(found.length - 1, i + by))); };
  useKeys({ "/": (e) => { e.preventDefault(); box.current?.focus(); }, ArrowDown: step(1), ArrowUp: step(-1), Escape: () => (document.activeElement as HTMLElement).blur() });
  // Examples are made from papers that are really in this file.
  const inv = project.papers.find((p) => p.kind === "invoice" && p.number), pipe = project.papers.flatMap((p) => p.rows).find((r) => r.slip === "copied_wrong" && r.figures.pipe_no?.state === "accept")?.figures.pipe_no?.text, lr = project.papers.find((p) => p.kind === "lorry_receipt")?.number;
  const item = project.papers.filter((p) => p.kind === "invoice").flatMap((p) => p.rows).find((r) => r.item_no)?.item_no, book = project.papers.find((p) => p.kind === "measurement_book")?.rows.find((r) => r.item_no)?.item_no;
  const ideas = [project.papers.some((p) => /bill$/.test(p.kind)) && "What is the total amount of the bill?", book && project.papers.some((p) => p.kind === "running_bill") && "Which items are billed above the measured quantity?", project.papers.some((p) => p.kind === "agreement") && "बिल की कुल रकम कितनी है?", pipe && `Where else is pipe ${pipe}?`, inv && `Which papers mention ${inv.number}?`, item && `Which invoice covers item ${item}?`, lr && `Where is receipt ${lr}?`, !item && book && `Where is item ${book} measured?`].filter((x): x is string => !!x).slice(0, 6);
  if (!project.papers.length && project.progress.stage !== "done" && project.progress.total) return <Empty title="The papers are still being read"><p>You can ask about them as soon as they are read. Milaan shows how far it is under Papers.</p><Button href={href("p", project.id, "file")}>Watch the reading</Button></Empty>;
  if (!project.papers.length) return <Empty missing title="There are no papers yet"><p>Add papers first. Then ask about any number, name or item in them.</p></Empty>;
  const composer = (
    <form className={cn("flex items-center gap-2 rounded-[18px] bg-raised py-1.5 pr-1.5 pl-5 shadow-card transition-shadow focus-within:shadow-[0_0_0_1.5px_var(--tie-line)]")} onSubmit={(e: FormEvent) => { e.preventDefault(); void put(text); }}>
      <label className="min-w-0 flex-1"><span className="sr-only">Your question</span><input ref={box} autoFocus={!finger()} value={text} onChange={(e) => setText(e.target.value)} placeholder="Type a question" autoComplete="off" className="h-10 w-full bg-transparent text-[16px] touch:h-11 outline-none placeholder:text-ink-3" /></label>
      <button type="submit" aria-label="Ask" disabled={!!busy} className="grid size-10 shrink-0 place-items-center rounded-[13px] touch:size-11 bg-tie-2 text-white transition-colors hover:bg-tie-lift disabled:opacity-50"><ArrowUp size={18} weight="bold" /></button>
    </form>
  );
  const open = !!list.length || !!busy;
  if (!open) return (
    <div className={cn("ideas mx-auto flex min-h-full w-full max-w-[680px] flex-col px-7 narrow:px-4", REPLAY ? "pt-10 pb-12 narrow:pt-5" : "justify-center pb-24")}>
      <h1 className="text-[28px]/[36px] font-semibold tracking-[-0.024em]">Ask the papers</h1><p className="mt-1.5 mb-6 text-[15px]/[23px] text-ink-2">Ask in any of 14 languages. Milaan finds the answer, shows the page it stands on, and says so when the papers don't hold it.</p>
      {composer}<Problem>{error}</Problem>
      {REPLAY ? <Saved of={project.id} ask={(q) => void put(q)} /> : !!ideas.length && <ul className="mt-2 flex flex-col">{ideas.map((q) => <li key={q}><button type="button" className="link -mx-2 rounded-lg px-2 py-1.5 text-left text-[15px] text-ink-2 hover:bg-hover hover:text-ink" onClick={() => void put(q)}>{q}</button></li>)}</ul>}
    </div>
  );
  const answer = (
      <div className="flex h-full flex-col">
        <div className="min-h-0 flex-1 overflow-auto px-7 pt-6 narrow:px-4 narrow:pt-4" aria-live="polite" data-testid="answer" data-tour="answer">
          {busy ? <div className="flex items-center gap-4 pt-2" role="status"><ThinkingOrb state="searching" size={64} theme="auto" /><p className="text-[17px] font-semibold">{busy}</p></div>
            : now && <motion.section key={now.question} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.3 }}><h1 className="title">{now.question}</h1>{means(now.question) && <p className="mt-1 text-[14px]/[20px] text-ink-3">In English: {means(now.question)}</p>}
              {now.not_found ? <><p className="mt-3 text-[16px] font-medium text-hold">The papers don't say.</p><p className="mt-1 text-ink-2">{now.text && !/^Not found/.test(now.text) ? now.text : "No page answers this well enough. Check the number, or ask with fewer words."}</p>{silent && !!now.found.length && <Button className="mt-4" onClick={() => { setNear(now.question); setHit(0); }}>Show the closest pages</Button>}{!silent && <><h2 className="mt-5 text-[14.5px] font-semibold">The closest pages. They do not answer the question.</h2><ol className="mt-2 flex flex-col gap-1">{found.map((f, i) => { const page = pages.data?.[f.page_id]; return <li key={i}><button type="button" aria-pressed={i === hit} onClick={() => setHit(i)} className={cn("w-full rounded-[10px] px-3 py-2 text-left text-[14px]/[20px]", i === hit ? "bg-sunk" : "hover:bg-hover")}><span className="font-medium">{page ? pageTitle(project, page) : "Opening page"}</span><q className="mt-0.5 line-clamp-2 block text-ink-2">{f.quote}</q></button></li>; })}</ol></>}<Searched a={now} /></> : <>
                {now.worked ? <><Worked sum={now.worked} text={now.text} pages={pages.data} project={project} on={hit} pick={setHit} /><Searched a={now} /></> : <><p className="mt-2 text-[15px]/[23px] text-ink-2">{now.text}</p>
                <ol className="hits mt-5 flex flex-col gap-2">{found.map((f, i) => { const page = pages.data?.[f.page_id]; return (
                  <li key={i} data-on={i === hit} data-knot={i === hit && f.box ? "" : undefined} className={cn("relative rounded-[14px] p-4 transition-colors", i === hit ? "bg-sunk shadow-card" : "hover:bg-hover")}><div className="flex items-baseline justify-between gap-4"><button type="button" className="cover text-left font-medium" aria-pressed={i === hit} onClick={() => setHit(i)}>{page ? pageTitle(project, page) : "Opening page"}</button><small className="shrink-0 text-[13px] text-ink-3">{f.why}</small></div>
                    <q className="mt-2 block text-[14px] text-ink-2">{f.quote}</q></li>); })}</ol><Searched a={now} /></>}</>}</motion.section>}
          {list.length > 1 && !busy && <section className="mt-8 pb-6"><h2 className="text-[14px] font-semibold text-ink-3">Asked before</h2><ul className="mt-1.5">{list.map((a, i) => i !== at && <li key={a.question}><button type="button" className="link -mx-2 flex w-full justify-between gap-4 rounded-lg px-2 py-1.5 text-left hover:bg-hover" onClick={() => { setAt(i); setHit(0); }}>{a.question}<span className="shrink-0 text-ink-3">{a.not_found ? "not found" : a.worked?.shown || `${a.found.length} found`}</span></button></li>)}</ul></section>}
          {REPLAY && !busy && <div className="pb-8"><Saved of={project.id} ask={(q) => void put(q)} few /></div>}
        </div>
        <div className="shrink-0 px-7 pt-3 pb-6 narrow:px-3 narrow:pt-2 narrow:pb-2.5">{error && <Problem>{error}</Problem>}{composer}</div>
      </div>
  );
  const paper = pages.error ? <Failed load={pages} what="The page" /> : on && pages.data?.[on.page_id] ? <Viewer page={pages.data[on.page_id]!} title={pageTitle(project, pages.data[on.page_id]!)} marks={on.box ? [{ id: "hit", label: on.why, box: on.box, tone: now?.not_found ? "plain" : "good" }] : []} active="hit" /> : found.length ? <Loading what="page" /> : <div className="h-full bg-desk" />;
  // On a phone the page stands above the answer, once there is one to show.
  if (narrow) return <div className="absolute inset-0 flex flex-col">{!!found.length && <div className="h-[42%] shrink-0 border-b border-line">{paper}</div>}<div className="relative min-h-0 flex-1 overflow-hidden">{answer}</div></div>;
  return (
    <div className="absolute inset-0 border-t border-line"><ResizablePanelGroup className="h-full">
      <ResizablePanel defaultSize={40} minSize={30}>{answer}</ResizablePanel>
      <ResizableHandle aria-label="Width of the page" />
      <ResizablePanel defaultSize={60} minSize={30}>{paper}</ResizablePanel>
    </ResizablePanelGroup></div>
  );
}

/** How the answer was found, or why there is none: every step of the search, and how good the best piece had to be. */
function Searched({ a }: { a: Answer }) {
  if (!a.steps?.length) return null;
  const top = 4, part = (x: number) => `${Math.min(100, Math.max(0, (x / top) * 100))}%`, ok = a.best !== null && a.needed !== null && a.best >= a.needed;
  return (
    <details className="group mt-6 text-[14px]"><summary className="-mx-2 inline-flex list-none items-center gap-1.5 rounded-lg px-2 py-1 font-medium text-ink-2 hover:bg-hover hover:text-ink touch:min-h-11">{a.worked ? "How it was worked out" : "How it was found"}<CaretDown size={14} className="transition-transform group-open:rotate-180" /></summary>
      <dl className="mt-2 flex flex-col">{a.steps.map((s) => <div key={s.name} className="grid grid-cols-[150px_minmax(0,1fr)] gap-4 border-t border-line py-2.5 narrow:grid-cols-1 narrow:gap-0.5"><dt className="font-medium">{s.name}</dt><dd className="text-ink-2">{s.text}</dd></div>)}
        {a.best !== null && a.needed !== null && <div className="grid grid-cols-[150px_minmax(0,1fr)] gap-4 border-t border-line py-2.5 narrow:grid-cols-1 narrow:gap-0.5"><dt className="font-medium">Sure enough?</dt><dd className="text-ink-2">The best passage scores {a.best.toFixed(2)} of 4. An answer needs {a.needed.toFixed(2)}.
          <span aria-hidden="true" className="relative mt-3 mb-1 block h-1.5 rounded-full bg-press"><i className={cn("absolute inset-y-0 left-0 rounded-full", ok ? "bg-tie-line" : "bg-hold-line")} style={{ width: part(a.best) }} /><i className="absolute -inset-y-1 w-0.5 rounded-full bg-ink" style={{ left: part(a.needed) }} /></span></dd></div>}</dl></details>
  );
}

const TONGUES: [string, string, string][] = [["English", "en", "English"], ["Hindi", "hi", "हिन्दी"], ["Marathi", "mr", "मराठी"], ["Bengali", "bn", "বাংলা"], ["Tamil", "ta", "தமிழ்"], ["Telugu", "te", "తెలుగు"], ["Gujarati", "gu", "ગુજરાતી"], ["Urdu", "ur", "اردو"], ["Kannada", "kn", "ಕನ್ನಡ"], ["Odia", "or", "ଓଡ଼ିଆ"], ["Malayalam", "ml", "മലയാളം"], ["Punjabi", "pa", "ਪੰਜਾਬੀ"], ["Assamese", "as", "অসমীয়া"], ["Nepali", "ne", "नेपाली"]];
/** The online copy has no model behind it. These are the questions whose answers were saved. */
function Saved({ of, ask, few = false }: { of: string; ask: (q: string) => void; few?: boolean }) {
  const all = useLoad(`saved:${of}`, () => api.saved(of)).data ?? [], [lang, setLang] = useState("English"), [every, setEvery] = useState(false), have = TONGUES.filter(([l]) => all.some((q) => q.lang === l)), list = all.filter((q) => q.lang === lang || (!q.lang && lang === "English" && !all.some((x) => x.lang && x.question === q.question))), code = TONGUES.find(([l]) => l === lang)![1], most = few ? 6 : 8;
  if (!all.length) return null;
  return (
    <section aria-label="Saved questions" className={few ? "mt-8" : "mt-6"}><div className="flex items-center justify-between gap-4"><h2 className="text-[14px] font-semibold text-ink-3">Questions you can ask here</h2>
      <select aria-label="Language" value={lang} onChange={(e) => setLang(e.target.value)} className="field h-8 w-auto py-0 text-[14px]">{have.map(([l, , name]) => <option key={l} value={l}>{name}</option>)}</select></div>
      <ul lang={code} dir={code === "ur" ? "rtl" : undefined} className="mt-2 flex flex-col">{(every ? list : list.slice(0, most)).map((q) => <li key={q.question}><button type="button" className="link -mx-2 w-full rounded-lg px-2 py-1.5 text-start text-[15px] text-ink-2 hover:bg-hover hover:text-ink" onClick={() => ask(q.question)}>{q.question}</button></li>)}</ul>
      {list.length > most && <Button className="mt-3" aria-expanded={every} onClick={() => setEvery(!every)}>{every ? "Show fewer" : `Show all ${list.length} questions`}</Button>}</section>
  );
}
