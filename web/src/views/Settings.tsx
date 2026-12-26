import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import { cn } from "../kit/cn";
import { DropdownMenu } from "../kit/affectui/dropdown-menu";
import { SegmentedControl } from "../kit/affectui/segmented-control";
import { api, changePassword, REPLAY, signedIn, type AccessKey, type Machine, type Office, type Person, type Session } from "../lib/api";
import { clock, count, rs } from "../lib/format";
import { href } from "../lib/router";
import { refresh, useLoad } from "../lib/store";
import { Avatar } from "../ui/Avatar";
import { Button, Failed, Glyph, IconButton, Loading, Problem, say, useNarrow } from "../ui/bits";
import { Copy, DotsThree, Plus } from "../ui/icons";
import { toDesk, useDesk } from "../ui/desk";
import { KeyList } from "../ui/Keys";
import { PARTS } from "../ui/parts";
import { Head } from "../ui/Shell";
import { Sure, Window, type Step } from "../ui/Sure";

const ROLE = { engineer: "Decides about money", clerk: "Reads the papers" } as const;
const ago = (s: string | null) => { if (!s) return "never"; const m = (Date.now() - +new Date(s)) / 60000; return m < 2 ? "now" : m < 60 ? `${Math.round(m)} minutes ago` : m < 1440 ? count(Math.round(m / 60), "hour") + " ago" : m < 43200 ? count(Math.round(m / 1440), "day") + " ago" : clock(s).slice(0, 10); };
const size = (n: number) => (n > 1e12 ? `${(n / 1e12).toFixed(1)} TB` : n > 1e9 ? `${(n / 1e9).toFixed(n > 1e10 ? 0 : 1)} GB` : `${Math.max(1, Math.round(n / 1e6))} MB`);

const Block = ({ title, note, children }: { title: string; note?: ReactNode; children?: ReactNode }) => <section className="grid grid-cols-[240px_minmax(0,1fr)] gap-10 border-t border-line py-7 first:border-t-0 first:pt-1 max-[1000px]:grid-cols-1 max-[1000px]:gap-4"><div><h2 className="text-[15.5px]/[22px] font-semibold tracking-[-0.01em]">{title}</h2>{note && <p className="mt-0.5 text-[14px]/[20px] text-ink-2">{note}</p>}</div><div className="min-w-0 max-w-[620px]">{children}</div></section>;
const Row = ({ name, children }: { name: string; children: ReactNode }) => <div className="flex items-baseline justify-between gap-8 border-t border-line py-2.5 text-[14.5px] first:border-t-0 first:pt-0 narrow:gap-4"><dt className="text-ink-2">{name}</dt><dd className="num min-w-0 text-right font-medium narrow:whitespace-normal">{children}</dd></div>;

export function Settings({ part, person }: { part?: string; person: Session }) {
  const mine = PARTS.filter(([k, , , admin]) => (!admin || person.is_admin) && !(REPLAY && k === "people")), now = mine.find(([k]) => k === part) ?? mine[0]!;
  return (
    <>
      <Head title="Settings" note={now[2]} />
      <div className="grid grid-cols-[190px_minmax(0,1fr)] gap-10 px-7 pb-14 narrow:grid-cols-1 narrow:gap-5 narrow:px-4">
        <nav aria-label="Settings" className="flex flex-col gap-0.5 narrow:flex-row narrow:flex-wrap narrow:gap-1.5">{mine.map(([k, word]) => <a key={k} href={href("settings", k)} aria-current={k === now[0] ? "page" : undefined} className={cn("-ml-2.5 flex h-8 items-center rounded-lg px-2.5 text-[14px] font-medium transition-colors touch:h-11 narrow:ml-0 narrow:px-3.5", k === now[0] ? "bg-press text-ink" : "text-ink-2 hover:bg-hover hover:text-ink narrow:bg-hover")}>{word}</a>)}</nav>
        <div className="min-w-0">{now[0] === "people" ? <People person={person} /> : now[0] === "payments" ? <Payments person={person} /> : now[0] === "keys" ? <Keys /> : now[0] === "machine" ? <TheMachine /> : now[0] === "keyboard" ? <div className="max-w-[720px]"><KeyList /></div> : <You person={person} />}</div>
      </div>
    </>
  );
}

/* ---------- you ---------- */

function You({ person }: { person: Session }) {
  const [old, setOld] = useState(""), [now, setNow] = useState(""), [error, setError] = useState(""), [busy, setBusy] = useState(false);
  const save = async (e: FormEvent) => { e.preventDefault(); setBusy(true); setError(""); try { await changePassword(old, now); setOld(""); setNow(""); say("New password saved. You were signed out everywhere else."); } catch (x) { setError((x as Error).message); } setBusy(false); };
  return (
    <>
      <Block title="Your account" note="An administrator can change your name and what you may do."><dl><Row name="Name">{person.name}</Row><Row name="Sign-in name">{person.login}</Row><Row name="What you do">{ROLE[person.role]}{person.is_admin ? ", administrator" : ""}</Row></dl></Block>
      <Desk />
      {!signedIn() ? <Block title="Password" note="This is the demo. Nobody has a password here, and you can work as anybody." /> : <>
        <Block title="Password" note="At least 10 characters. A few words in a row are fine."><form onSubmit={save} className="flex max-w-[320px] flex-col gap-3">
          {([["The one you use now", old, setOld, "current-password"], ["The new one", now, setNow, "new-password"]] as const).map(([label, v, set, auto]) => <label key={label} className="flex flex-col gap-1.5 text-[13.5px] font-medium">{label}<input type="password" autoComplete={auto} className="field h-9 text-[15px] font-normal" value={v} onChange={(e) => { set(e.target.value); setError(""); }} /></label>)}
          <Problem>{error}</Problem><Button type="submit" className="w-fit" disabled={busy || !old || !now}>Change password</Button></form></Block>
        <Block title="Other computers" note="If you forgot to sign out somewhere."><Button onClick={() => void api.endOthers().then((r) => say(r.ended ? `Signed out in ${count(r.ended, "other place")}` : "You were signed in nowhere else")).catch((e: Error) => say(e.message))}>Sign out everywhere else</Button></Block></>}
    </>
  );
}

/** The program on the desktop, next to the others. */
function Desk() {
  const desk = useDesk();
  return (
    <Block title="On your desktop" note="Milaan in a window of its own, with its own icon.">
      {desk === "own" ? <p className="text-[14.5px]/[22px] text-ink-2">You are using it now.</p> : desk === "ready" ? <Button onClick={() => void toDesk().then((ok) => ok && say("Milaan is on your desktop"))}>Add Milaan to this computer</Button>
        : <p className="max-w-[60ch] text-[14.5px]/[22px] text-ink-2">In Chrome or Edge, open the menu of the browser and choose “Install Milaan”. In Safari on a Mac, choose File, then “Add to Dock”.</p>}</Block>);
}

/* ---------- people ---------- */

/** Shown once, right after it was made: a first password or a key. */
function Once({ what, text, note, close }: { what: string; text: string | null; note: string; close: () => void }) {
  return <Window open={!!text} close={close} title={what}><p className="mt-2 text-[14.5px]/[22px] text-ink-2">{note}</p><div className="mt-4 flex items-center gap-2 rounded-[12px] bg-hover p-1.5 pl-4"><code className="min-w-0 flex-1 text-[15px] font-semibold break-all select-all">{text}</code><IconButton label="Copy" onClick={() => void navigator.clipboard.writeText(text ?? "").then(() => say("Copied")).catch(() => say("The browser did not allow copying. Select the text."))}><Copy size={17} /></IconButton></div><div className="mt-5 flex justify-end"><Button variant="primary" onClick={close}>Done</Button></div></Window>;
}

function People({ person }: { person: Session }) {
  const load = useLoad<Person[]>("people", api.people), [step, setStep] = useState<Step | null>(null), [adding, setAdding] = useState(false), [first, setFirst] = useState<{ login: string; text: string } | null>(null);
  if (load.error && !load.data) return <Failed load={load} what="The people of your office" />;
  if (!load.data) return <Loading what="people" rows={4} />;
  const change = async (p: Person, body: Parameters<typeof api.changePerson>[1], done: string) => { const r = await api.changePerson(p.login, body); refresh("people"); if (r.first_password) setFirst({ login: p.login, text: r.first_password }); else say(done); };
  const quick = (p: Person, body: Parameters<typeof api.changePerson>[1], done: string) => void change(p, body, done).catch((e: Error) => say(e.message));
  return (
    <div className="max-w-[860px]">
      <div className="mb-3 flex items-center justify-between gap-3"><p className="text-[14px] text-ink-2">{count(load.data.filter((p) => p.active).length, "person", "people")} can sign in</p><Button variant="primary" onClick={() => setAdding(true)}><Plus size={16} weight="bold" />Add a person</Button></div>
      <table className="w-full border-separate border-spacing-0 text-[14.5px] narrow:block"><thead className="text-left text-[13px] text-ink-3 narrow:hidden"><tr>{["Name", "What they do", "Last seen", ""].map((h) => <th key={h} className="py-2 pr-4 font-normal">{h || <span className="sr-only">Change</span>}</th>)}</tr></thead>
        <tbody className="narrow:block">{load.data.map((p) => (
          <tr key={p.login} className={cn("narrow:grid narrow:grid-cols-[minmax(0,1fr)_auto] narrow:gap-x-3 narrow:gap-y-1.5 narrow:border-t narrow:border-line narrow:py-3 narrow:[&>*]:border-0 narrow:[&>*]:p-0", !p.active && "text-ink-3")}><th scope="row" className="border-t border-line py-2.5 pr-4 text-left font-normal"><span className="flex items-center gap-3"><Avatar name={p.login} size={28} /><span className="min-w-0"><b className="block font-medium">{p.name}{p.login === person.login ? " (you)" : ""}</b><span className="block text-[13px] text-ink-3 narrow:break-all">{p.login}</span></span></span></th>
            <td className="border-t border-line py-2.5 pr-4 narrow:order-1 narrow:pl-10!">{p.active ? <>{ROLE[p.role]}{p.is_admin && <span className="block text-[13px] text-ink-3">Administrator</span>}</> : "Shut out"}</td>
            <td className="num border-t border-line py-2.5 pr-4 text-ink-2 narrow:order-1 narrow:text-right"><span className="hidden text-ink-3 narrow:block">Last seen</span>{p.must_change && !p.seen_at ? "not yet" : ago(p.seen_at)}</td>
            <td className="w-8 border-t border-line py-2.5 narrow:w-auto narrow:text-right"><DropdownMenu align="end" width={250} aria-label={`Change ${p.name}`} trigger={({ triggerProps }) => <IconButton {...triggerProps} label={`Change ${p.name}`}><DotsThree size={20} weight="bold" /></IconButton>} items={[
              { label: ROLE.clerk, type: "radio", checked: p.role === "clerk", onSelect: () => quick(p, { role: "clerk" }, "Saved") }, { label: ROLE.engineer, type: "radio", checked: p.role === "engineer", onSelect: () => quick(p, { role: "engineer" }, "Saved") },
              { label: "Administrator", description: "Looks after people and the office", type: "checkbox", checked: p.is_admin, divider: true, onSelect: () => quick(p, { is_admin: !p.is_admin }, "Saved") },
              { label: "Change the name", divider: true, onSelect: () => setStep({ title: "Change the name", field: { label: "Name", value: p.name, empty: "Write a name.", max: 120 }, yes: "Save", run: (name) => change(p, { name }, "Saved") }) },
              { label: "New first password", onSelect: () => setStep({ title: `A new password for ${p.name}?`, text: "The old one stops working now, and they are signed out everywhere. They choose their own at the next sign-in.", yes: "Make one", run: () => change(p, { new_password: true }, "") }) },
              p.active ? { label: "Shut out", danger: true, divider: true, onSelect: () => setStep({ title: `Shut out ${p.name}?`, text: "They can't sign in any more, and their keys stop working. What they did stays in the history. You can let them in again.", yes: "Shut out", danger: true, run: () => change(p, { active: false }, "Shut out") }) } : { label: "Let in again", divider: true, onSelect: () => quick(p, { active: true }, "They can sign in again") }]} /></td></tr>))}</tbody></table>
      <Sure step={step} close={() => setStep(null)} />
      <AddPerson open={adding} close={() => setAdding(false)} made={(login, text) => { setAdding(false); refresh("people"); setFirst({ login, text }); }} />
      <Once what={`First password for ${first?.login ?? ""}`} text={first?.text ?? null} close={() => setFirst(null)} note="Give it to them yourself. It is shown only now, and they choose their own when they first sign in." />
    </div>
  );
}

function AddPerson({ open, close, made }: { open: boolean; close: () => void; made: (login: string, first: string) => void }) {
  const [name, setName] = useState(""), [login, setLogin] = useState(""), [role, setRole] = useState("clerk"), [admin, setAdmin] = useState(false), [error, setError] = useState(""), [busy, setBusy] = useState(false);
  useEffect(() => { if (open) { setName(""); setLogin(""); setRole("clerk"); setAdmin(false); setError(""); setBusy(false); } }, [open]);
  const add = async (e: FormEvent) => { e.preventDefault(); if (!name.trim() || !login.trim()) return setError("Write a name and a sign-in name."); setBusy(true); try { const r = await api.addPerson({ name: name.trim(), login, role, is_admin: admin }); made(r.login, r.first_password); } catch (x) { setError((x as Error).message); } setBusy(false); };
  return (
    <Window open={open} close={close} title="Add a person"><form onSubmit={add} className="mt-5 flex flex-col gap-4">
      <label className="flex flex-col gap-1.5 text-[13.5px] font-medium">Name<input autoFocus maxLength={120} className="field h-10 text-[15px] font-normal" value={name} onChange={(e) => { setName(e.target.value); setError(""); }} /></label>
      <label className="flex flex-col gap-1.5 text-[13.5px] font-medium">Sign-in name<input autoCapitalize="none" spellCheck={false} maxLength={80} className="field h-10 text-[15px] font-normal" value={login} onChange={(e) => { setLogin(e.target.value); setError(""); }} /></label>
      <div><p className="mb-1.5 text-[13.5px] font-medium">What they do</p><SegmentedControl aria-label="What they do" fullWidth value={role} onChange={setRole} options={[{ value: "clerk", label: ROLE.clerk }, { value: "engineer", label: ROLE.engineer }]} /></div>
      <label className="flex items-center gap-2.5 text-[14px] touch:min-h-11"><input type="checkbox" className="size-4 shrink-0 accent-(--tie)" checked={admin} onChange={(e) => setAdmin(e.target.checked)} />May also add people and change the office</label>
      <Problem>{error}</Problem><div className="flex justify-end gap-2.5"><Button onClick={close}>Cancel</Button><Button variant="primary" type="submit" disabled={busy}>Add</Button></div></form></Window>
  );
}

/* ---------- office and payments ---------- */

function Payments({ person }: { person: Session }) {
  const load = useLoad<Office>("office", api.office), [step, setStep] = useState<Step | null>(null), o = load.data;
  const narrow = useNarrow(), [mode, setMode] = useState(""), [cap, setCap] = useState(""), [why, setWhy] = useState(""), [error, setError] = useState(""), [busy, setBusy] = useState(false);
  useEffect(() => { if (o) { setMode(o.mode); setCap(o.auto_cap.replace(/\.0+$/, "")); setWhy(""); } }, [o]);
  if (load.error && !o) return <Failed load={load} what="The office" />;
  if (!o) return <Loading what="office" rows={4} />;
  const may = person.is_admin && person.role === "engineer", changed = mode !== o.mode || Number(cap || 0) !== Number(o.auto_cap);
  const save = async (e: FormEvent) => { e.preventDefault(); if (!/^\d+(\.\d{1,2})?$/.test(cap || "0")) return setError("Write the limit in rupees, with digits only."); setBusy(true); setError(""); try { await api.changeOffice({ mode, auto_cap: cap || "0", why }); refresh("office"); say("Saved in the history of the office"); } catch (x) { setError((x as Error).message); } setBusy(false); };
  return (
    <>
      <Block title="Office" note={person.is_admin ? undefined : "Only an administrator can change this."}><dl><Row name="Name">{o.name}{person.is_admin && <Button size="sm" className="ml-3" onClick={() => setStep({ title: "Name of the office", field: { label: "Name", value: o.name, empty: "Write a name.", max: 120 }, yes: "Save", run: async (name) => { await api.changeOffice({ name }); refresh("office"); } })}>Change</Button>}</Row><Row name="Bills">{o.counts.open} open, {o.counts.done} finished, {o.counts.bin} in the bin</Row><Row name="A bill in the bin is deleted after">{count(o.bin_days, "day")}</Row>{o.inbox && <Row name="Watched folder"><span className="break-all whitespace-normal">{o.inbox}</span>{o.inbox_problem && <span className="mt-1 block text-hold">Milaan can't take papers from it: {o.inbox_problem.toLowerCase()}. The user who runs Milaan needs the right to write there. <code>./milaan.sh check</code> says more.</span>}</Row>}</dl></Block>
      <Block title="Approving without a person" note="A line counts only when every paper agrees and every number is proved. Milaan never pays anybody. It only approves a line in place of an engineer.">
        <form onSubmit={save} className="flex flex-col gap-4"><fieldset disabled={!may} className="flex min-w-0 flex-col gap-4">
          <SegmentedControl aria-label="What Milaan may do by itself" value={mode} onChange={setMode} disabled={!may} options={[{ value: "shadow", label: narrow ? "A person decides" : "A person decides every line" }, { value: "live", label: narrow ? "Milaan may approve" : "Milaan may approve small bills" }]} />
          <p className="text-[14px]/[21px] text-ink-2">{mode === "live" ? "Lines that pass every check are approved, as long as the whole bill stays under the limit." : "Milaan only writes into the history what it would have approved. Run it like this for a few weeks and compare."}</p>
          <label className="flex w-fit flex-col gap-1.5 text-[13.5px] font-medium">Limit for one bill, in rupees<input inputMode="decimal" className="field num h-9 w-[200px] text-[15px] font-normal" value={cap} onChange={(e) => { setCap(e.target.value.trim()); setError(""); }} /></label>
          {changed && <label className="flex flex-col gap-1.5 text-[13.5px] font-medium">Why? It is kept in the history.<input maxLength={500} className="field h-9 text-[15px] font-normal" value={why} onChange={(e) => { setWhy(e.target.value); setError(""); }} /></label>}
          <Problem>{error}</Problem>{changed && <Button type="submit" variant="primary" className="w-fit" disabled={busy || !why.trim()}>Save</Button>}</fieldset>
          {!may && <p className="text-[13.5px] text-ink-3">Only an administrator who also decides about money can change this. The limit now is {rs(o.auto_cap)}.</p>}</form></Block>
      <Sure step={step} close={() => setStep(null)} />
    </>
  );
}

/* ---------- keys for other programs ---------- */

function Keys() {
  const load = useLoad<AccessKey[]>("keys", api.keys), [step, setStep] = useState<Step | null>(null), [made, setMade] = useState<string | null>(null);
  if (load.error && !load.data) return <Failed load={load} what="The keys" />;
  if (!load.data) return <Loading what="keys" rows={3} />;
  return (
    <div className="max-w-[720px]">
      <p className="max-w-[60ch] text-[14.5px]/[22px] text-ink-2">A key lets a program do what you may do: send papers in, read results, download the Excel file. Take it back when the program is gone. The addresses are listed in docs/API.md.</p>
      <Button className="mt-4" variant="primary" onClick={() => setStep({ title: "New key", field: { label: "What is it for?", empty: "Write which program will use it.", max: 100 }, yes: "Make the key", run: async (name) => { const r = await api.addKey(name); refresh("keys"); setTimeout(() => setMade(r.key), 250); } })}><Plus size={16} weight="bold" />New key</Button>
      {!!load.data.length && <ul className="mt-6">{load.data.map((k) => <li key={k.id} className="flex items-center gap-4 border-t border-line py-3 text-[14.5px]"><div className="min-w-0 flex-1"><b className="block truncate font-medium narrow:whitespace-normal">{k.name}</b><span className="text-[13px] text-ink-3">{k.login}, made {clock(k.at).slice(0, 10)}, used {ago(k.seen_at)}</span></div><Button size="sm" onClick={() => setStep({ title: `Take back “${k.name}”?`, text: "The program that uses it is refused from now on.", yes: "Take it back", danger: true, run: async () => { await api.dropKey(k.id); refresh("keys"); say("Taken back"); } })}>Take back</Button></li>)}</ul>}
      <Sure step={step} close={() => setStep(null)} /><Once what="Your new key" text={made} close={() => setMade(null)} note="Copy it now. It is not shown again." />
    </div>
  );
}

/* ---------- the machine ---------- */

function TheMachine() {
  const load = useLoad<Machine>("system", api.system), m = load.data;
  useEffect(() => { const t = setInterval(() => refresh("system"), 10000); return () => clearInterval(t); }, []);
  if (load.error && !m) return <Failed load={load} what="The state of this machine" />;
  if (!m) return <Loading what="machine" rows={6} />;
  const down = m.health.models.filter((x) => !x.ok).length, queue = Object.values(m.health.queue).reduce((a, b) => a + b, 0), full = m.disk_free / m.disk_total < 0.08, old = !m.last_backup || Date.now() - +new Date(m.last_backup) > 8 * 86400000;
  const Say = ({ ok, children }: { ok: boolean; children: ReactNode }) => <li className="flex items-start gap-2.5 py-1.5 text-[14.5px]/[21px]"><span className="mt-0.5"><Glyph result={ok ? "pass" : "ask"} size={17} /></span><span>{children}</span></li>;
  return (
    <>
      <Block title="Is everything well?" note="Looked at every ten seconds."><ul>
        <Say ok={m.health.database}>{m.health.database ? "The database answers." : "The database does not answer."}</Say>
        <Say ok={m.health.readers > 0}>{m.health.readers ? `${count(m.health.readers, "reader")} ${m.health.readers > 1 ? "take" : "takes"} pages from the queue.${m.health.last_read ? ` The last page was finished ${ago(m.health.last_read)}.` : ""}` : "No reader is running, so new pages only wait. Start it on the machine with ./milaan.sh start."}</Say>
        {(m.health.waiting_seconds ?? 0) > 600 && <Say ok={false}>The oldest page has waited for {count(Math.round(m.health.waiting_seconds! / 60), "minute")}.</Say>}
        {!!m.health.models.length && <Say ok={!down}>{down ? `${count(down, "model server")} of ${m.health.models.length} ${down > 1 ? "do" : "does"} not answer. Pages wait until ${down > 1 ? "they do" : "it does"}, and everything else works.` : `All ${m.health.models.length} model servers answer.`}</Say>}
        <Say ok={!m.failed}>{m.failed ? `${count(m.failed, "page")} could not be read. Open the bill, and turn or add the page again.` : "No page has failed."}</Say>
        <Say ok={!full}>{size(m.disk_free)} of {size(m.disk_total)} free on the disk.</Say>
        <Say ok={!old}>{m.last_backup ? `Last backup: ${clock(m.last_backup)}.` : "No backup was made yet. Run ./milaan.sh backup on the machine."}</Say></ul></Block>
      <Block title="Work"><dl><Row name="Pages waiting">{m.waiting}</Row><Row name="Jobs in the queue">{queue}</Row><Row name="Typical time for one page">{/saved/i.test(m.engine) ? "saved readings, no model here" : m.seconds_per_page == null ? "not measured yet" : `${m.seconds_per_page} seconds`}</Row><Row name="Running since">{clock(m.up_since)}</Row></dl></Block>
      <Block title="What it holds"><dl><Row name="Bills">{m.bills}</Row><Row name="Pages">{m.pages}</Row><Row name="Papers as they came in">{size(m.bytes)}</Row><Row name="Database">{size(m.database_bytes)}</Row></dl></Block>
      <Block title="Version" note="Weights, prompts, rules and code together have one number."><dl><Row name="Milaan">{m.version}</Row><Row name="Exact build">{m.release}</Row><Row name="Database">{m.database}</Row></dl></Block>
    </>
  );
}
