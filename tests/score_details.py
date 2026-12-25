"""Score of the labelled details of printed papers against a key typed by eye. usage: score_details.py build.json [key.txt] [-v]     (build.json: results/city/read.py)
Key: file | page | label | value | p printed, h handwriting in it. A detail counts as found when a field of that page has the same words and figures as its value.
Accepted details the key does not know are listed with -v, to be looked up on the paper by a person: the key is not complete."""
import collections, json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
from milaan.reader.facts import words

KEY = Path(__file__).parents[1] / "demo/real/details.key.txt"
A = [a for a in sys.argv[1:] if a != "-v"]; V = "-v" in sys.argv; B = json.loads(Path(A[0]).read_text()); K = [[x.strip() for x in l.split(" | ")] for l in Path(A[1] if len(A) > 1 else KEY).read_text().splitlines() if l.strip() and l[0] != "#"]
name = lambda f: f.split("__")[-1].rsplit(".", 1)[0]; pages = {}                  # page id -> file, number
count = collections.Counter(); one = lambda t: "".join(words(t))
for i, f in B["files"].items():
    m = re.fullmatch(r"(.+)_(\d\d)", name(f)); count[f] += 1; pages[i] = (m[1], int(m[2])) if m else (name(f), count[f])      # tests1_03.png is page 3 of tests1.pdf
F = collections.defaultdict(list); P = collections.defaultdict(list)              # (file, page) -> fields, file -> fields
for p in B["papers"]:
    for k, f in p["fields"].items():
        i = f["box"]["page_id"] if f.get("box") else f["id"].rsplit(".d.", 1)[0]
        at = pages.get(i, ("?", 0)); F[at].append((k, f)); P[at[0]].append((k, f))
near = lambda a, k: len(set(a) & set(k)) / max(1, len(set(a) | set(k))); T = {"p": collections.Counter(), "h": collections.Counter()}; used = set()
for file, page, label, val, how in K:
    c = T[how]; c["details"] += 1; at = (name(file), int(page)); L = words(label); same = [x for x in F[at] if one(x[1].get("text") or "") == one(val)] or [x for x in P[at[0]] if one(x[1].get("text") or "") == one(val) and near(L, re.sub(r"_\d+$", "", x[0]).split("_")) >= .5]
    best = max(same, key=lambda x: near(L, x[0].split("_")), default=None) or max(F[at], key=lambda x: near(L, x[0].split("_")), default=None)
    ok = bool(same); close = best and near(L, best[0].split("_")) > .5
    if not ok and not close: c["not seen"] += 1; V and print("  not seen     ", *at, "|", label, "|", val); continue
    f = best[1]; used.add(f["id"]); s = f["state"]; c["right"] += ok; c["accepted"] += s == "accept"; c["ACCEPTED WRONG"] += s == "accept" and not ok; c["said it can't be read"] += s == "cannot_read"
    if V or s == "accept" and not ok: print("  " + ("right" if ok else "ACCEPTED WRONG" if s == "accept" else "wrong, waits"), s, *at, "|", label, "|", val, *(["| we:", f.get("text")] if not ok else []), "|", f.get("blocker") or "")
for n, c in (("printed", T["p"]), ("with handwriting", T["h"])): print(n, dict(c))
rest = [(at, k, f) for at, X in F.items() for k, f in X if f["state"] == "accept" and f["id"] not in used and ".d." in f["id"]]
print("accepted details the key does not know:", len(rest)); keyed = {(name(k[0]), int(k[1])) for k in K}
if V:
    for at, k, f in rest: print("  ", *at, "(page in the key)" if at in keyed else "", "|", k, "|", f["text"])
