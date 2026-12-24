"""Does the plan fit the question? usage: worked.py BUILD.json [held] [-v]      BUILD.json: papers of one file, as results/city/read.py writes them
The questions of the "held" half are only counted here; -v shows misses of the practice half alone."""
import json, sys
from collections import Counter
from decimal import Decimal
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from milaan.find import worked
from milaan.types import Paper


def questions():
    for l in (Path(__file__).parent / "worked.txt").read_text().splitlines():
        if l and l[0] != "#":
            s, lang, p, q = (x.strip() for x in l.split("|", 3)); yield s, lang, None if p == "none" else p.split(None, 5), q


def same(want, got) -> bool:
    if want is None or got is None: return want is None and got is None
    op, what, on, items, against, limit = want; it = [] if items == "-" else items.split(","); lim = None if limit == "-" else (limit.split()[0], Decimal(limit.split()[1]))
    return got.op == op and got.what == what and (on == "-" or got.on == on) and sorted(got.items) == sorted(it) and (against == "-" or got.against == against) and got.limit == lim


if __name__ == "__main__":
    P = [Paper(**p) for p in json.load(open(sys.argv[1]))["papers"]]; N = Counter()
    kinds = {p.kind for p in P}; print("papers:", sorted(k.value for k in kinds))
    for s, lang, want, q in questions():
        got = worked.plan(q, P); ok = same(want, got); kind = "worked out" if want else "ordinary"; N[s, lang, kind, ok] += 1; N[s, "all", kind, ok] += 1
        if not ok and s == "practice" and "-v" in sys.argv: print("  miss", q, "| want", want, "| got", got)
    for s in ("practice", "held"):
        for lang in ("en", "hi", "mr", "hing", "all"): print(s, lang, {k: f"{N[s, lang, k, True]} of {N[s, lang, k, True] + N[s, lang, k, False]}" for k in ("worked out", "ordinary")})
