import { useEffect, useRef, useState, type FormEvent } from "react";
import { api } from "../lib/api";
import { count } from "../lib/format";
import { refresh, useLoad } from "../lib/store";
import { Button, Empty, Failed, Glyph, Key, Loading, Problem } from "../ui/bits";
import { Around, Ink } from "../ui/Ink";

/** A few figures the machine has already accepted, read again by people who are not told what it read. Too many mistakes and it stops accepting by itself. */
export function SpotView() {
  const load = useLoad("spots", api.spots), state = useLoad("spot-status", api.spotStatus), [text, setText] = useState(""), [error, setError] = useState(""), [busy, setBusy] = useState(false), [done, setDone] = useState(0), input = useRef<HTMLInputElement>(null);
  const q = load.data?.[0], s = state.data;
  useEffect(() => { setText(""); setError(""); input.current?.focus(); }, [q?.id]);
  const save = async (value: string | null) => {
    if (!q || busy) return;
    if (value !== null && !value.trim()) { setError("Write what you see, or press the button if you can't read it."); return input.current?.focus(); }
    setBusy(true); setError("");
    try { await api.spotAnswer(q.id, value?.trim() ?? null); setDone((n) => n + 1); refresh("spots", "spot-status"); } catch (e) { setError((e as Error).message); }
    setBusy(false);
  };
  if (load.error && !load.data) return <Failed load={load} what="The spot check" />;
  if (!load.data) return <Loading what="spot check" rows={5} />;
  return (
    <div className="grid min-h-full grid-cols-[minmax(0,1fr)_340px] gap-10 px-7 max-[1180px]:grid-cols-1">
      {!q ? <div className="grid place-items-center"><Empty title="Nothing to check now"><p>{done ? `You checked ${count(done, "figure")}. Another person looks at the same ones.` : "New figures come here by chance as papers are read."}</p></Empty></div> : (
        <div className="mx-auto flex w-full max-w-[720px] flex-col items-center justify-center py-10">
          <h1 className="text-center text-[24px]/[32px] font-semibold tracking-[-0.02em]">{q.text}</h1>
          <div className="mt-7 grid min-h-[178px] w-full place-items-center rounded-[18px] bg-white p-6 shadow-card"><Ink url={q.crop_url} alt="The cut-out ink" className="crop h-[132px] max-w-full min-w-24 object-contain" /></div>
          <form className="mt-6 flex w-full flex-col items-center gap-3" onSubmit={(e: FormEvent) => { e.preventDefault(); void save(text); }}>
            <div className="flex w-full max-w-[520px] items-center gap-2 rounded-[16px] bg-hover p-1.5 pl-5 transition-shadow focus-within:shadow-[0_0_0_2px_var(--tie-line)]"><label className="flex-1"><span className="sr-only">What you see in the ink</span><input ref={input} autoFocus autoComplete="off" spellCheck={false} value={text} readOnly={busy} onChange={(e) => { setText(e.target.value); setError(""); }} placeholder="Write what you see" aria-invalid={!!error} aria-describedby="spot-error" className="num h-11 w-full bg-transparent text-[20px] font-medium outline-none placeholder:font-normal placeholder:text-ink-3" /></label><Button variant="primary" size="lg" type="submit" disabled={busy}>Save and next<Key on>↵</Key></Button></div>
            <Button variant="quiet" disabled={busy} onClick={() => void save(null)}>Can't read</Button>
            <Problem id="spot-error">{error}</Problem>
          </form>
          <Around key={q.id} url={q.context_url} where={`${count(load.data.length, "figure")} waiting for you`} />
        </div>
      )}
      <aside className="border-l border-line py-7 pl-7 max-[1180px]:border-l-0 max-[1180px]:pl-0" aria-labelledby="spot-why"><h2 id="spot-why" className="title">Is the machine still right?</h2>
        {s && <><p className="mt-5 flex items-start gap-2 text-[17px]/[24px] font-semibold"><span className="grid h-6 place-items-center"><Glyph result={s.wrong ? "hold" : s.checked ? "pass" : "cannot_check"} size={18} /></span>{s.checked ? `${s.wrong} of ${s.checked} checked figures were wrong` : "No figure has been checked by two people yet"}</p>
          <p className="mt-2 text-ink-2">{s.auto_accept ? "Milaan may accept figures its sums prove." : `Milaan has stopped accepting figures by itself${s.stop_reason ? `: ${s.stop_reason}` : ""}.`}</p></>}
        <p className="mt-5 text-[14px]/[21px] text-ink-3">These figures were accepted without a person. Two people read each one again, without seeing what the machine read. If too many are wrong, it stops by itself.</p></aside>
    </div>
  );
}
