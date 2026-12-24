"""The sealed record. Each line carries the hash of the line before it, the database refuses changes, and the newest seal is also written to a file outside the database.

What this proves: an edit, a missing line or a cut-off end is found, even when done by the database owner, as long as the outside file is out of that person's reach.
"""
from __future__ import annotations
import argparse, json, os, sys, threading
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from .store import Store, sha
from .types import Event

FIELDS = ("at", "who", "what", "about", "before", "after", "release", "trace")


def seal_of(prev: str, *parts: str | None) -> str:
    """The same sum the database makes (schema.sql, seal_of)."""
    return sha(prev + "\n" + "\n".join("-" if p is None else f"{len(p.encode())}:{p}" for p in parts))


class Outside:
    """The file outside the database. Lines are only ever added."""
    def __init__(self, path: Path):
        self.path = Path(path); self.path.parent.mkdir(parents=True, exist_ok=True); self.lock = threading.Lock(); self.heads: dict[tuple, dict] = {}
        for x in read_seals(self.path): self._note(x)
        if self.path.exists() and self.path.stat().st_size and self.path.read_bytes()[-1:] != b"\n":
            with open(self.path, "ab") as f: f.write(b"\n")   # a line cut by a crash must not swallow the next one

    def _note(self, x: dict) -> None:
        k = (x["customer"], x["chain"])
        if k not in self.heads or x["seq"] >= self.heads[k]["seq"]: self.heads[k] = x

    def write(self, heads: list[dict]) -> None:
        if not heads: return
        last = {(h["customer"], h["chain"]): h for h in heads}.values()
        data = "".join(json.dumps({"at": datetime.now(timezone.utc).isoformat(), **h}) + "\n" for h in last).encode()
        with self.lock:
            fd = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
            try: os.write(fd, data); os.fsync(fd)
            finally: os.close(fd)
            for h in last: self._note(h)


def read_seals(path: Path) -> list[dict]:
    if not Path(path).exists(): return []
    out = []
    for line in Path(path).read_text().splitlines():
        try: out.append(json.loads(line))
        except ValueError: pass   # a line cut by a power loss; the next one covers it
    return out


class Book:
    """One database transaction that can also add lines to the record."""
    def __init__(self, c, customer: str): self.c, self.customer, self.heads = c, customer, []

    def write(self, chain: str, who: str, what: str, about: str, release: str, trace: str, before: str | None = None, after: str | None = None) -> None:
        r = self.c.execute("select * from append_record(%s,%s,%s,%s,%s,%s,%s,%s)", (chain, who, what, about, before, after, release, trace)).fetchone()
        self.heads.append({"customer": self.customer, "chain": chain, "seq": r["r_seq"], "seal": r["r_seal"]})


class Records:
    def __init__(self, store: Store, outside: Outside): self.store, self.outside = store, outside

    @contextmanager
    def tx(self, customer: str):
        with self.store.tx(customer) as c:
            b = Book(c, customer); yield b
        self.outside.write(b.heads)   # after the commit: the file never names a line that does not exist

    def catch_up(self) -> None:
        """After a crash between commit and file write. Never hides a loss: older lines in the file stay and are still compared."""
        for customer in self.store.customers():
            with self.store.tx(customer) as c: rows = c.execute("select distinct on (chain) chain, seq, seal from record order by chain, seq desc").fetchall()
            self.outside.write([{"customer": customer, **r} for r in rows if self.outside.heads.get((customer, r["chain"]), {"seq": 0})["seq"] < r["seq"]])

    def events(self, customer: str, project: str) -> tuple[list[dict], str | None]:
        """The lines of one project, and the first thing wrong with them (None when all is well)."""
        with self.store.tx(customer) as c: rows = c.execute("select * from record where chain = %s order by seq", (project,)).fetchall()
        head = self.outside.heads.get((customer, project))
        problem = check_chain(customer, project, rows, [head] if head else [])
        return [{**Event(**{k: r[k] for k in Event.model_fields}).model_dump(), "trace": r["trace"]} for r in rows], problem


def check_chain(customer: str, chain: str, rows: list[dict], seals: list[dict]) -> str | None:
    prev = "start"
    for n, r in enumerate(rows, 1):
        if r["seq"] != n: return f"line {n} is missing"
        if r["seal"] != seal_of(prev, customer, chain, str(n), *(r[f] for f in FIELDS)): return f"line {n} was changed, or a line before it"
        prev = r["seal"]
    for s in seals:
        if s["seq"] > len(rows): return f"lines after {len(rows)} were cut off: the outside file has seen line {s['seq']}"
        if rows[s["seq"] - 1]["seal"] != s["seal"]: return f"line {s['seq']} does not match the outside file: the record was written again"
    return None


def check_all(store: Store, seals: list[dict]) -> list[str]:
    """Every chain of every customer, then what the lines vouch for: saved readings, results, answers and decisions."""
    bad: list[str] = []; by_chain: dict[tuple, list[dict]] = {}
    for s in seals: by_chain.setdefault((s["customer"], s["chain"]), []).append(s)
    customers = store.customers()
    for customer in customers:
        with store.tx(customer) as c:
            chains = [r["chain"] for r in c.execute("select distinct chain from record")]
            for chain in sorted(set(chains) | {ch for cu, ch in by_chain if cu == customer}):
                rows = c.execute("select * from record where chain = %s order by seq", (chain,)).fetchall()
                p = check_chain(customer, chain, rows, by_chain.get((customer, chain), []))
                if p: bad.append(f"{customer}/{chain}: {p}")
            for r in c.execute("select step, key, output, output_sha from step_run where step <> 'model_call'"):
                if sha(r["output"]) != r["output_sha"]: bad.append(f"{customer}: saved {r['step']} {r['key'][:12]} was changed")
            for r in c.execute("select r.chain, r.seq, r.about from record r where r.what = 'read' and r.after is not null and not exists (select 1 from step_run s where s.step = 'read' and s.output_sha = r.after)"):
                bad.append(f"{customer}/{r['chain']}: the reading behind line {r['seq']} ({r['about']}) is gone or was changed")
            for r in c.execute("select a.project_id, a.seq from answer a where not exists (select 1 from record r where r.chain = a.project_id and r.what = 'answered' and r.about = 'figure ' || a.figure_id || ' (answer ' || a.seq || ')' and r.who = a.who and r.after is not distinct from coalesce(a.text, '(can''t read)'))"):
                bad.append(f"{customer}/{r['project_id']}: answer {r['seq']} does not match the record")
            for r in c.execute("select d.project_id, d.n from decision d where not exists (select 1 from record r where r.chain = d.project_id and r.what = 'decided' and r.about = 'line ' || d.line_id || ' (decision ' || d.n || ')' and r.who = d.who and r.after = d.decision || coalesce(': ' || d.reason, ''))"):
                bad.append(f"{customer}/{r['project_id']}: decision {r['n']} does not match the record")
    bad += [f"{cu}/{ch}: the whole customer is gone" for cu, ch in by_chain if cu not in customers]
    return bad


def main(argv: list[str] | None = None) -> None:
    from .settings import settings
    a = argparse.ArgumentParser(prog="milaan-record", description="Checks the sealed record. Leaves with 1 if anything was edited, removed or cut off.")
    a.add_argument("--seals", action="append", type=Path, help="an outside seal file; may be given more than once. Default: MILAAN_SEAL_FILE")
    o = a.parse_args(argv); s = settings(); store = Store(s.db_url, 2)
    files = o.seals or [s.seal_file]; seals = [x for f in files for x in read_seals(f)]
    try: bad = check_all(store, seals)
    finally: store.close()
    print("\n".join(bad) if bad else f"All records are whole. {len(seals)} outside seals agree.")
    if not seals: print("Warning: no outside seals were given, so a cut-off or fully rewritten record would not be noticed.")
    sys.exit(1 if bad else 0)


if __name__ == "__main__": main()
