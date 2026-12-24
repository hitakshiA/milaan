import { useState, type FormEvent } from "react";
import { signIn } from "../lib/api";
import { href } from "../lib/router";
import { Button, Problem } from "../ui/bits";
import { Mark } from "../ui/Shell";
import { Tape } from "../ui/Tape";

export function SignIn({ onDone }: { onDone: () => void }) {
  const [code, setCode] = useState(""), [error, setError] = useState(""), [busy, setBusy] = useState(false);
  const enter = async (e: FormEvent) => {
    e.preventDefault();
    if (!code.trim()) return setError("Write your access code.");
    setBusy(true);
    try { await signIn(code.trim()); onDone(); } catch (x) { setError((x as Error).message); setBusy(false); }
  };
  return (
    <div className="grid h-dvh grid-cols-2 bg-panel p-2 max-[900px]:grid-cols-1">
      <main id="main" className="flex flex-col p-8"><a href={href("welcome")} className="flex w-fit items-center gap-2.5 text-[16px] font-semibold tracking-[-0.02em]"><Mark />Milaan</a>
        <form className="m-auto flex w-full max-w-[340px] flex-col" onSubmit={enter}>
          <h1 className="text-[28px]/[36px] font-semibold tracking-[-0.024em]">Sign in</h1>
          <label htmlFor="code" className="mt-7 mb-1.5 text-[14px] font-medium">Access code from your office</label><input id="code" type="password" autoFocus autoComplete="current-password" className="field h-11 text-[16px]" value={code} onChange={(e) => { setCode(e.target.value); setError(""); }} aria-invalid={!!error} aria-describedby="code-error" />
          <div className="my-2"><Problem id="code-error">{error}</Problem></div><Button variant="primary" size="lg" type="submit" disabled={busy}>Sign in</Button>
        </form></main>
      <Tape className="rounded-[16px] max-[900px]:hidden" />
    </div>
  );
}
