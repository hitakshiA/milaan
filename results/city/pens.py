"""Adds the look at the checker's pen (milaan/reader/pens.py) to pages that were read before that step was there. Every other reading stays as it is.
usage: python results/city/pens.py OUT [job ...]      needs MILAAN_PATRAM; afterwards: python results/city/read.py --build OUT"""
import json, os, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
_P = None


def _start() -> None:
    global _P
    import cv2; cv2.setNumThreads(1)
    from milaan.patram_engine import PatramEngine
    _P = PatramEngine().patram


def one(f: Path) -> tuple[str, int, int]:
    import cv2
    from milaan.reader.page import BOX, _size
    from milaan.reader.look import CELL, Job
    from milaan.reader.pens import beside, said
    x = json.loads(f.read_text()); R = [r for r in x["reads"] if r["kind"] != "pen"]; T = [r["box"] for r in R if r["kind"] == "typed" and r["lean"] < -1.5]
    if not T:
        return str(f), 0, 0
    im = cv2.imread(str(next((f.parent / "pages").glob(x["page"]["id"] + ".jpg")))); h, w = im.shape[:2]; L = beside(im, [(b["x0"] * w, b["y0"] * h, b["x1"] * w, b["y1"] * h) for b in T])[:90]; n = 0
    for (b, _), l in zip(L, _P.many([Job(_size(a, BOX), CELL, 24) for _, a in L]) if L else []):
        R.append({"by": "patram", "kind": "pen", "box": {"page_id": x["page"]["id"], "x0": b[0] / w, "y0": b[1] / h, "x1": b[2] / w, "y1": b[3] / h}, "text": l.text, "candidates": [{"text": t, "p": p} for t, p in l.alts], "sure": round(l.sure, 4), "finish": l.finish}); n += bool(said(l.text))
    x["reads"] = R; t = f.with_suffix(".new"); t.write_text(json.dumps(x)); t.rename(f); return str(f), len(L), n


if __name__ == "__main__":
    out = Path(sys.argv[1]); F = [f for j in (sys.argv[2:] or sorted(p.name for p in out.iterdir() if p.is_dir())) for f in sorted((out / j).glob("page.*.json"))]; t = time.time(); a = b = c = 0
    with ProcessPoolExecutor(max(1, (os.cpu_count() or 2)), initializer=_start) as ex:
        for f, n, k in ex.map(one, F, chunksize=4):
            a += bool(n); b += n; c += k
            if k: print(f.split("/", len(out.parts))[-1], n, "pieces,", k, "figures in pen", flush=True)
    print(f"{len(F)} pages, {a} with coloured pieces near typed figures, {b} pieces looked at, {c} are figures; {time.time() - t:.0f} s")
