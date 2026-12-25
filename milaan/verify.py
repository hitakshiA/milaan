"""`milaan verify`: is every paper still there and unchanged, and is the history whole? For after a restore, a move to another machine, or a bad disk. It changes nothing."""
from __future__ import annotations
import sys
from concurrent.futures import ThreadPoolExecutor
from .record import check_all, read_seals
from .settings import Settings
from .store import Store, sha
from .store.blobs import Blobs


def papers(store: Store, blobs: Blobs) -> tuple[int, list[str]]:
    """Every file as it came in and every page picture carries the hash of its content as its name. Returns how many there are, and what is wrong."""
    want: dict[str, str] = {}
    for cu in store.customers():
        with store.tx(cu) as c:
            for r in c.execute("select blob, name from file"): want[r["blob"]] = r["name"]
            for r in c.execute("select g.image_blob, g.original_blob, g.number, f.name from page g join file f on f.id = g.file_id"):
                for b in (r["image_blob"], r["original_blob"]): want.setdefault(b, f"{r['name']}, page {r['number']}")

    def look(x: tuple[str, str]) -> str | None:
        blob, name = x
        try: p = blobs.path(blob); return None if sha(p.read_bytes()) == p.stem else f"{name}: its content was changed ({blob})"
        except FileNotFoundError: return f"{name}: is gone ({blob})"
        except (OSError, ValueError) as e: return f"{name}: can't be read ({e})"
    with ThreadPoolExecutor(8) as ex: return len(want), [w for w in ex.map(look, want.items()) if w]


def main(s: Settings) -> int:
    seals = [x for f in sorted({s.seal_file, *s.seal_file.parent.glob("seals*.jsonl")}) for x in read_seals(f)]; store = Store(s.db_url, 2)
    try: n, bad = papers(store, Blobs(s.blobs, s.data_dir)); history = check_all(store, seals)
    finally: store.close()
    print(f"{n - len(bad)} of {n} papers and pictures are there and unchanged."); print("\n".join(f"  {x}" for x in bad[:50]), end="\n" if bad else "")
    print("\n".join(["The history is NOT whole:"] + [f"  {x}" for x in history[:50]]) if history else f"The history is whole. {len(seals)} seals outside the database agree.")
    if not seals: print("There are no seals outside the database, so a history that was cut off at its end would not be noticed.", file=sys.stderr)
    return int(bool(bad or history))
