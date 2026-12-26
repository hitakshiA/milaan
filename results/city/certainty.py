"""Milaan's rule beside Patram's own certainty, on the same figures of the city bills and with the same number of figures accepted.
usage: python results/city/certainty.py [FOLDER]          prints the comparison from the counts in FOLDER (default results/city/counts, the published ones)
The question: Milaan accepts a figure when a sum, a second paper or several equal looks speak for it. Would it do as well to take the figures Patram is most certain of, and stop at the same number?
How it is counted. Only figures of the keys that have a partner in Milaan's rows are looked at, so every rule chooses among the same places. SET.sure.csv.gz holds for each of them:
  same      Milaan's reading of the figure, with the highest certainty Patram gave to exactly this reading in any look that saw the figure alone. With two copies of Patram, the highest of both. This is the hardest rival: the readings are the same, only the choice differs
  closest   the one reading made from the smallest cut-out around the figure, with its certainty. This is Patram asked once
Each is accepted from the most certain down until as many are accepted as Milaan accepts. Equal certainties are taken in the order of the file, which knows nothing of right and wrong.
What it leaves out: figures Milaan accepted beside the keys. They were looked up on the page because Milaan had accepted them. Nobody looked up what another rule would have accepted there.
It was worked out on 27 December from the saved readings, after the tests were over, and it is printed for every run, whatever it shows."""
from __future__ import annotations
import collections, json, random, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parents[1])]
from score import num

WAYS = ("same", "closest"); SAY = {"same": "the same readings, by certainty", "closest": "one reading, by certainty"}


def looks(f: dict, reads: list[dict]) -> list[tuple[float, float, str]]:
    """Every reading that saw this figure and no other: size of the cut-out, certainty, text."""
    from milaan.reader.point import SMALL, amounts
    b = f["box"]; own = (b["x1"] - b["x0"]) * (b["y1"] - b["y0"]); out = []
    for r in reads:
        c = r.get("box")
        if r["kind"] not in SMALL or not c or r["finish"] == "error" or c["y1"] - c["y0"] > .05: continue
        w, h = min(c["x1"], b["x1"]) - max(c["x0"], b["x0"]), min(c["y1"], b["y1"]) - max(c["y0"], b["y0"])
        if w <= 0 or h <= 0 or w * h < .6 * own or len(amounts(r["text"])) != 1: continue
        p = r["candidates"][0]["p"] if r.get("candidates") else r.get("sure")
        if p is not None: out.append(((c["x1"] - c["x0"]) * (c["y1"] - c["y0"]), float(p), str(amounts(r["text"])[0][0])))
    return out


def of(f: dict, reads: list[dict]) -> list:
    """The certainty of Milaan's reading, then text and certainty of the closest one. Empty when no look saw it alone."""
    L = looks(f, reads); same = [p for _, p, t in L if num(t) == num(f["text"])]; a = min(L, key=lambda x: x[0]) if L else None
    return [round(max(same), 6) if same else "", a[2] if a else "", round(a[1], 6) if a else ""]


def pages(folder: Path, job: str) -> dict[str, list[dict]]:
    """page id -> its readings"""
    return {x["page"]["id"]: x["reads"] for g in sorted((folder / job).glob("page.*.json")) if (x := json.loads(g.read_text()))}


def _bills(name: str, run: str, folder: Path) -> list[list[tuple]]:
    """Bill by bill, for every figure: accepted by Milaan, wrong, certainty of the same reading, certainty of the closest one, and is that one wrong"""
    from table import rows
    J = collections.defaultdict(list)
    for r in rows(folder / f"{name}.sure.csv.gz"):
        if r["run"] == run: eye = num(r["eye"]); J[r["job"]].append((r["accepted"] == "1", num(r["milaan"]) != eye, float(r["same_p"] or -1), float(r["closest_p"] or -1), not r["closest"] or num(r["closest"]) != eye))
    return list(J.values())


def _count(B: list) -> tuple[int, ...]:
    """How many figures Milaan accepts, how many of those are wrong, and how many of as many are wrong when each kind of certainty chooses"""
    L = [x for b in B for x in b]; n = sum(x[0] for x in L)
    return n, sum(x[0] and x[1] for x in L), sum(x[1] for x in sorted(L, key=lambda x: -x[2])[:n]), sum(x[4] for x in sorted(L, key=lambda x: -x[3])[:n])


def compare(tests: list[tuple[str, str]], folder: Path, draws: int = 4000) -> dict | None:
    """The same number of figures accepted in every test: how many are wrong by Milaan's rule and by each kind of certainty. With the range of the difference when whole bills are drawn again."""
    T = [b for t in tests if (b := _bills(*t, folder))]
    if len(T) < len(tests): return None
    add = lambda C: [sum(c) for c in zip(*C)]; n, mine, *other = add(map(_count, T)); rnd = random.Random(7); D = [[], []]
    for _ in range(draws):
        m, a, *b = add(_count(rnd.choices(B, k=len(B))) for B in T)
        for i in (0, 1): D[i].append((b[i] - a) / max(m, 1))
    q = lambda d: (lambda s: [round(s[int(.025 * draws)], 4), round(s[int(.975 * draws) - 1], 4)])(sorted(d)); share = lambda w: round(w / max(n, 1), 4)
    return {"figures": sum(len(b) for B in T for b in B), "bills": sum(map(len, T)), "accepted": n, "wrong": mine, "error": share(mine)} | {w: {"wrong": other[i], "error": share(other[i]), "more": share(other[i] - mine), "range": q(D[i])} for i, w in enumerate(WAYS)}


def whole(tests: list[tuple[str, str]], folder: Path) -> dict:
    """The same choice, seen bill by bill: on how many bills a rule accepts something, and on how many of these something wrong."""
    N = {k: [0, 0] for k in ("milaan", *WAYS)}
    for t in tests:
        L = [(job, *x) for job, b in enumerate(_bills(*t, folder)) for x in b]; n = sum(x[1] for x in L)
        for k, P in {"milaan": [(x[0], x[2]) for x in L if x[1]], "same": [(x[0], x[2]) for x in sorted(L, key=lambda x: -x[3])[:n]], "closest": [(x[0], x[5]) for x in sorted(L, key=lambda x: -x[4])[:n]]}.items():
            N[k][0] += len({job for job, _ in P}); N[k][1] += len({job for job, bad in P if bad})
    return {"whole": {k: {"bills": a, "with_a_wrong_figure": b} for k, (a, b) in N.items()}}


BLIND = [("first", "blind"), ("second", "blind"), ("third", "both")]


def say(c: dict) -> str:
    return f"{c['accepted']} of {c['figures']} figures accepted. Wrong among them: {c['wrong']} ({100 * c['error']:.1f} %) by Milaan's rule; " + "; ".join(f"{c[w]['wrong']} ({100 * c[w]['error']:.1f} %) by {SAY[w]}, {100 * c[w]['more']:+.1f} points ({100 * c[w]['range'][0]:+.1f} to {100 * c[w]['range'][1]:+.1f})" for w in WAYS)


if __name__ == "__main__":
    from table import COUNTS, RUNS, SETS
    folder = Path(sys.argv[1]).expanduser() if sys.argv[1:] else COUNTS
    for s in SETS:
        for r in RUNS:
            if c := compare([(s, r)], folder): print(f"{SETS[s]}\n  {RUNS[r]}: {say(c)}")
    if c := compare(BLIND, folder): print(f"The three blind tests together, {c['bills']} bills: {say(c)}\n  Bills with a wrong figure among the accepted ones: " + ", ".join(f"{v['with_a_wrong_figure']} of {v['bills']} ({SAY.get(k, 'Milaan')})" for k, v in whole(BLIND, folder)["whole"].items()))
