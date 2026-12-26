import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import { api, changePassword, getPerson, isNew, MOCK, setUp, signIn, signInWith, signOut } from "../lib/api";
import { refresh, useLoad } from "../lib/store";
import { Button, Problem } from "../ui/bits";
import { Mark } from "../ui/Shell";
import { Tape } from "../ui/Tape";

const Page = ({ title, note, children }: { title: string; note?: ReactNode; children: ReactNode }) => (
  <div className="grid h-dvh grid-cols-2 bg-panel p-2 max-[900px]:grid-cols-1">
    <main id="main" className="flex flex-col overflow-auto p-8 narrow:p-4"><p className="flex w-fit items-center gap-2.5 text-[16px] font-semibold tracking-[-0.02em]"><Mark />Milaan</p>
      <div className="m-auto w-full max-w-[360px] py-8"><h1 className="text-[28px]/[36px] font-semibold tracking-[-0.024em]">{title}</h1>{note && <p className="mt-1.5 text-[15px]/[23px] text-ink-2">{note}</p>}{children}</div></main>
    <Tape className="rounded-[16px] max-[900px]:hidden" />
  </div>
);
interface FieldProps { label: string; hint?: string; value: string; set: (s: string) => void; type?: string; auto?: string; first?: boolean; bad?: boolean }
export const Field = ({ label, hint, value, set, type = "text", auto = "off", first, bad }: FieldProps) => (
  <label className="flex flex-col gap-1.5 text-[14px] font-medium">{label}<input type={type} autoFocus={first} autoComplete={auto} autoCapitalize="none" spellCheck={false} className="field h-11 text-[16px] font-normal" value={value} onChange={(e) => set(e.target.value)} aria-invalid={bad} />{hint && <span className="text-[13px]/[18px] font-normal text-ink-3">{hint}</span>}</label>);

function useForm(run: () => Promise<unknown>, done: () => void) {
  const [error, setError] = useState(""), [busy, setBusy] = useState(false);
  const send = async (e: FormEvent) => { e.preventDefault(); setBusy(true); setError(""); try { await run(); done(); } catch (x) { setError((x as Error).message); setBusy(false); } };
  return { error, setError, busy, send };
}

/** Who gets in: the first person of a new installation, somebody with a password, or an access code from the command line. */
export function SignIn({ onDone }: { onDone: () => void }) {
  const [way, setWay] = useState<"new" | "password" | "code">(isNew() ? "new" : "password");
  return way === "new" ? <First onDone={onDone} have={() => setWay("password")} /> : way === "code" ? <Code onDone={onDone} back={() => setWay("password")} /> : <Password onDone={onDone} code={() => setWay("code")} />;
}

function First({ onDone, have }: { onDone: () => void; have: () => void }) {
  const [office, setOffice] = useState(""), [name, setName] = useState(""), [login, setLogin] = useState(""), [password, setPassword] = useState("");
  const f = useForm(async () => { if (!office.trim() || !name.trim() || !login.trim()) throw new Error("Fill in all four fields."); try { await setUp({ office, name, login, password }); } catch (x) { if ((x as { code?: string }).code === "already_set_up") have(); throw x; } }, onDone);
  const load = useLoad(MOCK ? null : "health", api.canRead);
  useEffect(() => { if (load.data !== false) return; const t = setInterval(() => refresh("health"), 6000); return () => clearInterval(t); }, [load.data]);
  return (
    <Page title="Set up Milaan" note={`Milaan runs on this machine${load.data ? ", and its reader is ready" : ""}. Make the first account. It is yours, and it can add the others.`}>
      {load.data === false && <p role="status" className="mt-5 rounded-[12px] bg-wait-soft px-3.5 py-3 text-[14px]/[20px]"><b className="font-semibold">The reader is still loading its model.</b> That takes one to five minutes after a start. You can make the account now. Papers you add wait until it answers.</p>}
      <form className="mt-7 flex flex-col gap-4" onSubmit={f.send}>
        <Field first label="Name of the office" value={office} set={setOffice} auto="organization" /><Field label="Your name" value={name} set={setName} auto="name" />
        <Field label="Sign-in name" hint="Small letters and digits, or an e-mail address. Nothing is ever sent to it." value={login} set={setLogin} auto="username" /><Field label="Password" hint="At least 10 characters. A few words in a row are fine." type="password" value={password} set={setPassword} auto="new-password" />
        <Problem>{f.error}</Problem><Button variant="primary" size="lg" type="submit" disabled={f.busy}>{f.busy ? "Making the account" : "Start"}</Button>
      </form></Page>
  );
}

function Password({ onDone, code }: { onDone: () => void; code: () => void }) {
  const [login, setLogin] = useState(""), [password, setPassword] = useState(""), [stay, setStay] = useState(false);
  const f = useForm(async () => { if (!login.trim() || !password) throw new Error("Write your sign-in name and your password."); await signInWith(login, password, stay); }, onDone);
  return (
    <Page title="Sign in">
      <form className="mt-7 flex flex-col gap-4" onSubmit={f.send}>
        <Field first label="Sign-in name" value={login} set={setLogin} auto="username" /><Field label="Password" type="password" value={password} set={setPassword} auto="current-password" />
        <label className="flex w-fit items-center gap-2.5 text-[14px] touch:min-h-11"><input type="checkbox" className="size-4 shrink-0 accent-(--tie)" checked={stay} onChange={(e) => setStay(e.target.checked)} />Stay signed in for 30 days on this computer</label>
        <Problem>{f.error}</Problem><Button variant="primary" size="lg" type="submit" disabled={f.busy}>{f.busy ? "Signing in" : "Sign in"}</Button>
        <p className="mt-2 text-[13.5px]/[20px] text-ink-3">Forgot the password? An administrator of your office can give you a new one. <button type="button" onClick={code} className="font-medium text-ink-2 underline decoration-line-2 underline-offset-3 hover:text-ink touch:block touch:min-h-11">Use an access code</button></p>
      </form></Page>
  );
}

function Code({ onDone, back }: { onDone: () => void; back: () => void }) {
  const [code, setCode] = useState(""), f = useForm(async () => { if (!code.trim()) throw new Error("Write your access code."); await signIn(code.trim()); }, onDone);
  return (
    <Page title="Use an access code" note="The person who looks after this machine can print one for you.">
      <form className="mt-7 flex flex-col gap-4" onSubmit={f.send}><Field first label="Access code" type="password" value={code} set={setCode} auto="one-time-code" /><Problem>{f.error}</Problem><Button variant="primary" size="lg" type="submit" disabled={f.busy}>Sign in</Button>
        <button type="button" onClick={back} className="mt-1 w-fit text-[13.5px] font-medium text-ink-2 underline decoration-line-2 underline-offset-3 hover:text-ink touch:block touch:min-h-11">Sign in with a password</button></form></Page>
  );
}

/** Somebody else chose the first password, so the person has to choose an own one before anything else. */
export function OwnPassword({ onDone }: { onDone: () => void }) {
  const [old, setOld] = useState(""), [now, setNow] = useState(""), f = useForm(() => changePassword(old, now), onDone);
  return (
    <Page title={`Welcome, ${getPerson().name}`} note="Choose your own password. The one you were given stops working then.">
      <form className="mt-7 flex flex-col gap-4" onSubmit={f.send}><Field first label="The password you were given" type="password" value={old} set={setOld} auto="current-password" /><Field label="Your new password" hint="At least 10 characters. A few words in a row are fine." type="password" value={now} set={setNow} auto="new-password" />
        <Problem>{f.error}</Problem><Button variant="primary" size="lg" type="submit" disabled={f.busy}>Save and go on</Button><button type="button" onClick={() => void signOut()} className="w-fit text-[13.5px] font-medium text-ink-2 underline decoration-line-2 underline-offset-3 hover:text-ink touch:block touch:min-h-11">Sign out</button></form></Page>
  );
}
