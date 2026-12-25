"""Picks the pages that get a key typed by eye, by lot, and shows the picture only.
usage: pages.py RUN out_folder            thumbnails of up to six bill pages and six book pages of every job, in an order drawn by lot: look.txt, look_<k>.jpg
       pages.py RUN out_folder 12,31,...  the chosen ones large, one file each, for typing: <number>.jpg
CITY=folder of the papers (default ~/work/city). Pages the reader failed on are in the draw like all others: the list comes from the straightened pictures, not from the readings.
Rule for choosing: of every job and kind the first page in the drawn order that has at least three rows with figures. Nothing Milaan read is opened, only page pictures."""
import collections, hashlib, os, random, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import cv2, numpy as np

if __name__ == "__main__":
    run, out = Path(sys.argv[1]).expanduser(), Path(sys.argv[2]).expanduser(); out.mkdir(parents=True, exist_ok=True); L = []
    city = Path(os.environ.get("CITY", "~/work/city")).expanduser()
    for j in sorted(d.name for d in run.iterdir() if (d / "pages").is_dir()):
        G = collections.defaultdict(list); N = {hashlib.sha1(f.name.encode()).hexdigest()[:8]: f.name for f in (city / j).iterdir()}
        for f in (run / j / "pages").glob("*.jpg"):
            if f.stem.endswith("-original"): continue
            h, _, n = f.stem.removeprefix(j + "-").split("-"); G[N[h].split("__")[0]].append((N[h], int(n), str(f), f.name))
        for kind in ("bill", "book"):
            P = sorted(G[kind]); random.Random(f"2612 {j} {kind}").shuffle(P); L += [(j, kind, *p) for p in P[:6]]
    if len(sys.argv) > 3:
        for n in map(int, sys.argv[3].split(",")):
            im = cv2.imread(L[n][4]); k = min(1., 2300 / max(im.shape[:2])); cv2.imwrite(str(out / f"{n}.jpg"), cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA), [1, 88]); print(n, *L[n][:4], L[n][5], sep=" | ")
        sys.exit()

    def thumb(a):
        n, x = a; im = cv2.imread(x[4]); k = 300 / max(im.shape[:2]); im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); c = np.full((304, 304, 3), 255, np.uint8); c[2:2 + im.shape[0], 2:2 + im.shape[1]] = im
        for t, col in ((6, (255, 255, 255)), (2, (0, 0, 220) if x[1] == "bill" else (200, 80, 0))): cv2.putText(c, str(n), (6, 26), 0, .85, col, t)
        return c
    with ThreadPoolExecutor(8) as ex: T = list(ex.map(thumb, enumerate(L)))
    for k in range(0, len(T), 48):
        t = T[k:k + 48]; t += [np.full_like(T[0], 255)] * (48 - len(t)); cv2.imwrite(str(out / f"look_{k // 48}.jpg"), np.vstack([np.hstack(t[i:i + 8]) for i in range(0, 48, 8)]), [1, 85])
    (out / "look.txt").write_text("\n".join(f"{n} | {j} | {kind} | {f} | page {p}" for n, (j, kind, f, p, *_) in enumerate(L))); print(len(L), "pages of", len({x[0] for x in L}), "jobs")
