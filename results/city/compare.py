"""Two runs over the same bills, figure by figure. How much better is the second, and could it be luck?
    python results/city/compare.py RUN_A RUN_B KEYS
The figures of one page stand or fall together, so whole pages are drawn again 10,000 times, not single figures."""
from __future__ import annotations
import collections, json, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from score import get, num, pair, rows_of


def figures(run: Path, folder: Path) -> dict[tuple, dict[tuple, tuple[bool, bool]]]:
    """page -> figure -> (seen and right, accepted)"""
    out: dict[tuple, dict[tuple, tuple[bool, bool]]] = collections.defaultdict(dict)
    for k in sorted(folder.glob("*.txt")):
        job, kind = k.name.split(".")[:2]; L = [l.strip() for l in k.read_text().splitlines() if l.strip() and not l.startswith("#")]; file, n = (x.strip() for x in L[0].rsplit("|", 1))
        K = [dict(x.split("=", 1) for x in l.split("|")[-1].split()) for l in L[1:]]; f = run / job / "build.json"; b = json.loads(f.read_text()) if f.exists() else None
        ids = [x["page"]["id"] for g in (run / job).glob("page.*.json") if (x := json.load(open(g))) and x["file"] == file and x["page"]["number"] == int(n)]; O = rows_of(b, ids[0]) if ids and b else []; at = pair(K, O)
        for i, row in enumerate(K):
            for name, x in row.items():
                if x == "?": continue
                g = get(name, O[at[i]], row) if i in at else None; out[k.name, kind][i, name] = (bool(g and g.get("text") and num(g["text"]) == num(x)), bool(g and g.get("text") and g["state"] == "accept"))
    return out


def main(a: Path, b: Path, folder: Path, times: int = 10_000) -> None:
    A, B = figures(a, folder), figures(b, folder); rnd = random.Random(7)
    for kind in ("bill", "book", "all"):
        P = [p for p in A if kind in ("all", p[1])]; n = sum(len(A[p]) for p in P)
        for j, what in enumerate(("seen and right", "accepted")):
            per = [(sum(v[j] for v in B[p].values()) - sum(v[j] for v in A[p].values()), len(A[p])) for p in P]; diff = 100 * sum(d for d, _ in per) / n
            won, lost = (sum(1 for p in P for f in A[p] if B[p][f][j] is w and A[p][f][j] is not w) for w in (True, False)); D = []
            for _ in range(times): S = rnd.choices(per, k=len(per)); D.append(100 * sum(d for d, _ in S) / sum(m for _, m in S))
            D.sort(); print(f"{kind:5s} {n} figures on {len(P)} pages, {what:15s}: B minus A {diff:+.1f} points ({D[int(.025 * times)]:+.1f} to {D[int(.975 * times)]:+.1f}), only B {won}, only A {lost}")


if __name__ == "__main__": main(*(Path(x).expanduser() for x in sys.argv[1:4]))
