"""The blind tests on city bills once more, from Patram's saved readings to the counted figures: no graphics card and no download.
usage: rebuild.py OUT [first] [second] [third] [loose] [run ...] [keep] [part=2/12]      nothing named: every set and every run whose readings are here. keep: the unpacked readings and the built bills stay (about 2 GB), otherwise only the counts
Several computers share the work: each one builds its part (part=2/12 is every twelfth bill, beginning with the second) and counts nothing. Put their OUT folders into one and name it in MILAAN_BUILT: then the bills are taken from there, and only counted. .github/workflows/reproduce.yml does it that way.
Exit code: 0 the counts are the published ones, 3 every bill was counted and some counts are others, 1 something failed and nothing may be used.
What happens: the readings (saved/*.tar.xz) are unpacked after their hashes were checked; every bill is built from them, that is proved, laid beside its other papers and checked; the result is compared with the keys typed by eye (keys/).
A blind run is built with the code as it was frozen before the test (code/*.tar.xz, every file checked against the list of hashes made at the freeze), all others with the code of this folder. The counts go to OUT/counts.
The frozen code had a fault: a sum that ran over a set of texts could end in another last digit in another process and so decide a tie between two lines differently. It is left as it was. Every bill is therefore built with PYTHONHASHSEED=0; set that variable to try another order. Today's code gives the same bill for every order (tests/results/test_same_every_time.py).
In the saved readings every word that could name a person, a firm or a street has been replaced by other letters (mask.py). The figures are as Patram wrote them.
What is not in the repository: the pages themselves. They are public. `draw.py get FOLDER` fetches them, and `read.py FOLDER OUT` reads them anew with a graphics card."""
from __future__ import annotations
import hashlib, json, os, shutil, subprocess, sys, tarfile, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
HERE = Path(__file__).resolve().parent
# set -> run -> (readings, frozen code or nothing). Two readings: the second reader's looks are laid beside the first one's, page by page
RUNS = {"first": {"blind": (["first.blind"], "first"), "now": (["first.now"], ""), "published": (["first.published"], ""), "both": (["first.published", "first.now"], "")},
        "second": {"blind": (["second.blind"], "second"), "now": (["second.blind"], "")},
        "third": {"published": (["third.published"], "third"), "tuned": (["third.tuned"], "third"), "both": (["third.published", "third.tuned"], "third"),
                  "published_now": (["third.published"], ""), "now": (["third.tuned"], ""), "both_now": (["third.published", "third.tuned"], "")},
        "loose": {"now": (["loose"], "")}}
FROZEN = {"first": "frozen.txt", "second": "frozen2.txt", "third": "frozen3.txt"}
OTHER = 3                                                     # the exit code when every bill was built and counted, and the counts are not the published ones. Every failure ends with 1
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


def one(a: tuple[Path, Path, str]) -> tuple[float, str]:
    """One bill in a process of its own, with the code its run belongs to."""
    script, to, job = a; t = time.time(); p = subprocess.run([sys.executable, str(script), "--build", str(to), job], capture_output=True, text=True, env={k: v for k, v in os.environ.items() if k != "PYTHONPATH"} | {"OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1", "PYTHONHASHSEED": os.environ.get("PYTHONHASHSEED", "0")})
    return time.time() - t, "" if p.returncode == 0 and "FAILED" not in p.stdout and (to / job / "build.json").exists() else f"{to.parent.name} {to.name} {job}: {p.stdout[-300:]} {p.stderr[-600:]}"


def main(out: Path, names: list[str]) -> None:
    keep = "keep" in names; part = next((n[5:] for n in names if n.startswith("part=")), ""); names = [n for n in names if n != "keep" and not n.startswith("part=")]; ready = os.environ.get("MILAAN_BUILT"); i, share = map(int, part.split("/")) if part else (1, 1)
    if not 1 <= i <= share: raise SystemExit(f"part={part}: the first number is one of 1 to {share}")
    from table import COUNTS, count, make
    sets = [s for s in RUNS if s in names] or list(RUNS); only = [n for n in names if n not in RUNS]; t0 = time.time(); same = True; plan: dict[str, dict[str, Path]] = {}; J: list[tuple[int, Path, Path, str]] = []
    for s in sets:
        runs = {r: v for r, v in RUNS[s].items() if not only or r in only}; have = {r: v for r, v in runs.items() if all((HERE / f"saved/{n}.tar.xz").exists() for n in v[0])}
        if not have and s not in names: print(f"{s}: no saved readings here, left out", flush=True); continue
        if have != runs and (only or s in names): raise SystemExit(f"{s}: the readings of {sorted(set(runs) - set(have))} are missing. Nothing was counted.")
        for r, (packs, code) in have.items():
            to = out / s / r; n = lay(packs, out, to); script = (frozen(code, out) if code else HERE.parents[1]) / "results/city/read.py"; plan.setdefault(s, {})[r] = to; J += [(len(list(d.glob("page.*.json"))), script, to, d.name) for d in to.iterdir() if d.is_dir()]; print(f"{s} test, {r}: {n} pages", flush=True)
    J.sort(key=lambda j: (-j[0], str(j[2]), j[3])); J = J[i - 1::share]; bad: list[str] = []; took = 0.; n = os.cpu_count() or 2; at_once = n if n <= 4 else n - 1      # the same order on every computer, so the parts fit together
    if ready and not part:
        for _, _, to, job in J:
            if (b := Path(ready).expanduser() / to.relative_to(out) / job / "build.json").exists(): shutil.copy(b, to / job / "build.json")
            else: bad.append(f"{b} is missing")
        print(f"\n{len(J) - len(bad)} of {len(J)} bills taken from {ready}", flush=True); J = []
    else: print(f"\n{len(J)} bills to build, {at_once} at a time, the large ones first", flush=True)
    with ThreadPoolExecutor(at_once) as ex:
        for n, f in enumerate(as_completed([ex.submit(one, j[1:]) for j in J]), 1):
            sec, say = f.result(); took += sec; bad += [say] if say else []
            if n % 25 == 0 or n == len(J): print(f"  {n} of {len(J)} built after {time.time() - t0:.0f} s", flush=True)
    if bad: raise SystemExit("Not every bill could be built, so nothing was counted.\n" + "\n".join(bad[:5]))
    if part: print(f"part {part} is built, {time.time() - t0:.0f} s, {took:.0f} s of one processor"); return
    for s, built in plan.items():
        make(out / "counts", s, HERE / "keys" / s, built)
        for r in built:
            a, b = count(s, r, out / "counts"), count(s, r); ok = a == b; same &= ok; print(f"  {s} {r}: {'the same counts as published' if ok else 'NOT the counts as published: ' + ', '.join(f'{k} {b.get(k)} -> {v}' for k, v in a.items() if b.get(k) != v)}", flush=True)
    for d in () if keep else (out / "saved", out / "code", *(out / s for s in plan)): shutil.rmtree(d, ignore_errors=True)
    print(f"\n{time.time() - t0:.0f} s, {took:.0f} s of one processor"); sys.exit(0 if same else OTHER)


if __name__ == "__main__":
    if len(sys.argv) < 2: raise SystemExit(__doc__)
    sys.path[:0] = [str(HERE), str(HERE.parents[1])]; main(Path(sys.argv[1]).expanduser().resolve(), sys.argv[2:])
