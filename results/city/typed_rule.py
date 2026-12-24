"""How often is the rule for typed figures wrong (milaan/build/alike.py)? Measured on typed figures whose value is known for another reason: a sum, a second paper or the words beside it prove it.
usage: python results/city/typed_rule.py RUN [RUN ...] [-v]        RUN/<job>/ holds build.json and the readings
The rule is asked as if the proof were not there: what do the looks at this place say, do they all agree, is the page's own reading the same, how sure is the closest look?"""
import collections, glob, json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from milaan.build.alike import looks_at, rule
from milaan.types import Figure
BARS = (0., .9, .97, .99, .995, .999, .9999)


def one(d: str) -> list[dict]:
    R = {}; out = []
    for f in glob.glob(d + "/page.*.json"):
        x = json.load(open(f)); R[x["page"]["id"]] = x["reads"]
    for p in json.load(open(d + "/build.json"))["papers"]:
        for g in [*p["fields"].values(), *(g for r in p["rows"] for g in r["figures"].values())]:
            if g["state"] != "accept" or not g.get("box") or g["value"] is None or not {q["kind"] for q in g["proofs"]} & {"row_product", "page_sum", "carry", "amount", "second_paper", "in_words", "pdf_text"}: continue
            f = Figure(**g); reads = R.get(f.box.page_id, []); T = [r for r in reads if r["kind"] == "typed"]; L, _ = looks_at(f, reads); V = [v for v in L if v is not None]
            if not V: continue
            true = f.value; f.value = collections.Counter(V).most_common(1)[0][0]; told = {}
            out.append({"id": f.id, "job": os.path.basename(d), "true": str(true), "looks": [str(v) for v in L], "says": str(f.value), "ok": f.value == true, "typed": bool(T) and rule(f, reads, T, told, -1.) > 0, "bars": [rule(f, reads, T, told, b) > 0 for b in BARS]})
    return out


if __name__ == "__main__":
    A = [a for a in sys.argv[1:] if a != "-v"]; X = [x for r in A for g in sorted(glob.glob(os.path.expanduser(r) + "/*/build.json")) for x in one(os.path.dirname(g))]; print(len(X), "proven figures with a close look;", sum(x["typed"] for x in X), "typed, looked at three times or more, all looks alike")
    for i, b in enumerate(BARS):
        t = [x for x in X if x["bars"][i]]; w = [x for x in t if not x["ok"]]; print(f"bar {b}: taken {len(t)}, wrong {len(w)} = {len(w) / max(1, len(t)):.2%}")
    if "-v" in sys.argv:
        for x in X:
            if x["bars"][0] and not x["ok"]: print("  ", x["job"], x["id"][-30:], "proven", x["true"], "looks", x["looks"])
