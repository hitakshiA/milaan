"""The tests on bills of the city of Bengaluru, counted figure by figure.
usage: python results/city/table.py [FOLDER]                              prints the tables from the counts in FOLDER (default results/city/counts, the published ones)
       python results/city/table.py make FOLDER SET KEYS name=RUN [...]   compares runs of read.py with the keys and writes the counts. SET: first, second, third or loose
Four files for every set:
  SET.csv.gz       one line per figure of the keys: job, paper, page, row, field, what the eye read, and for every run what Milaan read with a letter behind it: A accepted, and after the colon what it was accepted on (WAYS), o left open for a person, nothing when it was not seen
  SET.beside.csv   every figure that is accepted on a page with a key and has no partner in the key: a row of its own, a column the key leaves out, a figure the eye could not read. It was looked up on the page (outside.py)
  SET.lines.csv    one line per page with a key and run, by a looser rule: a figure counts when it stands anywhere in the right line. What the one reading of the whole page finds, what Milaan's rows hold, and what stands on the first scan when this page is a second one
  SET.bills.csv    one line per bill and run: pages, lines, money, questions, holds
A fifth, SET.sure.csv.gz, holds what Patram alone read at the place of every figure and how certain it was (certainty.py)
Right and accepted are shares of all figures of the keys, seen or not. Wrong is counted among all accepted figures of the pages with a key, those beside the key included. A figure that stands on the page but is taken for another kind of figure counts as wrong too.
A row of the key is paired with a row of Milaan by its figures. A row that has nothing in common with any row of the key therefore stays without a partner; what is accepted in it is in SET.beside.csv, so it is counted too.
The jobs are public works. Names of people are in none of the files."""
from __future__ import annotations
import collections, csv, gzip, io, json, random, statistics, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; COUNTS = HERE / "counts"; sys.path[:0] = [str(HERE), str(HERE.parents[1])]
import certainty
from score import SAYS, get, num, pair, rows_of, upper

SETS = {"first": "First blind test: 40 bills", "second": "Second blind test: 12 more bills, after repairs", "third": "Third blind test: new bills, three ways of reading", "loose": "Fourteen loose book pages, handwritten, without a bill"}
RUNS = {"blind": "blind, code frozen before", "now": "today's code, not blind", "both": "published and tuned together", "again": "tuned, read a second time", "published": "Patram 1.5 as published", "tuned": "tuned", "fp8": "tuned, 8 bits", "published_now": "as published, today's code", "both_now": "both together, today's code"}
MONEY = ("claimed", "payable", "held", "waiting", "waiting_paper"); KEEP = ("job", "paper", "page", "row", "field", "eye")
# what a figure was accepted on. Most have several proofs; the first of these groups that is among them counts
WAYS = {"sum": ("row_product", "page_sum", "carry", "amount", "in_words"), "second_paper": ("second_paper",), "file_text": ("pdf_text",), "alike": ("alike",)}
WAYS_SAY = {"sum": "a sum or the words on the same paper", "second_paper": "another paper says the same", "file_text": "the PDF holds it as text", "alike": "typed, and every separate reading agrees above the threshold", "none": "nothing named"}
def way(g: dict) -> str: K = {p["kind"] for p in g.get("proofs", ())}; return next((w for w, k in WAYS.items() if K & set(k)), "none")


rows = lambda f: list(csv.DictReader(io.StringIO(gzip.decompress(f.read_bytes()).decode() if f.suffix == ".gz" else f.read_text()))) if f.exists() else []


def write(f: Path, head: list, body: list) -> None:
    s = io.StringIO(); w = csv.writer(s, lineterminator="\n"); w.writerow(head); w.writerows(body); f.write_bytes(gzip.compress(s.getvalue().encode(), mtime=0) if f.suffix == ".gz" else s.getvalue().encode())


def make(to: Path, name: str, keys: Path, runs: dict[str, Path]) -> None:
    from outside import places, uncompared, verdict
    from readers import keyed
    out, more, B, at_, missing, alone, read = [], [], {}, places(keys / "beside.jsonl"), [], [], {}
    for job, kind, file, n, K in keyed(keys):
        got = []
        for r, folder in runs.items():
            f = folder / job / "build.json"
            if f not in B: B[f] = json.loads(f.read_text()) if f.exists() else None
            if B[f] is None: missing.append(str(f))
            ids = [i for i, x in B[f]["files"].items() if x == file and i.endswith(f"-{n}")] if B[f] else []; O = rows_of(B[f], ids[0]) if ids else []; got.append((O, pair(K, O)))
            for g in uncompared(K, O): say, eye = verdict(g, at_[job, file, n]); more.append([r, job, kind, n, g["field"], g["text"], eye, say, way(g)])
        for i, row in enumerate(K):
            for field, eye in row.items():
                if eye == "?": continue
                for (r, folder), (O, at) in zip(runs.items(), got):
                    if i in at and (g := get(field, O[at[i]], row)) and g.get("text"):
                        if (folder, job) not in read: read = {k: v for k, v in read.items() if k[1] == job} | {(folder, job): certainty.pages(folder, job)}
                        alone.append([r, job, kind, n, i + 1, SAYS.get(field, field), eye, g["text"], int(g["state"] == "accept"), *certainty.of(g, read[folder, job].get(g["box"]["page_id"], []))])
                cells = [f"{g['text']}|{'A:' + way(g) if g['state'] == 'accept' else 'o'}" if i in at and (g := get(field, O[at[i]], row)) and g.get("text") else "" for O, at in got]; out.append([job, kind, n, i + 1, SAYS.get(field, field), eye, *cells])
    if missing: raise SystemExit("These bills were not built, so nothing is counted: " + ", ".join(sorted(set(missing))))
    to.mkdir(parents=True, exist_ok=True); write(to / f"{name}.csv.gz", [*KEEP, *runs], out); write(to / f"{name}.beside.csv", ["run", "job", "paper", "page", "field", "milaan", "eye", "verdict", "way"], more); write(to / f"{name}.sure.csv.gz", ["run", "job", "paper", "page", "row", "field", "eye", "milaan", "accepted", "same_p", "closest", "closest_p"], alone); print(name, len(out), "figures of the keys,", len(more), "accepted beside them")
    from readers import in_line
    write(to / f"{name}.lines.csv", ["run", "job", "paper", "page", "figures", "whole_page", "milaan", "second_scan", "on_the_first"], [[r, *l] for r, p in runs.items() for l in in_line(p, keys)])
    if name == "loose": return
    L = []
    for r, p in runs.items():
        for d in sorted(p.glob("*/build.json")): b = B.get(d) or json.loads(d.read_text()); L.append([r, b["job"], len(b["files"]), len(b["out"]["lines"]), *(b["money"].get(m, 0) for m in MONEY), len(b["questions"]), sum(c["result"] == "hold" for c in b["out"]["checks"])])
    write(to / f"{name}.bills.csv", ["run", "job", "pages", "lines", *MONEY, "questions", "holds"], L)


def count(name: str, run: str, folder: Path = COUNTS) -> dict:
    """One run in numbers. "ways" says what the accepted figures were accepted on, [accepted, wrong] for each. "accepted" counts the figures of the keys, "beside" the accepted ones that have no partner there, "wrong" both kinds."""
    R = rows(folder / f"{name}.csv.gz"); L = [(r[run].rpartition("|"), r["eye"]) for r in R]; Y = [r for r in rows(folder / f"{name}.beside.csv") if r["run"] == run]; X = [r["verdict"] for r in Y]; off = X.count("other heading"); bad = sum(num(t) != num(e) for (t, _, s), e in L if s[:1] == "A"); W = {w: [0, 0] for w in WAYS_SAY}
    for w, wrong in [*((s[2:], num(t) != num(e)) for (t, _, s), e in L if s[:1] == "A"), *((r["way"], r["verdict"] in ("wrong", "other heading")) for r in Y)]: W[w][0] += 1; W[w][1] += wrong
    M = [m for m in rows(folder / f"{name}.bills.csv") if m["run"] == run]; P = [p for p in rows(folder / f"{name}.lines.csv") if p["run"] == run]; add = lambda k, L: sum(int(p[k]) for p in L); T = [p for p in P if p["second_scan"] == "1"]
    return {"in_the_right_line": {"whole_page": add("whole_page", P), "milaan": add("milaan", P), "second_scans": len(T), "figures_on_second_scans": add("figures", T), "of_these_on_the_first": add("on_the_first", T), "with_the_first_scan": sum(max(int(p["milaan"]), int(p["on_the_first"])) if p["second_scan"] == "1" else int(p["milaan"]) for p in P)}, "bills": len(M), "bills_with_key": len({r["job"] for r in R}), "pages": len({(r["job"], r["paper"], r["page"]) for r in R}), "figures": len(R), "right": sum(bool(t) and num(t) == num(e) for (t, *_), e in L), "accepted": sum(s[:1] == "A" for (_, _, s), _ in L), "wrong_in_key": bad, "beside": len(X), "wrong_beside": X.count("wrong"), "other_heading": off,
            "unsettled": X.count("unreadable") + X.count("not looked at"), "wrong": bad + X.count("wrong") + off, "all_accepted": sum(s[:1] == "A" for (_, _, s), _ in L) + len(X), "unseen": sum(not t for (t, *_), _ in L), "ways": {w: v for w, v in W.items() if v[0]}}


PAIRS = (("published", "now"), ("both", "published"), ("both", "now"), ("published", "tuned"), ("both", "tuned"), ("published_now", "now"), ("both_now", "published_now"), ("both_now", "now"))


def _look(r: dict, run: str) -> tuple[bool, bool, bool]:
    """seen, read right, accepted"""
    t, _, s = r[run].rpartition("|"); return bool(t), bool(t) and num(t) == num(r["eye"]), s[:1] == "A"


def resampled(name: str, run: str, folder: Path = COUNTS) -> dict[str, list[float]]:
    """Where the shares lie when whole bills are drawn again 10,000 times (95 %). Figures of one bill share a pen, a scan and a form, so the plain intervals are too narrow."""
    J = collections.defaultdict(lambda: [0] * 5); rnd = random.Random(7)
    for r in rows(folder / f"{name}.csv.gz"):
        _, ok, acc = _look(r, run)
        for i, v in enumerate((1, ok, acc, acc, acc and not ok)): J[r["job"]][i] += v
    for b in rows(folder / f"{name}.beside.csv"):
        if b["run"] == run: J[b["job"]][3] += 1; J[b["job"]][4] += b["verdict"] in ("wrong", "other heading")
    S = [[sum(c) for c in zip(*rnd.choices(list(J.values()), k=len(J)))] for _ in range(10_000)]; q = lambda f: (lambda D: [round(D[250], 4), round(D[9749], 4)])(sorted(f(x) for x in S))
    return {"right": q(lambda x: x[1] / x[0]), "accepted": q(lambda x: x[2] / x[0]), "wrong": q(lambda x: x[4] / max(x[3], 1))}


def difference(name: str, a: str, b: str, folder: Path = COUNTS) -> dict[str, list[float]]:
    """Run a less run b on the same figures: the difference of the shares and its 95 % range, whole bills drawn again."""
    P = collections.defaultdict(list); out = {}
    for r in rows(folder / f"{name}.csv.gz"): P[r["job"]].append((_look(r, a)[1:], _look(r, b)[1:]))
    n = sum(map(len, P.values()))
    for j, k in ((0, "right"), (1, "accepted")):
        per = [(sum(x[j] - y[j] for x, y in v), len(v)) for v in P.values()]; rnd = random.Random(7); D = sorted(sum(d for d, _ in S) / sum(m for _, m in S) for S in (rnd.choices(per, k=len(per)) for _ in range(10_000))); out[k] = [round(sum(d for d, _ in per) / n, 4), round(D[250], 4), round(D[9749], 4)]
    return out


def fields(name: str, run: str, folder: Path = COUNTS) -> dict[str, dict]:
    """Every kind of figure by itself: figures, right, accepted, unseen."""
    F: dict = {}
    for r in rows(folder / f"{name}.csv.gz"):
        seen, ok, acc = _look(r, run); f = F.setdefault(f"{r['paper']} {r['field']}", {"figures": 0, "right": 0, "accepted": 0, "unseen": 0}); f["figures"] += 1; f["right"] += ok; f["accepted"] += acc; f["unseen"] += not seen
    return F


def show(name: str, folder: Path = COUNTS) -> None:
    R = rows(folder / f"{name}.csv.gz")
    if not R: return
    runs = [k for k in R[0] if k not in KEEP]; pct = lambda a, n: f"{100 * a / max(n, 1):.1f} %"; between = lambda a, n: f"{pct(a, n)} ({100 * upper(a, n)[0]:.1f} to {100 * upper(a, n)[1]:.1f})"; X = rows(folder / f"{name}.beside.csv")
    look = _look
    print(f"{SETS.get(name, name)}\n{len(R)} figures on {len({(r['job'], r['paper'], r['page']) for r in R})} pages of {len({r['job'] for r in R})} jobs, typed from the pictures before anybody saw what Milaan read. In brackets: where the true share lies, 95 % (Wilson)\n")
    print(f"{'':32s}{'':6s}{'figures':>8s}  {'read right':24s}{'accepted':24s}{'not seen':>9s}   {'wrong among all accepted figures of these pages'}")
    for run in runs:
        for kind in ("bill", "book", "all") if len({r["paper"] for r in R}) > 1 else ("book",):
            L = [look(r, run) for r in R if kind in ("all", r["paper"])]; n = len(L); acc = sum(c for *_, c in L); bad = sum(c and not b for _, b, c in L); x = collections.Counter(b["verdict"] for b in X if b["run"] == run and kind in ("all", b["paper"])); al, w = acc + sum(x.values()), bad + x["wrong"] + x["other heading"]
            print(f"{RUNS.get(run, run) if kind == 'bill' or len({r['paper'] for r in R}) == 1 else '':32s}{kind:6s}{n:8d}  {between(sum(b for _, b, _ in L), n):24s}{between(acc, n):24s}{pct(sum(not a for a, *_ in L), n):>9s}   {w} of {al} = {between(w, al)}: {bad} of {acc} in the key, {x['wrong'] + x['other heading']} of {sum(x.values())} beside it" + (f" ({x['other heading']} of them the right figure taken for another kind)" if x["other heading"] else "") + (f", {x['unreadable']} the eye can't read" if x["unreadable"] else "") + (f", {x['not looked at']} NOT LOOKED AT" if x["not looked at"] else ""))
    print("\nWhat the accepted figures were accepted on, and how many of those are wrong:")
    for run in runs: print(f"  {RUNS.get(run, run):32s}" + "; ".join(f"{WAYS_SAY[w]}: {b} of {a}" for w, (a, b) in count(name, run, folder)["ways"].items()))
    print("\nFigures of one bill share a pen, a scan and a form, so they are not independent. The same shares with whole bills drawn again 10,000 times, 95 %:")
    for run in runs: q = resampled(name, run, folder); say = lambda k: f"{100 * q[k][0]:.1f} to {100 * q[k][1]:.1f} %"; print(f"  {RUNS.get(run, run):32s}read right {say('right')}, accepted {say('accepted')}, wrong among all accepted {say('wrong')}")
    print("\nThe same number of figures, chosen by Patram's certainty instead (certainty.py):")
    for run in runs:
        if c := certainty.compare([(name, run)], folder): print(f"  {RUNS.get(run, run):32s}{certainty.say(c)}")
    for a, b in PAIRS:
        if {a, b} <= set(runs): D = difference(name, a, b, folder); print(f"\n{RUNS[a]}, less {RUNS[b]}: " + ", ".join(f"{w} {100 * D[k][0]:+.1f} points ({100 * D[k][1]:+.1f} to {100 * D[k][2]:+.1f})" for k, w in (("right", "read right"), ("accepted", "accepted"))) + "; whole bills drawn again 10,000 times", end="")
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
