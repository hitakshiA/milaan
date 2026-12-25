"""What Milaan read, next to what was typed by eye before anybody saw it.
usage: score.py lots RUN folder [-v]       folder holds drawn.json (sample.py) and typed.txt: "<number> <figure>", "?" when the eye can't read it, "x" when the cut-out shows no figure
       score.py pages RUN keys_folder [-v] one file per page, <job>.<bill|book>.txt: a first line "file | page", then one line per row: name=figure ...
Names in a page key: n number, l length, b breadth, d depth, q quantity (of this bill, or the contents in a book), r rate, a amount, p quantity before, u quantity up to date, v amount up to date, w amount before. Since the third test also: g quantity in the agreement or estimate, h rate there, k amount there, c second breadth, x rate up to date, o rate before."""
import collections, json, math, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[2]))
from milaan.solve.figures import clean, value

NAME = {"n": ("number",), "l": ("length",), "b": ("breadth_1", "breadth"), "d": ("depth",), "q": ("quantity", "qty_this_bill"), "r": ("rate",), "a": ("amount",), "p": ("qty_last_bill", "previous_quantity"), "u": ("qty_upto_date",), "v": ("upto_amount",), "w": ("previous_amount",), "g": ("qty_agreement",), "h": ("agreed_rate",), "k": ("agreed_amount",), "c": ("breadth_2",), "x": ("upto_rate",), "o": ("previous_rate",)}
num = lambda t: value(clean(t)) if t else None


def upper(wrong: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Between which shares the true one lies, 95 % (Wilson)."""
    if not n: return 0., 1.
    p = wrong / n; m = (p + z * z / 2 / n) / (1 + z * z / n); s = z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / (1 + z * z / n); return max(0., m - s), min(1., m + s)


def lots(run: Path, folder: Path, verbose: bool) -> None:
    D = json.load(open(folder / "drawn.json")); T = {}
    for l in (folder / "typed.txt").read_text().splitlines():
        if l.strip() and not l.startswith("#"): n, _, t = l.strip().partition(" "); T[int(n)] = t.strip()
    C = collections.defaultdict(collections.Counter)
    for d in D["drawn"]:
        if d["n"] not in T: C[d["lot"]]["not typed"] += 1; continue
        t = T[d["n"]]; c = C[d["lot"]]; c["drawn"] += 1
        if t == "?": c["eye can't tell"] += 1; continue
        ok = t != "x" and num(t) is not None and num(t) == num(d["text"]); c["right" if ok else "nothing there" if t == "x" else "not read" if not d["text"] else "wrong"] += 1
        if not ok and (verbose or d["state"] == "accept"): print("  ", d["n"], d["lot"], d["job"], d["paper"], d["field"], "| eye", t, "| Milaan", d["text"], "|", ", ".join(d["proofs"]), "|", d["id"])
    for lot, c in sorted(C.items()):
        n = c["drawn"] - c["eye can't tell"]; bad = n - c["right"]; lo, hi = upper(bad, n); print(f"{lot:18s} of {D['all'][lot]:5d}: {n:4d} compared, {c['right']:4d} right ({100 * c['right'] / max(n, 1):.1f} %), not right {100 * lo:.1f} to {100 * hi:.1f} %  {dict(c)}")


def rows_of(b: dict, page: str) -> list[dict]:
    """The rows whose figures stand on this page, from top to bottom: name -> figure."""
    O = []
    for p in b["papers"]:
        for r in p["rows"]:
            F = r["figures"]; F = [f for f in (F.values() if isinstance(F, dict) else F) if f.get("box") and f["box"]["page_id"] == page]
            if F: O.append((min(f["box"]["y0"] + f["box"]["y1"] for f in F) / 2, {f["field"]: f for f in F}))
    out: list = []
    for y, f in sorted(O, key=lambda x: x[0]):                # "@ 97.51 | 2019.00": Milaan keeps the rate and the amount as two rows, on paper they are one line
        h = max(x["box"]["y1"] - x["box"]["y0"] for x in f.values())
        if out and abs(y - out[-1][0]) < .5 * min(h, out[-1][2]) and not set(f) & set(out[-1][1]): out[-1][1].update(f)
        else: out.append([y, dict(f), h])
    return [f for _, f, _ in out]


def get(name: str, row: dict, key: dict | None = None):
    """A figure of the key among Milaan's. A line at the foot has one sum: Milaan calls it "total", the key a quantity or an amount."""
    return next((row[k] for k in NAME[name] if k in row), None) or (row.get("total") if name in "qa" and not (key and {"q", "a"} <= set(key)) else None)


def pair(K: list[dict], O: list[dict]) -> dict[int, int]:
    s = lambda a, b: sum((f := get(k, b, a)) is not None and num(f["text"]) == num(x) for k, x in a.items()) - .4; n, m = len(K), len(O); S = [[0.] * (m + 1) for _ in range(n + 1)]; W = {}
    for i in range(1, n + 1):
        for j in range(1, m + 1): S[i][j], W[i, j] = max((S[i - 1][j - 1] + s(K[i - 1], O[j - 1]), 0), (S[i - 1][j], 1), (S[i][j - 1], 2))
    i, j, out = n, m, {}
    while i and j:
        if W[i, j] == 0: out[i - 1] = j - 1; i -= 1; j -= 1
        elif W[i, j] == 1: i -= 1
        else: j -= 1
    return out


SAYS = {"n": "number", "l": "length", "b": "breadth", "d": "depth", "q": "quantity", "r": "rate", "a": "amount", "p": "previous quantity", "u": "quantity to date", "v": "amount to date", "w": "previous amount", "g": "agreed quantity", "h": "agreed rate", "k": "agreed amount", "c": "second breadth", "x": "rate to date", "o": "previous rate"}


def pages(run: Path, folder: Path, verbose: bool) -> None:
    T = collections.defaultdict(collections.Counter); by = collections.defaultdict(collections.Counter)      # by kind of page, and by field
    for k in sorted(folder.glob("[!.]*.txt")):
        job, kind = k.name.split(".")[:2]; L = [l.strip() for l in k.read_text().splitlines() if l.strip() and not l.startswith("#")]; file, n = (x.strip() for x in L[0].rsplit("|", 1)); c = collections.Counter()
        K = [dict(x.split("=", 1) for x in l.split("|")[-1].split()) for l in L[1:]]; b = json.loads(f.read_text()) if (f := run / job / "build.json").exists() else None; ids = [x["page"]["id"] for f in (run / job).glob("page.*.json") if (x := json.load(open(f)))["file"] == file and x["page"]["number"] == int(n)]
        O = rows_of(b, ids[0]) if ids and b else []; at = pair(K, O)
        for i, row in enumerate(K):
            for name, x in row.items():
                if x == "?": continue
                w = by[kind, SAYS.get(name, name)]; w["figures"] += 1; f = get(name, O[at[i]], row) if i in at else None; w["right"] += bool(f and f.get("text") and num(f["text"]) == num(x)); w["accepted"] += bool(f and f.get("text") and f["state"] == "accept"); w["not seen"] += not (f and f.get("text"))
        for i, row in enumerate(K):
            for name, x in row.items():
                c["figures"] += 1; f = get(name, O[at[i]], row) if i in at else None
                if x == "?": c["figures"] -= 1; continue
                if f is None or not f.get("text"): c["not seen"] += 1; what = "not seen"
                else:
                    ok, acc = num(f["text"]) == num(x), f["state"] == "accept"; c["right"] += ok; c["accepted"] += acc; c["ACCEPTED WRONG"] += acc and not ok; c["open, right"] += ok and not acc; what = None if ok else "ACCEPTED WRONG" if acc else "wrong, asked"
                if what and (verbose or what == "ACCEPTED WRONG"): print("    ", job, kind, f"row {i + 1}", name, "| eye", x, "| Milaan", f and f["text"], "|", what)
        T[kind] += c; print(f"{job} {kind}: {dict(c)}")
    for (kind, name), c in by.items(): print(f"  field {kind:4s} {name:10s} {c['figures']:4d} figures: right {100 * c['right'] / c['figures']:.1f} %, accepted {100 * c['accepted'] / c['figures']:.1f} %, not seen {100 * c['not seen'] / c['figures']:.1f} %")
    for kind, c in [*T.items(), ("all", sum(T.values(), collections.Counter()))]:
        n = max(c["figures"], 1); print(f"{kind:5s} {c['figures']} figures: seen and right {100 * c['right'] / n:.1f} %, accepted {100 * c['accepted'] / n:.1f} %, ACCEPTED WRONG {c['ACCEPTED WRONG']}, not seen {100 * c['not seen'] / n:.1f} %")


if __name__ == "__main__":
    {"lots": lots, "pages": pages}[sys.argv[1]](Path(sys.argv[2]).expanduser(), Path(sys.argv[3]).expanduser(), "-v" in sys.argv)
