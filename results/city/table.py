"""The tests on bills of the city of Bengaluru, counted figure by figure.
usage: python results/city/table.py [FOLDER]                              prints the tables from the counts in FOLDER (default results/city/counts, the published ones)
       python results/city/table.py make FOLDER SET KEYS name=RUN [...]   compares runs of read.py with the keys and writes the counts. SET: first, second, third or loose
Three files for every set:
  SET.csv.gz       one line per figure of the keys: job, paper, page, row, field, what the eye read, and for every run what Milaan read with a letter behind it: A accepted, o left open for a person, nothing when it was not seen
  SET.beside.csv   every figure that is accepted on a page with a key and has no partner in the key: a row of its own, a column the key leaves out, a figure the eye could not read. It was looked up on the page (outside.py)
  SET.bills.csv    one line per bill and run: pages, lines, money, questions, holds
Right and accepted are shares of all figures of the keys, seen or not. Wrong is counted among all accepted figures of the pages with a key, those beside the key included.
A row of the key is paired with a row of Milaan by its figures. A row that has nothing in common with any row of the key therefore stays without a partner; what is accepted in it is in SET.beside.csv, so it is counted too.
The jobs are public works. Names of people are in none of the files."""
from __future__ import annotations
import collections, csv, gzip, io, json, random, statistics, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; COUNTS = HERE / "counts"; sys.path[:0] = [str(HERE), str(HERE.parents[1])]
from score import SAYS, get, num, pair, rows_of, upper

SETS = {"first": "First blind test: 40 bills", "second": "Second blind test: 12 more bills, after repairs", "third": "Third blind test: new bills, three ways of reading", "loose": "Fourteen loose book pages, handwritten, without a bill"}
RUNS = {"blind": "blind, code frozen before", "now": "today's code, not blind", "both": "published and tuned together", "again": "tuned, read a second time", "published": "Patram 1.5 as published", "tuned": "tuned", "fp8": "tuned, 8 bits"}
MONEY = ("claimed", "payable", "held", "waiting", "waiting_paper"); KEEP = ("job", "paper", "page", "row", "field", "eye")
rows = lambda f: list(csv.DictReader(io.StringIO(gzip.decompress(f.read_bytes()).decode() if f.suffix == ".gz" else f.read_text()))) if f.exists() else []


def write(f: Path, head: list, body: list) -> None:
    s = io.StringIO(); w = csv.writer(s, lineterminator="\n"); w.writerow(head); w.writerows(body); f.write_bytes(gzip.compress(s.getvalue().encode(), mtime=0) if f.suffix == ".gz" else s.getvalue().encode())


def make(to: Path, name: str, keys: Path, runs: dict[str, Path]) -> None:
    from outside import places, uncompared, verdict
    from readers import keyed
    out, more, B, at_, missing = [], [], {}, places(keys / "beside.jsonl"), []
    for job, kind, file, n, K in keyed(keys):
        got = []
        for r, folder in runs.items():
            f = folder / job / "build.json"
            if f not in B: B[f] = json.loads(f.read_text()) if f.exists() else None
            if B[f] is None: missing.append(str(f))
            ids = [i for i, x in B[f]["files"].items() if x == file and i.endswith(f"-{n}")] if B[f] else []; O = rows_of(B[f], ids[0]) if ids else []; got.append((O, pair(K, O)))
            for g in uncompared(K, O): say, eye = verdict(g, at_[job, file, n]); more.append([r, job, kind, n, g["field"], g["text"], eye, say])
        for i, row in enumerate(K):
            for field, eye in row.items():
                if eye == "?": continue
                cells = [f"{g['text']}|{'A' if g['state'] == 'accept' else 'o'}" if i in at and (g := get(field, O[at[i]], row)) and g.get("text") else "" for O, at in got]; out.append([job, kind, n, i + 1, SAYS.get(field, field), eye, *cells])
    if missing: raise SystemExit("These bills were not built, so nothing is counted: " + ", ".join(sorted(set(missing))))
    to.mkdir(parents=True, exist_ok=True); write(to / f"{name}.csv.gz", [*KEEP, *runs], out); write(to / f"{name}.beside.csv", ["run", "job", "paper", "page", "field", "milaan", "eye", "verdict"], more); print(name, len(out), "figures of the keys,", len(more), "accepted beside them")
    if name == "loose": return
    L = []
    for r, p in runs.items():
        for d in sorted(p.glob("*/build.json")): b = B.get(d) or json.loads(d.read_text()); L.append([r, b["job"], len(b["files"]), len(b["out"]["lines"]), *(b["money"].get(m, 0) for m in MONEY), len(b["questions"]), sum(c["result"] == "hold" for c in b["out"]["checks"])])
    write(to / f"{name}.bills.csv", ["run", "job", "pages", "lines", *MONEY, "questions", "holds"], L)


def count(name: str, run: str, folder: Path = COUNTS) -> dict:
    """One run in numbers. "accepted" counts the figures of the keys, "beside" the accepted ones that have no partner there, "wrong" both kinds."""
    R = rows(folder / f"{name}.csv.gz"); L = [(r[run].rpartition("|"), r["eye"]) for r in R]; X = [r["verdict"] for r in rows(folder / f"{name}.beside.csv") if r["run"] == run]; bad = sum(num(t) != num(e) for (t, _, s), e in L if s == "A"); M = [m for m in rows(folder / f"{name}.bills.csv") if m["run"] == run]
    return {"bills": len(M), "bills_with_key": len({r["job"] for r in R}), "pages": len({(r["job"], r["paper"], r["page"]) for r in R}), "figures": len(R), "right": sum(bool(t) and num(t) == num(e) for (t, *_), e in L), "accepted": sum(s == "A" for (_, _, s), _ in L), "wrong_in_key": bad, "beside": len(X), "wrong_beside": X.count("wrong"),
            "unsettled": X.count("unreadable") + X.count("not looked at"), "wrong": bad + X.count("wrong"), "all_accepted": sum(s == "A" for (_, _, s), _ in L) + len(X), "unseen": sum(not t for (t, *_), _ in L)}


def show(name: str, folder: Path = COUNTS) -> None:
    R = rows(folder / f"{name}.csv.gz")
    if not R: return
    runs = [k for k in R[0] if k not in KEEP]; pct = lambda a, n: f"{100 * a / max(n, 1):.1f} %"; between = lambda a, n: f"{pct(a, n)} ({100 * upper(a, n)[0]:.1f} to {100 * upper(a, n)[1]:.1f})"; X = rows(folder / f"{name}.beside.csv")
    def look(r, run): t, _, s = r[run].rpartition("|"); return bool(t), bool(t) and num(t) == num(r["eye"]), s == "A"
    print(f"{SETS.get(name, name)}\n{len(R)} figures on {len({(r['job'], r['paper'], r['page']) for r in R})} pages of {len({r['job'] for r in R})} jobs, typed from the pictures before anybody saw what Milaan read. In brackets: where the true share lies, 95 % (Wilson)\n")
    print(f"{'':32s}{'':6s}{'figures':>8s}  {'read right':24s}{'accepted':24s}{'not seen':>9s}   {'wrong among all accepted figures of these pages'}")
    for run in runs:
        for kind in ("bill", "book", "all") if len({r["paper"] for r in R}) > 1 else ("book",):
            L = [look(r, run) for r in R if kind in ("all", r["paper"])]; n = len(L); acc = sum(c for *_, c in L); bad = sum(c and not b for _, b, c in L); x = collections.Counter(b["verdict"] for b in X if b["run"] == run and kind in ("all", b["paper"])); al, w = acc + sum(x.values()), bad + x["wrong"]
            print(f"{RUNS.get(run, run) if kind == 'bill' or len({r['paper'] for r in R}) == 1 else '':32s}{kind:6s}{n:8d}  {between(sum(b for _, b, _ in L), n):24s}{between(acc, n):24s}{pct(sum(not a for a, *_ in L), n):>9s}   {w} of {al} = {between(w, al)}: {bad} of {acc} in the key, {x['wrong']} of {sum(x.values())} beside it" + (f", {x['unreadable']} the eye can't read" if x["unreadable"] else "") + (f", {x['not looked at']} NOT LOOKED AT" if x["not looked at"] else ""))
    print("\nFigures of one bill share a pen, a scan and a form, so they are not independent. The same shares with whole bills drawn again 10,000 times, 95 %:")
    for run in runs:
        J = collections.defaultdict(lambda: [0] * 5); rnd = random.Random(7)
        for r in R:
            _, ok, acc = look(r, run)
            for i, v in enumerate((1, ok, acc, acc, acc and not ok)): J[r["job"]][i] += v
        for b in X:
            if b["run"] == run: J[b["job"]][3] += 1; J[b["job"]][4] += b["verdict"] == "wrong"
        S = [[sum(c) for c in zip(*rnd.choices(list(J.values()), k=len(J)))] for _ in range(10_000)]; q = lambda f: (lambda D: f"{100 * D[250]:.1f} to {100 * D[9749]:.1f} %")(sorted(f(x) for x in S))
        print(f"  {RUNS.get(run, run):32s}read right {q(lambda x: x[1] / x[0])}, accepted {q(lambda x: x[2] / x[0])}, wrong among all accepted {q(lambda x: x[4] / max(x[3], 1))}")
    for a, b in (("published", "now"), ("both", "published"), ("published", "tuned"), ("both", "tuned")):
        if not {a, b} <= set(runs): continue
        P = collections.defaultdict(list); say = []
        for r in R: P[r["job"]].append((look(r, a)[1:], look(r, b)[1:]))
        for j, what in ((0, "read right"), (1, "accepted")):
            per = [(sum(x[j] - y[j] for x, y in v), len(v)) for v in P.values()]; rnd = random.Random(7); D = sorted(100 * sum(d for d, _ in S) / sum(m for _, m in S) for S in (rnd.choices(per, k=len(per)) for _ in range(10_000))); say.append(f"{what} {100 * sum(d for d, _ in per) / len(R):+.1f} points ({D[250]:+.1f} to {D[9749]:+.1f})")
        print(f"\n{RUNS[a]}, less {RUNS[b]}: " + ", ".join(say) + "; whole bills drawn again 10,000 times", end="")
    if name == "loose": print(); return
    F = collections.defaultdict(list); run = next((r for r in ("both", "now") if r in runs), runs[0]); print(f"\n\nField by field, {RUNS.get(run, run)}: figures, read right, accepted, not seen")
    for r in R: F[r["paper"], r["field"]].append(look(r, run))
    for (kind, f), L in sorted(F.items()): n = len(L); print(f"  {kind:5s}{f:20s}{n:6d}{pct(sum(b for _, b, _ in L), n):>9s}{pct(sum(c for *_, c in L), n):>9s}{pct(sum(not a for a, *_ in L), n):>9s}")
    M = rows(folder / f"{name}.bills.csv"); print(f"\nThe whole bills: {len({m['job'] for m in M})} jobs, in rupees. A line is payable when every paper behind it agrees, held when a proved figure contradicts it, and waits when a person or a paper is still needed")
    for run in dict.fromkeys(m["run"] for m in M):
        L = [m for m in M if m["run"] == run]; q = sorted(int(m["questions"]) for m in L); T = {k: sum(float(m[k]) for m in L) for k in MONEY}; c = max(T["claimed"], 1)
        print(f"  {RUNS.get(run, run):32s}{sum(int(m['pages']) for m in L)} pages; claimed {T['claimed']:,.0f} (no sum read on {sum(float(m['claimed']) <= 0 for m in L)} bills), payable {T['payable']:,.0f} = {pct(T['payable'], c)} on {sum(float(m['payable']) > 0 for m in L)} bills, held {T['held']:,.0f}, waiting {T['waiting']:,.0f}, of it {T['waiting_paper']:,.0f} = {pct(T['waiting_paper'], c)} of the claim for a paper that is not in the file; {sum(int(m['holds']) for m in L)} holds; questions a bill: middle {statistics.median(q):g}, most {q[-1]}")


if __name__ == "__main__":
    a = sys.argv[1:]; P = lambda s: Path(s).expanduser()
    if a[:1] == ["make"]: make(P(a[1]), a[2], P(a[3]), {n: P(p) for n, _, p in (x.partition("=") for x in a[4:])})
    else:
        for n in SETS: show(n, P(a[0]) if a else COUNTS); print("\n" + "-" * 120)
