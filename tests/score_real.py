"""Score of the real file against the key typed by eye. usage: score_real.py build.json [-v]     (build.json comes from research/pipeline/real/build_show.py)
For every figure the key knows: read right, accepted, and the number that matters most: accepted but wrong."""
import collections, json, re, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parents[1]))
from milaan.solve.figures import clean, value

SIZES = ("number", "length", "breadth", "depth", "quantity"); KEY = Path(__file__).parents[1] / "demo/real/school.key.txt"


def key(path=KEY):
    rows, sums, lines = [], [], []
    for l in path.read_text().splitlines():
        if l.startswith("B "):
            a, words, f = l.split("|"); _, page, item = a.split(); rows.append((page, item, words.strip(), {n: x for n, x in zip(SIZES, f.split()) if x != "-"}))
        elif l.startswith("T "):
            _, page, item, kind, x = l.split(); sums.append((page, item, kind, x))
        elif l.startswith("L "):
            lines.append(l.split()[1:])
    return rows, sums, lines


def same(a, f):
    return f is not None and f.get("text") and value(clean(a)) == value(clean(f["text"]))


def pair(K, O):
    """Rows of the key next to ours, in order."""
    n, m = len(K), len(O); S = np.zeros((n + 1, m + 1)); W = {}; s = lambda a, b: sum(bool(same(x, b["figures"].get(k))) for k, x in a.items()) - .5
    for x in range(1, n + 1):
        for y in range(1, m + 1):
            S[x, y], W[x, y] = max((S[x - 1, y - 1] + s(K[x - 1], O[y - 1]), 0), (S[x - 1, y], 1), (S[x, y - 1], 2))
    x, y, out = n, m, {}
    while x and y:
        if W[x, y] == 0: out[x - 1] = y - 1; x -= 1; y -= 1
        elif W[x, y] == 1: x -= 1
        else: y -= 1
    return out


def score(papers, verbose=False):
    rows, sums, lines = key(); book = next(p for p in papers if p["kind"] == "measurement_book"); bill = next(p for p in papers if p["kind"] == "running_bill"); T = collections.defaultdict(collections.Counter)

    def count(group, where, want, f):
        c = T[group]; c["figures"] += 1
        if f is None or not f.get("text"):
            c["not seen"] += 1; verbose and print("  not seen  ", where, want); return
        ok = bool(same(want, f)); acc = f["state"] == "accept"; c["read right"] += ok; c["accepted"] += acc; c["ACCEPTED WRONG"] += acc and not ok; c["wrong, but asked"] += not acc and not ok
        if not ok or verbose and not acc:
            print("  " + ("ACCEPTED WRONG" if acc and not ok else "wrong, asked" if not ok else "right, asked"), where, "ink", want, "we", f["text"], f.get("blocker") or "")
    for item in dict.fromkeys(i for _, i, *_ in rows):
        K = [r for r in rows if r[1] == item]; O = [r for r in book["rows"] if r["item_no"] == item and r["kind"] == "measurement"]; at = pair([r[3] for r in K], O); T["rows"]["written"] += len(K); T["rows"]["found"] += len(at); T["rows"]["made up"] += len(O) - len(at)
        for n, (page, _, words, F) in enumerate(K):
            for k, x in F.items():
                if k == "number" and x == "1" and (n not in at or k not in O[at[n]]["figures"]):
                    T["rows"]["a lone 1 left out"] += 1; continue                                      # it changes nothing
                count("book rows", f"page {page} item {item} {words or 'same place'} {k}", x, O[at[n]]["figures"].get(k) if n in at else None)
    for page, item, kind, x in sums:
        r = next((r for r in book["rows"] if r["item_no"] == item and (r["kind"] == f"book_{kind}" or r.get("basis") == kind and r["kind"] in ("total", "part_total"))), None); count("book totals" if kind not in ("rate", "amount") else f"book {kind}s", f"page {page} item {item} {kind}", x, next(iter(r["figures"].values())) if r else None)
    for item, q, rate, amount in lines:
        r = next((r for r in bill["rows"] if r["item_no"] == item and r["kind"] == "bill_line"), None)
        for k, x in (("qty_this_bill", q), ("rate", rate), ("amount", amount)):
            count("bill", f"bill item {item} {k}", x, r["figures"].get(k) if r else None)
    return T


if __name__ == "__main__":
    T = score(json.load(open(sys.argv[1]))["papers"], "-v" in sys.argv); all_ = sum((c for g, c in T.items() if g != "rows"), collections.Counter())
    for g, c in [*T.items(), ("everything", all_)]:
        print(f"{g:12s}", dict(c))
    if out := next((a[4:] for a in sys.argv if a.startswith("out=")), None):
        Path(out).write_text(json.dumps({g: dict(c) for g, c in [*T.items(), ("everything", all_)]}, indent=1))
