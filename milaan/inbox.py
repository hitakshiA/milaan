"""A folder that is watched, so a scanner or a shared drive can send papers in without a browser.

  inbox/School wall, ward 12/*.pdf     one bill, named like the folder. More files put there later join the same bill
  inbox/scan0042.pdf                   a bill of its own, named like the file

A file is taken when it has not changed for a few seconds. Taken files move to `inbox/taken`, refused ones to `inbox/refused` with a line that says why. Nothing is deleted.
"""
from __future__ import annotations
import os, tempfile, threading, time
from pathlib import Path
from . import jobs
from .jobs.flow import Flow
from .jobs.policy import Problem
from .rules import PACKS
from .store.watch import fault, log

QUIET, EVERY = 5.0, 3.0            # seconds without a change; seconds between two looks
OWN = ("taken", "refused")
WHO = "inbox"


def trouble(folder: Path) -> str | None:
    """Why nothing can be taken from this folder, in the words of the machine, or None. Taking a file moves it, so reading alone is not enough."""
    try:
        for n in OWN: (folder / n).mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=folder, prefix=".milaan-"): return None
    except OSError as e: return e.strerror or str(e)


class Inbox:
    def __init__(self, flow: Flow, folder: Path, customer: str = "", pack: str = "construction"):
        if pack not in PACKS: raise SystemExit(f"MILAAN_INBOX_PACK says {pack!r}. It has to be one of {', '.join(PACKS)}.")
        self.f, self.folder, self.customer, self.pack, self.stop, self.seen, self.told = flow, Path(folder), customer, pack, threading.Event(), {}, set()

    def _whose(self) -> str | None:
        """Papers never land in an office somebody guessed: with several offices the setting has to name one."""
        there = self.f.store.customers()
        if self.customer: return self.customer if self.customer in there else None
        if len(there) == 1: return there[0]
        if there: self._say("inbox_names_no_office", count=len(there))
        return None

    def _say(self, what: str, key: str = "", **more) -> None:
        """The same thing goes into the log once, not every three seconds."""
        if (what, key) not in self.told: self.told.add((what, key)); log(what, **more)

    def start(self) -> "Inbox":
        threading.Thread(target=self._loop, daemon=True, name="milaan-inbox").start(); return self

    def _loop(self) -> None:
        while not self.stop.wait(EVERY):
            try: self.look()
            except Exception as e: log("inbox_failed", **fault(e))

    def _still(self, p: Path) -> bool:
        """True when size and time are the same as at a look at least QUIET seconds ago."""
        s = p.stat(); now = (s.st_size, s.st_mtime_ns); was = self.seen.get(p)
        if was is None or was[0] != now: self.seen[p] = (now, time.monotonic()); return False
        return time.monotonic() - was[1] >= QUIET and s.st_size > 0

    def look(self) -> int:
        """Takes what is ready. Returns the number of files."""
        if trouble(self.folder): self._say("inbox_not_writable"); return 0      # Settings and `check` say why. A folder that is put right later is taken up by itself
        self.told.discard(("inbox_not_writable", "")); customer = self._whose()
        if not customer: return 0                                          # nobody has set Milaan up yet, or it is not clear whose these are
        took = 0
        for d in sorted(p for p in self.folder.iterdir() if not p.name.startswith(".") and p.name not in OWN and not p.is_symlink()):
            files = sorted(p for p in d.rglob("*") if p.is_file() and not p.is_symlink() and not any(x.startswith(".") for x in p.relative_to(d).parts)) if d.is_dir() else [d]
            calm = [self._still(p) for p in files]                         # each is looked at, so each gets its time
            if not files or not all(calm): continue
            if not all(os.access(p, os.R_OK) and os.access(p.parent, os.W_OK) for p in files): self._say("inbox_file_not_readable", str(d)); continue      # one closed file does not hold up the others
            took += self._take(customer, d, files)
        self.seen = {p: x for p, x in self.seen.items() if p.exists()}; return took

    def _take(self, customer: str, d: Path, files: list[Path]) -> int:
        name = (d.name if d.is_dir() else d.stem).strip()[:200] or "From the inbox"; who = {"customer_id": customer, "login": WHO, "role": "clerk"}; good = []
        for p in files:
            data = p.read_bytes()
            try:
                if len(data) > self.f.s.max_file_mb << 20: raise Problem(413, "file_too_large", f"{p.name} is larger than {self.f.s.max_file_mb} MB.")
                self.f.look(p.name, data); good.append((p, data))
            except Problem as e: self._move(p, d, "refused", e.text)
        if not good: return 0
        with self.f.store.tx(customer) as c: r = c.execute("select id from project where name = %s and gone_at is null and done_at is null order by at desc limit 1", (name,)).fetchone() if d.is_dir() else None
        pid = r["id"] if r else self.f.new_project(who, name, self.pack)
        try: self.f.upload(who, pid, [(p.name, data) for p, data in good], "bulk")
        except Problem as e:
            for p, _ in good: self._move(p, d, "refused", e.text)
            return 0
        jobs.start_files(customer, pid); jobs.start_reads(customer, pid)
        for p, _ in good: self._move(p, d, "taken")
        log("inbox_took", customer=customer, project=pid, count=len(good)); return len(good)

    def _move(self, p: Path, d: Path, to: str, why: str = "") -> None:
        goal = self.folder / to / (p.relative_to(self.folder) if d.is_dir() else p.name); goal.parent.mkdir(parents=True, exist_ok=True); n, free = 2, goal
        while free.exists(): free = goal.with_name(f"{goal.stem} ({n}){goal.suffix}"); n += 1
        p.rename(free)
        if why: free.with_name(free.name + ".why.txt").write_text(why + "\n")
        if d.is_dir():
            for x in [p.parent, *p.parent.parents]:                        # an empty folder is tidied away, and nothing else
                if x == self.folder or not x.is_relative_to(d): break
                try: x.rmdir()
                except OSError: break
