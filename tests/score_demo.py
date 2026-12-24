"""Compare what the engine makes of the demo papers with the answer key. usage: score_demo.py folder_of_reads [-v]
Counts, for every figure in the key: read right, accepted, and the number that matters most: accepted but wrong."""
import collections, glob, json, os, re, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parents[1])); ROOT = Path(__file__).parents[1]
from milaan.build import assemble
from milaan.build.prove import day
from milaan.build.view import norm
from milaan.engine import PageReads
from milaan.solve.figures import clean, value
from milaan.types import Page


def projects():
    """The demo files with their answer keys: the town file, the transporter's file, and the village file in Marathi."""
    v = ROOT / "demo/key/village.json"; return json.load(open(ROOT / "demo/perfect.json"))["projects"] + ([json.load(open(v))["project"]] if v.exists() else [])


def load_manifest():
    """(file, page of the PDF) -> id of the page in the key."""
    M = {(e["file"].split("/")[-1], e["pdf_page"] or 1): e["page_id"] for e in json.load(open(ROOT / "demo/papers/manifest.json"))["pages"]}; v = ROOT / "demo/key/village_pages.json"
    return M | ({(p["file"].split("/")[-1], 1): i for i, p in json.load(open(v)).items()} if v.exists() else {})


def load(folder):
    M = load_manifest(); out = {}
    for f in sorted(glob.glob(f"{folder}/*.json")):
        d = json.load(open(f))
        if "reads" not in d:
            continue
        k = (os.path.basename(d["file"]).split("__")[-1], d["page"]["number"])      # "blur1__mb_p41.jpg" is a damaged copy of mb_p41.jpg
        if k in M:
            out[M[k]] = (Page(**d["page"]), PageReads(page_id=d["page"]["id"], release="test", reads=d["reads"]))
    return out


def same(a, b, name):
    x, y = value(clean(a)), value(clean(b)); d, e = day(a), day(b)
    return d == e if d or e else x == y if x is not None and y is not None and not re.search(r"[A-Za-z]{2}", a + b) else norm(a) == norm(b)


def match(q, P, back, T=None):
    """Our figures next to the key's: (paper of the key, id in the key, name, text in the key, our figure or None)."""
    T = collections.Counter() if T is None else T; G = collections.defaultdict(list)          # our rows, page by page
    for p in P:
        for r in p.rows:
            G[back[r.page_id]].append(r)
    for p in q["papers"]:
        mine = next((o for o in P if back[o.page_ids[0]] in p["page_ids"]), None)
        for n, f in p["fields"].items():
            yield p, p["id"], n, f["text"], mine.fields.get(n) if mine else None
        for i in p["page_ids"]:
            K = [r for r in p["rows"] if r["page_id"] == i and r["figures"]]; O = [r for r in G.get(i, []) if r.figures or r.kind == "struck_out"]

            def s(a, b):
                m = sum(n in b.figures and b.figures[n].text is not None and same(f["text"], b.figures[n].text, n) for n, f in a["figures"].items()); return m + (.6 if norm(a["description"])[:12] == norm(b.description)[:12] else 0) - .01
            n, m = len(K), len(O); S = np.zeros((n + 1, m + 1)); W = {}
            for x in range(1, n + 1):
                for y in range(1, m + 1):
                    S[x, y], W[x, y] = max((S[x - 1, y - 1] + s(K[x - 1], O[y - 1]), 0), (S[x - 1, y], 1), (S[x, y - 1], 2))
            x, y, pair = n, m, {}
            while x and y:
                if W[x, y] == 0: pair[x - 1] = O[y - 1]; x -= 1; y -= 1
                elif W[x, y] == 1: x -= 1
                else: y -= 1
            for x, r in enumerate(K):
                if r["description"].startswith("Struck out"):
                    T["struck out rows"] += 1; T["struck out rows seen"] += any(o.kind == "struck_out" and norm(r["description"])[9:24] in norm(o.description) for o in O); continue
                o = pair.get(x)
                for n, f in r["figures"].items():
                    yield p, r["id"], n, f["text"], o.figures.get(n) if o else None
            T["rows we made up"] += sum(o.kind not in ("struck_out", "note") and id(o) not in {id(v) for v in pair.values()} for o in O)


def main(folder, verbose=False):
    got = load(folder); back = {p.id: k for k, (p, _) in got.items()}; T = collections.Counter(); by = collections.defaultdict(collections.Counter); alln = []
    for q in projects():
        if not any(i in got for p in q["papers"] for i in p["page_ids"]):
            continue
        T, by = collections.Counter(), collections.defaultdict(collections.Counter); print("==", q["id"])
        ids = [i for p in q["papers"] for i in p["page_ids"] if i in got]; P = assemble(q["id"], q["pack"], [got[i][0] for i in ids], [got[i][1] for i in ids], []); alln.append(P); kinds = {i: p["kind"] for p in q["papers"] for i in p["page_ids"]}
        for p in P:
            w = {kinds[back[i]] for i in p.page_ids}; T["papers"] += 1; T["papers of the right kind"] += w == {p.kind.value}
            print(f"  {p.kind.value:17s} {p.title[:34]:34s} {str(p.number):22s} {str(p.date):11s} {str(p.party)[:26]:26s} pages {[back[i] for i in p.page_ids]}" + ("" if w == {p.kind.value} else f"   WRONG KIND, is {w}"))
        for p, rid, n, t, f in match(q, P, back, T):
            c = by[p["kind"], n]; c["all"] += 1
            if f is None or f.text is None:
                c["not seen"] += 1; verbose and print("    not seen", rid, n, t); continue
            ok = same(t, f.text, n); c["right"] += ok; acc = f.state.value == "accept"; c["accepted"] += acc; c["ACCEPTED WRONG"] += acc and not ok
            if not ok:
                print("    wrong" + (" AND ACCEPTED" if acc else ""), rid, n, "key", t, "got", f.text, [(c.text, c.p) for c in f.candidates[:3]], [x.text for x in f.proofs], f.blocker)
            elif verbose and not acc:
                print("    open", rid, n, t, f.blocker, [(c.text, c.p) for c in f.candidates[:2]])
        A = sum(by.values(), collections.Counter()); print(dict(T)); print({k: A[k] for k in ("all", "right", "accepted", "ACCEPTED WRONG", "not seen")})
        for k, c in by.items():
            if c["right"] < c["all"] or c["accepted"] < c["all"]:
                print("  ", *k, dict(c))
    return alln


if __name__ == "__main__":
    main(sys.argv[1], "-v" in sys.argv)
