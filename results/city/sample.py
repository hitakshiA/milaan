"""Draws figures by lot from finished jobs and shows only their ink, so they can be typed by eye before anybody sees what was read.
usage: sample.py RUN out_folder [n]      writes sheet_<k>.jpg (numbered cut-outs), and drawn.json: which figure each number is. Do not open drawn.json before the sheets are typed.
Four lots of the same size: accepted or not, written by hand or printed. A figure without a place on the page is not drawn; how many those are is counted."""
import collections, json, random, sys
from pathlib import Path
import cv2, numpy as np

ACROSS, DOWN, W, H = 8, 13, 300, 112
SKIP = {"item_no", "description", "unit"}


def figures(run: Path, jobs: list[str]):
    for j in jobs:
        b = json.load(open(run / j / "build.json"))
        for p in b["papers"]:
            for r in p["rows"]:
                F = r["figures"]
                for f in (F.values() if isinstance(F, dict) else F):
                    if f["field"] not in SKIP:
                        yield j, p["kind"], f


def cut(im: np.ndarray, b: dict, n: int) -> np.ndarray:
    h, w = im.shape[:2]; x0, x1, y0, y1 = b["x0"] * w, b["x1"] * w, b["y0"] * h, b["y1"] * h; gx, gy = max(.012 * w, .12 * (x1 - x0)), .35 * (y1 - y0); q = im[max(0, int(y0 - gy)):int(y1 + gy) + 1, max(0, int(x0 - gx)):int(x1 + gx) + 1].copy()
    k = min((W - 48) / q.shape[1], (H - 8) / q.shape[0], 3.); q = cv2.resize(q, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC); c = np.full((H, W, 3), 255, np.uint8); c[4:4 + q.shape[0], 46:46 + q.shape[1]] = q
    cv2.putText(c, f"{n}", (2, 24), cv2.FONT_HERSHEY_SIMPLEX, .62, (0, 0, 210), 2, cv2.LINE_AA); cv2.rectangle(c, (0, 0), (W - 1, H - 1), (215, 215, 215), 1); return c


if __name__ == "__main__":
    run, out = Path(sys.argv[1]).expanduser(), Path(sys.argv[2]).expanduser(); each = int(sys.argv[3]) if len(sys.argv) > 3 else 156; out.mkdir(parents=True, exist_ok=True)
    jobs = sorted(d.name for d in run.iterdir() if (d / "build.json").exists()); page = {}
    for j in jobs:
        for f in (run / j).glob("page.*.json"):
            p = json.load(open(f))["page"]; page[p["id"]] = p["image_url"]
    lots, no_place = collections.defaultdict(list), collections.Counter()
    for j, kind, f in figures(run, jobs):
        lot = ("accepted" if f["state"] == "accept" else "open") + (" by hand" if kind == "measurement_book" else " printed")
        if f.get("box") and f["box"]["page_id"] in page: lots[lot].append((j, kind, f))
        else: no_place[lot] += 1
    R = random.Random(2612); D = [(lot, *x) for lot in sorted(lots) for x in R.sample(sorted(lots[lot], key=lambda x: x[2]["id"]), min(each, len(lots[lot])))]; R.shuffle(D); C, keep = [], {}
    for n, (lot, j, kind, f) in enumerate(D, 1):
        u = page[f["box"]["page_id"]]
        if u not in keep: keep = {u: cv2.imread(u)} if len(keep) > 40 else keep | {u: cv2.imread(u)}
        C.append(cut(keep[u], f["box"], n))
    per = ACROSS * DOWN
    for k in range(0, len(C), per):
        t = C[k:k + per]; t += [np.full_like(C[0], 255)] * (per - len(t)); cv2.imwrite(str(out / f"sheet_{k // per + 1}.jpg"), np.vstack([np.hstack(t[i:i + ACROSS]) for i in range(0, per, ACROSS)]), [1, 88])
    json.dump({"all": {k: len(v) for k, v in lots.items()}, "no place": dict(no_place), "drawn": [{"n": n, "lot": lot, "job": j, "paper": kind, "id": f["id"], "field": f["field"], "text": f["text"], "state": f["state"], "proofs": [p["kind"] for p in f["proofs"]]} for n, (lot, j, kind, f) in enumerate(D, 1)]}, open(out / "drawn.json", "w"), indent=1)
    print(len(C), "figures drawn on", -(-len(C) // per), "sheets; to draw from:", {k: len(v) for k, v in lots.items()}, "without a place:", dict(no_place))
