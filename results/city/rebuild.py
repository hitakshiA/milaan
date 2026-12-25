"""The blind tests on city bills once more, from Patram's saved readings to the counted figures: no graphics card, no download, about ten minutes on eight cores.
usage: rebuild.py OUT [first] [second] [third] [loose] [run ...]      nothing named: every set and every run whose readings are here
What happens: the readings (saved/*.tar.xz) are unpacked after their hashes were checked; every bill is built from them, that is proved, laid beside its other papers and checked; the result is compared with the keys typed by eye (keys/).
A blind run is built with the code as it was frozen before the test (code/*.tar.xz, every file checked against the list of hashes made at the freeze), all others with the code of this folder. The counts go to OUT/counts.
In the saved readings every word that could name a person, a firm or a street has been replaced by other letters (mask.py). The figures are as Patram wrote them.
What is not in the repository: the pages themselves. They are public. `draw.py get FOLDER` fetches them, and `read.py FOLDER OUT` reads them anew with a graphics card."""
from __future__ import annotations
import hashlib, json, subprocess, sys, tarfile, time
from pathlib import Path
import os
HERE = Path(__file__).resolve().parent
# set -> run -> (readings, frozen code or nothing). Two readings: the second reader's looks are laid beside the first one's, page by page
RUNS = {"first": {"blind": (["first.blind"], "first"), "now": (["first.now"], ""), "published": (["first.published"], ""), "both": (["first.published", "first.now"], "")},
        "second": {"blind": (["second.blind"], "second"), "now": (["second.blind"], "")},
        "third": {"published": (["third.published"], "third"), "tuned": (["third.tuned"], "third"), "both": (["third.published", "third.tuned"], "third")},
        "loose": {"now": (["loose"], "")}}
FROZEN = {"first": "frozen.txt", "second": "frozen2.txt", "third": "frozen3.txt"}
sha = lambda f: hashlib.sha256(f.read_bytes()).hexdigest()


def unpack(name: str, to: Path) -> Path:
    """One archive, after its hash was compared with the list. Unpacked once."""
    f = HERE / name; want = dict(l.split()[::-1] for l in (HERE / "SHA256SUMS").read_text().splitlines() if l.strip()); d = to / f.name.removesuffix(".tar.xz")
    if not f.exists(): raise SystemExit(f"{f} is missing. Nothing was counted.")
    if want.get(name) != sha(f): raise SystemExit(f"{f} is not the file the list of hashes speaks of. Nothing was counted.")
    if not (d / ".whole").exists():
        d.mkdir(parents=True, exist_ok=True)
        with tarfile.open(f) as t: t.extractall(d, filter="data")
        (d / ".whole").write_text(want[name])
    return d


def frozen(name: str, to: Path) -> Path:
    """The code of a freeze, file by file as listed then."""
    d = unpack(f"code/{name}.tar.xz", to / "code"); L = [l.split() for l in (HERE / FROZEN[name]).read_text().splitlines() if len(l.split()) == 2 and len(l.split()[0]) == 64]; bad = [f for h, f in L if (d / f).exists() and sha(d / f) != h]; there = sum((d / f).exists() for _, f in L)
    if bad: raise SystemExit(f"Code of the {name} freeze: these files differ from the list of hashes: {bad}")
    print(f"  code as frozen for the {name} test: {there} of {len(L)} files on the list, all as listed", flush=True); return d


def lay(names: list[str], out: Path, to: Path) -> int:
    """The readings of one run, one folder per bill. With two readers their looks stand in one file, the second one's marked."""
    D = [unpack(f"saved/{n}.tar.xz", out / "saved") for n in names]; n = 0
    for f in sorted(D[0].glob("*/page.*.json")):
        x = json.loads(f.read_text())
        for d in D[1:]:
            g = d / f.parent.name / f.name; y = json.loads(g.read_text()) if g.exists() else None
            if y is None or y["page"]["id"] != x["page"]["id"]: raise SystemExit(f"The second reader has no reading of {f.parent.name} {f.name}")
            x["reads"] += [r | {"copy": 2} for r in y["reads"]]
        (to / f.parent.name).mkdir(parents=True, exist_ok=True); (to / f.parent.name / f.name).write_text(json.dumps(x, ensure_ascii=False)); n += 1
    return n


def main(out: Path, names: list[str]) -> None:
    from table import COUNTS, count, make
    sets = [s for s in RUNS if s in names] or list(RUNS); only = [n for n in names if n not in RUNS]; t0 = time.time(); same = True
    for s in sets:
        runs = {r: v for r, v in RUNS[s].items() if not only or r in only}; have = {r: v for r, v in runs.items() if all((HERE / f"saved/{n}.tar.xz").exists() for n in v[0])}
        if not have and s not in names: print(f"\n{s}: no saved readings here, left out", flush=True); continue
        if have != runs and (only or s in names): raise SystemExit(f"{s}: the readings of {sorted(set(runs) - set(have))} are missing. Nothing was counted.")
        print(f"\n{s} test, runs: {', '.join(have)}", flush=True); built = {}
        for r, (packs, code) in have.items():
            t = time.time(); to = out / s / r; n = lay(packs, out, to); script = (frozen(code, out) if code else HERE.parents[1]) / "results/city/read.py"
            p = subprocess.run([sys.executable, str(script), "--build", str(to)], capture_output=True, text=True, env={k: v for k, v in os.environ.items() if k != "PYTHONPATH"}); bad = [l for l in p.stdout.splitlines() if "FAILED" in l]
            if p.returncode or bad: raise SystemExit(f"{s} {r}: not every bill could be built.\n" + "\n".join(bad[:5]) + p.stderr[-1500:])
            print(f"  {r}: {n} pages, {len(list(to.glob('*/build.json')))} bills built in {time.time() - t:.0f} s", flush=True); built[r] = to
        make(out / "counts", s, HERE / "keys" / s, built)
        for r in built:
            a, b = count(s, r, out / "counts"), count(s, r); ok = a == b; same &= ok; print(f"  {r}: {'the same counts as published' if ok else 'NOT the counts as published: ' + ', '.join(f'{k} {b.get(k)} -> {v}' for k, v in a.items() if b.get(k) != v)}", flush=True)
    print(f"\n{time.time() - t0:.0f} s"); sys.exit(0 if same else 1)


if __name__ == "__main__":
    if len(sys.argv) < 2: raise SystemExit(__doc__)
    sys.path[:0] = [str(HERE), str(HERE.parents[1])]; main(Path(sys.argv[1]).expanduser().resolve(), sys.argv[2:])
