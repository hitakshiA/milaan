"""Reads whole job files with the engine of the product, without the server: prepare, read, prove, check the bill.
usage: python results/city/read.py FOLDER OUT [job ...]      FOLDER/<job>/ holds the papers of one job; needs MILAAN_PATRAM, MILAAN_HELPERS, MILAAN_WEIGHTS
       python results/city/read.py --build OUT [job ...]      proves and checks again from the saved readings, no model
CITY: what the city's server and we put in front of the clerk's own file name.
Every look at a page is kept in OUT/looks, so a second run after a change in the code only asks for what is new."""
import hashlib, json, os, re, sys, threading, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
AT_ONCE = int(os.environ.get("AT_ONCE", 14)); CITY = re.compile(r"^[a-z]+__(?:W[BO]-\w+-(?:-\d{6,}-|L\d-ifms\d+-\d+-\d-))?"); ORDER = {"rates": 0, "order": 0, "book": 1, "bill": 2}


class Looks:
    def __init__(self, d: Path): self.d = d; d.mkdir(parents=True, exist_ok=True); self.new = 0
    def get(self, k): f = self.d / f"{k}.json"; return json.loads(f.read_text()) if f.exists() else None
    def put(self, k, v): self.new += 1; f = self.d / f"{k}.json"; t = f.with_suffix(f".{threading.get_ident()}"); t.write_text(json.dumps(v)); t.rename(f)


def build(a: tuple[Path, str]) -> tuple[str, str]:
    """From the saved readings of one job to its papers and its checked bill."""
    out, job = a; d = out / job; (d / "build.json").unlink(missing_ok=True)      # when it fails, no bill of an earlier run may be counted in its place
    try:
        from milaan.build import assemble
        from milaan.engine import PageReads
        from milaan.rules import check, questions; from milaan.rules.run import money
        from milaan.types import Page
        S = [json.loads(f.read_text()) for f in sorted(d.glob("page.*.json"))]; P = [Page(**{**x["page"], "file_name": CITY.sub("", x["file"])}) for x in S]; R = [PageReads(page_id=x["page"]["id"], release="", reads=x["reads"]) for x in S]; t = time.time()
        papers = assemble(job, "construction", P, R, []); o = check("construction", papers); q = questions(papers, o)
        (d / "build.json").write_text(json.dumps({"job": job, "files": {x["page"]["id"]: x["file"] for x in S}, "papers": [json.loads(p.model_dump_json()) for p in papers], "out": json.loads(o.model_dump_json()), "money": {k: str(v) for k, v in money(o).items()}, "questions": [json.loads(x.model_dump_json()) for x in q], "seconds": round(time.time() - t, 1)}, ensure_ascii=False))
        return job, f"{len(P)} pages, {[str(p.kind) for p in papers]}, claimed {money(o).get('claimed')}, {len(q)} questions, {time.time() - t:.0f} s"
    except Exception as e:
        import traceback; (d / "failed.txt").write_text(traceback.format_exc()); return job, f"FAILED {e!r:.200}"


def rebuild(out: Path, jobs: list[str]) -> None:
    with ProcessPoolExecutor(max(1, (os.cpu_count() or 2) - 1)) as ex:
        for j, s in ex.map(build, [(out, j) for j in jobs]): print(j, s, flush=True)


_E = _L = None


def _start(looks: str) -> None:
    """Every process has its own engine: Python does one thing at a time per process, and a page needs one to three seconds of the processor."""
    global _E, _L
    import cv2; cv2.setNumThreads(1)
    from milaan.patram_engine import PatramEngine
    _E = PatramEngine(); _L = Looks(Path(looks))


def _ready(a: tuple[str, Path, Path]) -> list[dict]:
    j, f, d = a
    try: return [json.loads(p.model_dump_json()) for p in _E.prepare(j + "-" + hashlib.sha1(f.name.encode()).hexdigest()[:8], f.name, f.read_bytes(), str(d), cache=_L)]      # where a photo is cut is a look too: kept, so that a second run gives the same pages
    except Exception as e: print(j, f.name, "could not be opened:", repr(e)[:160], flush=True); return []


def _read(a: tuple[str, int, str, dict, Path]) -> dict | None:
    from milaan.types import Page
    j, n, name, p, d = a; t = time.time(); new = _L.new
    try: r = _E.read(Page(**p), cache=_L)
    except Exception as e: print(j, name, p["number"], "FAILED", repr(e)[:160], flush=True); return None
    (d / f"page.{n:03d}.json").write_text(json.dumps({"page": p, "reads": r.reads, "file": name}, ensure_ascii=False)); L = [x for x in r.reads if x.get("tokens")]
    return {"job": j, "file": name, "page": p["number"], "seconds": round(time.time() - t, 1), "looks": len(L), "new": _L.new - new, "tokens": sum(x["tokens"] for x in L)}


def main(src: Path, out: Path, only: list[str]) -> None:
    jobs = [d.name for d in sorted(src.iterdir()) if d.is_dir() and (not only or d.name in only)]; t0 = time.time(); F = []
    for j in jobs:
        (out / j / "pages").mkdir(parents=True, exist_ok=True); F += [(j, f, out / j / "pages") for f in sorted((f for f in (src / j).iterdir() if f.suffix.lower() in (".pdf", ".jpg", ".jpeg", ".png")), key=lambda f: (ORDER.get(f.name.split("__")[0], 1), f.name))]
    with ProcessPoolExecutor(AT_ONCE, initializer=_start, initargs=(str(out / "looks"),)) as ex, open(out / "read.log", "a") as log:
        P, n = [], {}
        for (j, f, d), L in zip(F, ex.map(_ready, F)):
            for p in L: P.append((j, n.get(j, 0), f.name, p, out / j)); n[j] = n.get(j, 0) + 1
        t1 = time.time(); print(f"{len(jobs)} jobs, {len(F)} files, {len(P)} pages upright and flat after {t1 - t0:.0f} s", flush=True); S = []
        for r in ex.map(_read, P):
            if r: S.append(r); log.write(json.dumps(r | {"at": round(time.time() - t0, 1)}) + "\n"); log.flush()
    s = time.time() - t1; print(f"READ {len(S)} of {len(P)} pages in {s:.0f} s, {s / max(1, len(P)):.1f} s a page, {sum(r['looks'] for r in S)} looks ({sum(r['new'] for r in S)} new), {sum(r['tokens'] for r in S)} tokens", flush=True); rebuild(out, jobs)
    if len(S) < len(P): sys.exit(f"{len(P) - len(S)} pages could not be read. Start it again: what was read is kept.")


if __name__ == "__main__":
    A = sys.argv[1:]
    if A[0] == "--build": o = Path(A[1]).expanduser(); rebuild(o, A[2:] or sorted(d.name for d in o.iterdir() if d.is_dir() and any(d.glob("page.*.json"))))
    else: main(Path(A[0]).expanduser(), Path(A[1]).expanduser(), A[2:])
