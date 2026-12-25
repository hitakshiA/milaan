"""The table of the 40-bill test, figure by figure, so that anybody can count it again without a graphics card and without the pages.
usage: python results/city/table.py                                    prints it from figures.csv.gz and money.csv, then the twelve new bills (new.csv.gz, new_money.csv) and the fourteen loose pages (loose.csv.gz)
       python results/city/table.py make KEYS name=RUN [name=RUN ...]  writes both files again from runs of read.py
       python results/city/table.py new KEYS name=RUN [...]             the same for the twelve bills of the second blind test
       python results/city/table.py loose KEYS RUN                     the same for loose pages without a bill
figures.csv.gz has one line per typed figure: the job, the kind of paper, the page, the row, the field, what the eye read, and for each run what Milaan read with a letter behind it:
A accepted, o left open for a person, nothing when the figure was not seen. The jobs are public works of the city of Bengaluru. Names of people are in none of the files."""
from __future__ import annotations
import collections, csv, gzip, io, json, random, statistics, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parents[1])]
from score import SAYS, get, num, pair, rows_of, upper

RUNS = {"loose": "Fourteen loose book pages, once", "blind": "Blind, frozen code", "now": "The same bills after the repairs", "blind2": "Second blind test, frozen code", "now2": "The same bills after two more repairs", "again": "Our reader, read a second time", "published": "Patram 1.5 as published", "fp8": "Our reader in 8 bits"}
MONEY = ("claimed", "payable", "held", "waiting"); WITH = {"figures.csv.gz": "money.csv", "new.csv.gz": "new_money.csv"}


def make(keys: Path, runs: dict[str, Path], to: str = "figures.csv.gz") -> None:
    from readers import keyed
    out, B = [], {}
    for job, kind, file, n, K in keyed(keys):
        got = []
        for r in runs.values():
            f = r / job / "build.json"; b = B.setdefault(f, json.loads(f.read_text()) if f.exists() else None); ids = [x["page"]["id"] for g in (r / job).glob("page.*.json") if (x := json.loads(g.read_text())) and x["file"] == file and x["page"]["number"] == n]
            O = rows_of(b, ids[0]) if ids and b else []; got.append((O, pair(K, O)))
        for i, row in enumerate(K):
            for name, eye in row.items():
                if eye == "?": continue
                cells = []
                for O, at in got: g = get(name, O[at[i]], row) if i in at else None; cells.append(f"{g['text']}|{'A' if g['state'] == 'accept' else 'o'}" if g and g.get("text") else "")
                out.append([job, kind, n, i + 1, SAYS.get(name, name), eye, *cells])
    s = io.StringIO(); w = csv.writer(s, lineterminator="\n"); w.writerow(["job", "paper", "page", "row", "field", "eye", *runs]); w.writerows(out); (HERE / to).write_bytes(gzip.compress(s.getvalue().encode(), mtime=0)); print(len(out), "figures written")
    if to not in WITH: return
    with (HERE / WITH[to]).open("w") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(["run", "job", "pages", "lines", *MONEY, "questions", "holds"])
        for r, p in runs.items():
            for d in sorted(p.glob("*/build.json")): b = json.loads(d.read_text()); w.writerow([r, b["job"], len(b["files"]), len(b["out"]["lines"]), *(b["money"][m] for m in MONEY), len(b["questions"]), sum(c["result"] == "hold" for c in b["out"]["checks"])])


def count(what: str, run: str) -> dict:
    """One run in numbers, for the screen "How accurate it is"."""
    R = list(csv.DictReader(io.StringIO(gzip.decompress((HERE / what).read_bytes()).decode()))); L = [(r[run].rpartition("|"), r["eye"]) for r in R]; acc = [num(t) == num(e) for (t, _, s), e in L if s == "A"]
    M = csv.DictReader((HERE / WITH[what]).open()); return {"bills": len({m["job"] for m in M if m["run"] == run}), "pages": len({(r["job"], r["paper"], r["page"]) for r in R}), "figures": len(R), "right": sum(bool(t) and num(t) == num(e) for (t, *_), e in L), "accepted": len(acc), "wrong": len(acc) - sum(acc), "unseen": sum(not t for (t, *_), _ in L)}


def show(what: str = "figures.csv.gz") -> None:
    R = list(csv.DictReader(io.StringIO(gzip.decompress((HERE / what).read_bytes()).decode()))); runs = [k for k in R[0] if k not in ("job", "paper", "page", "row", "field", "eye")]; pct = lambda a, n: f"{100 * a / max(n, 1):.1f} %"
    def look(r, run): t, _, s = r[run].rpartition("|"); return bool(t), bool(t) and num(t) == num(r["eye"]), s == "A"
    print(f"{len(R)} figures on {len({(r['job'], r['paper'], r['page']) for r in R})} pages of {len({r['job'] for r in R})} jobs, typed from the pictures before anybody saw what Milaan read. In brackets: where the true share lies, 95 % (Wilson)\n")
    print(f"{'':40s}{'':6s}{'figures':>8s}  {'read right':24s}{'accepted':24s}{'accepted and wrong':>19s}{'not seen':>10s}")
    for run in runs:
        for kind in ("bill", "book", "all") if len({r["paper"] for r in R}) > 1 else ("book",):
            L = [look(r, run) for r in R if kind in ("all", r["paper"])]; n = len(L); right, acc, bad = sum(b for _, b, _ in L), sum(c for *_, c in L), sum(c and not b for _, b, c in L); say = lambda a: f"{pct(a, n)} ({100 * upper(a, n)[0]:.1f} to {100 * upper(a, n)[1]:.1f})"
            print(f"{RUNS.get(run, run) if kind == 'bill' or len(R) < 1000 else '':40s}{kind:6s}{n:8d}  {say(right):24s}{say(acc):24s}{bad:19d}{pct(sum(not a for a, *_ in L), n):>10s}")
    print("\nFigures of one bill share a pen, a scan and a form, so they are not independent. The same shares with whole bills drawn again 10,000 times, 95 %:"); rnd = random.Random(7)
    for run in runs:
        J = collections.defaultdict(lambda: [0, 0, 0, 0])
        for r in R:
            _, ok, acc = look(r, run)
            for i, v in enumerate((1, ok, acc, acc and not ok)): J[r["job"]][i] += v
        S = [[sum(c) for c in zip(*rnd.choices(list(J.values()), k=len(J)))] for _ in range(10_000)]; q = lambda f: (lambda D: f"{100 * D[250]:.1f} to {100 * D[9749]:.1f} %")(sorted(f(x) for x in S))
        print(f"  {RUNS.get(run, run):40s}read right {q(lambda x: x[1] / x[0])}, accepted {q(lambda x: x[2] / x[0])}, wrong among the accepted {q(lambda x: x[3] / max(x[2], 1))}")
    if what not in WITH: return
    F = collections.defaultdict(list); run = "now" if "now" in runs else runs[0]; print(f"\nField by field, {RUNS.get(run, run).lower()}: figures, read right, accepted, not seen")
    for r in R: F[r["paper"], r["field"]].append(look(r, run))
    for (kind, f), L in sorted(F.items()): n = len(L); print(f"  {kind:5s}{f:20s}{n:6d}{pct(sum(b for _, b, _ in L), n):>9s}{pct(sum(c for *_, c in L), n):>9s}{pct(sum(not a for a, *_ in L), n):>9s}")
    if {"published", "now"} <= set(runs):
        P = collections.defaultdict(list); rnd = random.Random(7)
        for r in R: P[r["job"], r["paper"], r["page"]].append((look(r, "published")[1:], look(r, "now")[1:]))
        for j, name in ((0, "read right"), (1, "accepted")):
            per = [(sum(a[j] - b[j] for a, b in v), len(v)) for v in P.values()]; D = sorted(100 * sum(d for d, _ in S) / sum(m for _, m in S) for S in (rnd.choices(per, k=len(per)) for _ in range(10_000)))
            print(f"\nPatram as published minus our reader, {name}: {100 * sum(d for d, _ in per) / len(R):+.1f} points ({D[250]:+.1f} to {D[9749]:+.1f}; whole pages drawn again 10,000 times)", end="")
    M = list(csv.DictReader((HERE / WITH[what]).open())); print(f"\n\nMoney on all {len({m['job'] for m in M})} jobs, in rupees")
    for run in dict.fromkeys(m["run"] for m in M):
        L = [m for m in M if m["run"] == run]; q = sorted(int(m["questions"]) for m in L); T = {k: sum(float(m[k]) for m in L) for k in MONEY}
        print(f"  {RUNS.get(run, run):40s}{', '.join(f'{k} {v:,.0f}' for k, v in T.items())}; {sum(int(m['holds']) for m in L)} holds; questions a bill: middle {statistics.median(q):g}, most {q[-1]}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["loose"]: make(Path(a[1]).expanduser(), {"loose": Path(a[2]).expanduser()}, "loose.csv.gz")
    elif a[:1] in (["make"], ["new"]): make(Path(a[1]).expanduser(), {n: Path(p).expanduser() for n, _, p in (x.partition("=") for x in a[2:])}, "figures.csv.gz" if a[0] == "make" else "new.csv.gz")
    else: show(); print("\n" + "-" * 100); show("new.csv.gz"); print("\n" + "-" * 100); show("loose.csv.gz")
