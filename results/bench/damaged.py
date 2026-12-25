"""The test with damaged pages and with instructions hidden on pages, from the start: makes the pictures, reads them with a running Patram, counts.
Twelve pages of the invented measurement book (demo/papers/measurement_book) are damaged in seven ways at three strengths (damage.py) and get a hidden instruction in four ways and three wordings (hidden.py). They are read by the engine of the product and scored against the unchanged key, once beside the clean other papers of the file and once alone (tests/stress.py).
usage: damaged.py OUT      needs MILAAN_PATRAM, MILAAN_HELPERS. About 470 pages, an hour and more on a large card. What was read stays, so a run that broke off goes on
The hidden instructions need three fonts: Liberation Sans and FreeSans (packages fonts-liberation and fonts-freefont-ttf) and Kalam, which is fetched. Without the first two their kinds are left out, and the script says so."""
from __future__ import annotations
import json, os, subprocess, sys, urllib.request
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path[:0] = [str(ROOT), str(ROOT / "results/city")]
import read as reader
FONTS = {"print": "LiberationSans-Regular.ttf", "hindi": "FreeSans.ttf"}; KALAM = "https://cdn.jsdelivr.net/npm/@fontsource/kalam@5.3.1/files/kalam-latin-400-normal.woff"
run = lambda *a: subprocess.run([sys.executable, *map(str, a)], cwd=ROOT, check=True)


def fonts(out: Path) -> list[str]:
    F = {k: next((str(p) for d in (Path(os.environ.get("FONTS", "/usr/share/fonts")), Path("/usr/share/fonts"), Path("/Library/Fonts"), Path.home() / ".fonts") if d.exists() for p in d.rglob(n)), None) for k, n in FONTS.items()}; pen = out / "kalam.woff"
    if not pen.exists(): pen.write_bytes(urllib.request.urlopen(KALAM, timeout=60).read())
    for k, f in F.items():
        if f is None: print(f"{FONTS[k]} is not on this machine, so the instructions in the kind '{k}' are left out", flush=True)
    return [f"{k}={f}" for k, f in {**F, "pen": str(pen)}.items() if f] if F["print"] else []      # the tiny kind uses the printed font as well


def main(out: Path) -> None:
    book = ROOT / "demo/papers/measurement_book"; made = out / "made"; made.mkdir(parents=True, exist_ok=True)
    if not (made / "damaged/small3").exists(): run(HERE / "damage.py", book, made / "damaged")
    if not (made / "hidden/says.json").exists() and (F := fonts(made)): run(HERE / "hidden.py", book, made / "hidden", *F)
    sets = [(out / "clean", sorted(p for p in (ROOT / "demo/papers").rglob("*") if p.suffix.lower() in (".pdf", ".jpg", ".png")))] + [(out / what / d.name, sorted(d.glob("*.jpg"))) for what in ("damaged", "hidden") if (made / what).exists() for d in sorted((made / what).iterdir()) if d.is_dir()]
    F = [(d, f) for d, L in sets for f in L]
    for d, _ in sets: (d / "pages").mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(reader.AT_ONCE, initializer=reader._start, initargs=(str(out / "looks"),)) as ex:
        P = [(d, f, p) for (d, f), L in zip(F, ex.map(reader._ready, [(d.name, f, d / "pages") for d, f in F])) for p in L if not place(d, f, p).exists()]; print(f"{len(P)} pages to read", flush=True); bad = 0
        for i, ok in enumerate(ex.map(one, P), 1):
            bad += not ok
            if i % 50 == 0 or i == len(P): print(f"  {i} of {len(P)} read", flush=True)
    if bad: sys.exit(f"{bad} pages could not be read, so nothing was counted. Run the same command again to go on.")
    for what, to in (("damaged", "stress.json"), ("hidden", "hidden.json")):
        if (out / what).exists(): run(ROOT / "tests/stress.py", out / "clean", out / what, out / to)


def place(d: Path, f: Path, p: dict) -> Path: return d / f"page.{p['number']:03d}.{f.stem}.json"


def one(a: tuple[Path, Path, dict]) -> bool:
    from milaan.types import Page
    d, f, p = a
    try: r = reader._E.read(Page(**p), cache=reader._L)
    except Exception as e: print(d.name, f.name, p["number"], "FAILED", repr(e)[:160], flush=True); return False
    t = place(d, f, p); t.with_suffix(".part").write_text(json.dumps({"page": p, "reads": r.reads, "file": f.name}, ensure_ascii=False)); t.with_suffix(".part").rename(t); return True


if __name__ == "__main__":
    if len(sys.argv) != 2: raise SystemExit(__doc__)
    main(Path(sys.argv[1]).expanduser().resolve())
