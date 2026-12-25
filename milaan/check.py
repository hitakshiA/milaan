"""`milaan check`: looks at everything this copy needs and says in plain words what is wrong and what to do about it."""
from __future__ import annotations
import json, os, shutil, tempfile, time, urllib.request
from pathlib import Path
import psycopg
from .settings import Settings
from .store import VERSION

GOOD, LOOK, BAD = "ok", "look", "wrong"


def _folder(p: Path) -> str | None:
    try:
        p.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=p): return None
    except OSError as e: return e.strerror or str(e)


def look(s: Settings) -> list[tuple[str, str, str]]:
    """(state, what was looked at, what was found)"""
    out: list[tuple[str, str, str]] = []; say = lambda state, what, text: out.append((state, what, text))
    try:
        with psycopg.connect(s.db_url, connect_timeout=5) as c:
            empty = c.execute("select milaan.nobody_yet()").fetchone()[0]; say(GOOD, "Database", "answers")
            say(LOOK if empty else GOOD, "People", f"nobody can sign in yet. Open {s.public_url} and make the first account" if empty else "somebody can sign in")
    except psycopg.errors.UndefinedFunction: say(BAD, "Database", f"it is older than this program (version {VERSION} is needed). Run: milaan migrate")
    except psycopg.errors.UndefinedTable: say(BAD, "Database", "it is empty. Run: milaan migrate")
    except psycopg.Error as e: say(BAD, "Database", f"no connection: {str(e).strip().splitlines()[-1]}")
    for name, p in (("Folder for the papers", s.data_dir), ("Folder for the seals", s.seal_file.parent)) + ((("Inbox folder", s.inbox),) if s.inbox else ()):
        wrong = _folder(p); say(BAD if wrong else GOOD, name, f"{p}: {wrong}. Give the user that runs Milaan the right to write there" if wrong else str(p))
    if s.inbox:
        try:
            with psycopg.connect(s.db_url, connect_timeout=5) as c: offices = [r[0] for r in c.execute("select milaan.customer_ids()")]
            if s.inbox_customer and s.inbox_customer not in offices: say(BAD, "Inbox office", f"there is no office '{s.inbox_customer}'. There is: {', '.join(offices) or 'none yet'}")
            elif not s.inbox_customer and len(offices) > 1: say(BAD, "Inbox office", f"there are {len(offices)} offices, so nothing is taken from the inbox until INBOX_OFFICE says whose it is: {', '.join(offices)}")
            else: say(GOOD, "Inbox office", s.inbox_customer or (offices[0] if offices else "the first one that is made"))
        except psycopg.Error: pass                                       # said above
    if s.data_dir.exists():
        d = shutil.disk_usage(s.data_dir); free = d.free / 1e9; say(BAD if free < 2 else LOOK if free < 10 else GOOD, "Room on the disk", f"{free:.0f} GB free of {d.total / 1e9:.0f}")
    if not s.model_urls: say(LOOK if s.engine not in ("fake",) else GOOD, "Reader", "no address is set in MILAAN_MODEL_URLS, so its state is not watched")
    for u in s.model_urls:
        t = time.time()
        try:
            with urllib.request.urlopen(u.rstrip("/") + "/health", timeout=5) as r: say(GOOD if r.status == 200 else BAD, "Model server", f"{u} answers in {1000 * (time.time() - t):.0f} ms")
        except OSError as e: say(BAD, "Model server", f"{u} does not answer ({getattr(e, 'reason', e)}). It needs some minutes after a start. Look at it with: ./milaan.sh logs patram")
    if s.auth == "demo": say(LOOK, "Sign-in", "demo mode: anybody who can open this address can act as anybody. For this computer only")
    elif not s.public_url.startswith("https") and "localhost" not in s.public_url and "127.0.0.1" not in s.public_url: say(LOOK, "Address", f"{s.public_url} is not encrypted. Put Milaan behind https before others use it")
    else: say(GOOD, "Address", s.public_url)
    try: s.load_engine(); say(GOOD, "Reading engine", s.engine or "not set")
    except Exception as e: say(BAD, "Reading engine", f"{type(e).__name__}: {e}")
    mark = Path(s.data_dir) / "last_backup"
    say(GOOD if mark.exists() and time.time() - mark.stat().st_mtime < 8 * 86400 else LOOK, "Backup", f"last one {mark.read_text().strip()}" if mark.exists() else "none yet. Run: ./milaan.sh backup")
    return out


def main(s: Settings, as_json: bool = False) -> int:
    got = look(s); bad = any(x[0] == BAD for x in got)
    if as_json: print(json.dumps([dict(zip(("state", "what", "found"), x)) for x in got], ensure_ascii=False)); return int(bad)
    colour = {GOOD: "32", LOOK: "33", BAD: "31"}; paint = (lambda st: f"\033[{colour[st]}m{st:<6}\033[0m") if os.isatty(1) else (lambda st: f"{st:<6}")
    for st, what, found in got: print(f"{paint(st)}{what:<24}{found}")
    print("\nSomething is wrong. Fix the lines marked 'wrong' first." if bad else "\nMilaan is ready."); return int(bad)
