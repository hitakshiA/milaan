import { useEffect, useRef, useState, type FormEvent } from "react";
import { api } from "../lib/api";
import { count } from "../lib/format";
import { refresh, useLoad } from "../lib/store";
import { Button, Failed, finger, Glyph, Key, Loading, Problem, useNarrow } from "../ui/bits";
import { OnPage } from "../ui/Ink";

/** A few figures the machine has already accepted, read again by people who are not told what it read. Too many mistakes and it stops accepting by itself. */
export function SpotView() {
  const load = useLoad("spots", api.spots), state = useLoad("spot-status", api.spotStatus), [text, setText] = useState(""), [error, setError] = useState(""), [busy, setBusy] = useState(false), [done, setDone] = useState(0), input = useRef<HTMLInputElement>(null), narrow = useNarrow();
  const q = load.data?.[0], s = state.data;
  useEffect(() => { setText(""); setError(""); if (!finger()) input.current?.focus(); }, [q?.id]);
  const save = async (value: string | null) => {
    if (!q || busy) return;
    if (value !== null && !value.trim()) { setError("Type what you see, or press “I can't read it”."); return input.current?.focus(); }
    setBusy(true); setError("");
    try { await api.spotAnswer(q.id, value?.trim() ?? null); setDone((n) => n + 1); refresh("spots", "spot-status"); } catch (e) { setError((e as Error).message); }
    setBusy(false);
  };
  if (load.error && !load.data) return <Failed load={load} what="The double-check" />;
  if (!load.data) return <Loading what="double-check" rows={5} />;
  const state_ = s && <div className="rounded-[14px] bg-sunk px-4 py-3.5"><p className="flex items-start gap-2 text-[15px]/[21px] font-semibold"><span className="grid h-[21px] place-items-center"><Glyph result={s.wrong ? "hold" : s.checked ? "pass" : "cannot_check"} size={17} /></span>{s.checked ? `${s.wrong} of ${s.checked} checked numbers were wrong` : "Nobody has checked one yet"}</p><p className="mt-1 text-[14px]/[20px] text-ink-2">{s.auto_accept ? "Milaan may go on accepting numbers that its sums prove." : `Milaan has stopped accepting numbers by itself${s.stop_reason ? `: ${s.stop_reason}` : ""}.`}</p></div>;
  const why = <p className="mt-1.5 text-[14.5px]/[21px] text-ink-2">Milaan was sure about these numbers and asked nobody. Two people read a few of them again, picked by chance, without seeing what it read. If too many are wrong, it stops by itself.</p>;
  if (!q) return <div className="mx-auto flex max-w-[560px] flex-col gap-6 px-7 pt-14 narrow:px-4 narrow:pt-6"><div><h1 className="title">{done ? "That is all for you" : "Nothing to double-check now"}</h1>{why}</div>{state_}</div>;
  return (
    <div className="absolute inset-0 grid grid-cols-[minmax(0,1fr)_410px] max-[1000px]:grid-cols-[minmax(0,1fr)_350px] narrow:flex narrow:flex-col">
      <OnPage key={q.id} figure={q.crop_url.split("/")[3]!} url={q.crop_url} where="The page it stands on" className="h-full narrow:h-[45%] narrow:shrink-0" />
      <aside aria-label="The number to double-check" className="flex min-h-0 flex-col overflow-auto border-l border-line px-6 pt-5 pb-6 narrow:relative narrow:flex-1 narrow:border-t narrow:border-l-0 narrow:px-4 narrow:pt-3.5">
        <h1 className="title">Double-check Milaan</h1>{!narrow && why}
        <p className="num mt-7 text-[13.5px] text-ink-3 narrow:mt-0.5">{count(load.data.length, "number")} to double-check</p>
        <h2 className="mt-1.5 text-[19px]/[26px] font-semibold tracking-[-0.018em]">{q.text}</h2>
        <form className="mt-3 flex flex-col gap-2.5" onSubmit={(e: FormEvent) => { e.preventDefault(); void save(text); }}>
          <div className="flex w-full items-center gap-2 rounded-[14px] bg-hover p-1.5 pl-4 transition-shadow focus-within:shadow-[0_0_0_2px_var(--tie-line)]"><label className="min-w-0 flex-1"><span className="sr-only">What you see in the ring</span><input ref={input} autoFocus={!finger()} autoComplete="off" spellCheck={false} value={text} readOnly={busy} onChange={(e) => { setText(e.target.value); setError(""); }} placeholder="Type what you see" aria-invalid={!!error} aria-describedby="spot-error" className="num h-10 w-full bg-transparent text-[19px] touch:h-11 font-medium outline-none placeholder:text-[16px] placeholder:font-normal placeholder:text-ink-3" /></label><Button variant="primary" size="lg" type="submit" disabled={busy}>Save<Key on>↵</Key></Button></div>
          <Problem id="spot-error">{error}</Problem>
          <div className="-mt-1"><Button disabled={busy} onClick={() => void save(null)}>I can't read it</Button></div>
        </form>
        <div className="mt-auto pt-8 narrow:mt-0 narrow:pt-5">{narrow && <div className="mb-4">{why}</div>}{state_}</div>
      </aside>
    </div>
  );
}
