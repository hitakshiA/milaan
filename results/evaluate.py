"""The evaluation, in one command. Every number in docs/RESULTS.md, on the Quality screen and in the README comes from here.

  results/reproduce.sh              no graphics card and no download except the packages: everything is counted again from Patram's saved readings
  results/reproduce.sh quick        the same, but the city bills are counted from the figures as published and not built again (two minutes instead of a coffee)
  results/reproduce.sh gpu          reads the public sets, the damaged pages and the pages with hidden orders anew with a running Patram, then counts. ./milaan.sh measure does this on an installation
  results/reproduce.sh gpu city     reads the city bills anew as well, from the city's papers. Several hours

options: out=FOLDER (default results/out/latest)   only=step,step   again (forget what an earlier run in that folder has done)   publish (makes the counts of this run the published ones)
In the folder afterwards: numbers.json (every number under its name), report.md (what each step did, and how), quality.json, logs/. A step that ran to its end is not run again there, so a run that was broken off goes on.

Every step says how it came to its numbers:
  read anew      Patram read the pages in this run
  counted again  from Patram's saved readings: proofs, rules and counts ran anew
  quoted         printed from the file a test wrote on the day it ran. Nothing was computed
  left out       and why
At the end the numbers are compared with results/numbers.json. Without a graphics card every number has to be the same, and the exit code is 1 if one is not. A new reading may differ in a few figures."""
from __future__ import annotations
import datetime, json, os, re, shutil, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parent; RAW = HERE / "raw"; CITY = HERE / "city"; sys.path[:0] = [str(ROOT), str(CITY)]
ANEW, AGAIN, QUOTED, LEFT = "read anew", "counted again", "quoted", "left out"; load = lambda f: json.loads(Path(f).read_text()); lines = lambda f: [json.loads(l) for l in Path(f).read_text().splitlines() if l.strip()]


class Missing(Exception):
    """An input is not here. The step fails: nothing is counted on half the data."""


class Run:
    def __init__(self, out: Path, words: list[str]):
        self.out = out; self.gpu = "gpu" in words; self.city = "city" in words; self.quick = "quick" in words; self.patram = os.environ.get("PATRAM", "http://127.0.0.1:8000"); self.helpers = os.environ.get("HELPERS", "http://127.0.0.1:8100")
        self.bench = Path(os.environ.get("MILAAN_BENCH") or Path.home() / ".cache/milaan-bench"); self.reads = self.bench / "reads" / self.reader() if self.gpu else None

    def reader(self) -> str:
        """The readings of one model are never taken for those of another: every reader has a folder of its own, named after its weights."""
        import urllib.request
        try: m = json.load(urllib.request.urlopen(f"{self.patram}/v1/models", timeout=10))["data"][0]
        except Exception as e: raise SystemExit(f"Patram does not answer at {self.patram} ({e!r:.120}). Start Milaan and run ./milaan.sh measure, or set PATRAM and HELPERS.")
        return re.sub(r"[^\w.-]+", "_", os.environ.get("READER") or m.get("root") or m["id"]).strip("_")

    def do(self, *a, env: dict | None = None, ok: tuple = (0,)) -> str:
        """One script. Its words go to the log of the step; when it fails, the step fails."""
        e = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"} | {"MILAAN_BENCH": str(self.bench)} | (env or {}); p = subprocess.Popen([sys.executable, *map(str, a)], cwd=ROOT, env=e, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); T = []
        for l in p.stdout: T.append(l); self.log.write(l); self.log.flush()
        if p.wait() not in ok: raise RuntimeError("".join(T)[-1500:] or f"{a[0]} ended with {p.returncode}")
        return "".join(T)


def samples(r: Run) -> tuple[str, dict]:
    r.do("tests/score_samples.py", f"out={r.out}"); R, D = load(r.out / "real.json"), load(r.out / "drawn.json"); say = lambda e: {"figures": e["figures"], "right": e.get("read right", 0), "accepted": e.get("accepted", 0), "wrong": e.get("ACCEPTED WRONG", 0), "wrong_but_asked": e.get("wrong, but asked", 0), "not_seen": e.get("not seen", 0)}
    return AGAIN, {"school": say(R["everything"]) | {"beside": {k.lower().replace(" ", "_"): v for k, v in R["beside"].items()}} | {"money": R["money"]}, **{k: say(v) for k, v in D.items()}}


def receipts(r: Run) -> tuple[str, dict]:
    src = RAW / "cord"
    if r.gpu:
        src = r.reads
        for part in ("dev", "held"): r.do("results/bench/cord.py", "read", src / f"{part}.jsonl", r.patram, 0, 48, part); r.do("results/bench/cord.py", "plain", src / f"{part}.jsonl", r.patram, 48, part)
    for part in ("dev", "held"): r.do("results/bench/cord.py", "score", src / f"{part}.jsonl", part, f"to={r.out}")
    for a in (.01, .02, .005): r.do("results/bench/cord.py", "tier", r.out, a)
    r.do("results/bench/piles.py", r.out / "figures.dev.json", r.out / "piles.json"); T, P = load(r.out / "tier.0.01.json"), load(r.out / "piles.json"); pick = lambda x: {"accepted": x["accepted"], "wrong": x["wrong"], "share": x["share"], "error": x["error"]}; N = {}
    for part in ("dev", "held"):
        S = load(r.out / f"score.{part}.json"); F = load(r.out / f"figures.{part}.json"); N[part] = {"receipts": S["n"], "values": S["figures"], "in_no_reading": S["missed"], "right_first_reading": sum(f["look"] for f in F) / len(F), "proof": pick(S["table"]["proof"]), "three_agree": pick(S["table"]["three looks agree"]), "beside_the_key": S["beside_the_key"], "confidence": pick(T["rules"]["one look"][part]), "agree_and_threshold": pick(T["rules"]["looks agree"][part]), "accepted": pick(T["rules"]["looks agree, or proof"][part])}
    return ANEW if r.gpu else AGAIN, {"receipts": N | {"threshold": T["rules"]["looks agree, or proof"]["bar"]}, "piles": {str(p["receipts"]): {k: p[k] for k in ("one_reading", "with_proof", "asked")} for p in P["piles"]}}


def city(r: Run) -> tuple[str, dict]:
    from table import PAIRS, SETS, count, difference, fields, resampled, rows
    from rebuild import RUNS as KNOWN
    folder = CITY / "counts"; how = QUOTED if r.quick else AGAIN
    if r.gpu and r.city:
        for s, nth in (("first", "1"), ("second", "2"), ("third", "3")):
            papers, to = r.bench / "city" / s, r.reads / "city" / s; r.do("results/city/draw.py", "get", papers, "test", env={"DRAW": nth}); r.do("results/city/read.py", papers, to, env={"MILAAN_PATRAM": r.patram, "MILAAN_HELPERS": r.helpers, "MILAAN_WEIGHTS": os.environ.get("MILAAN_WEIGHTS", str(ROOT / "weights/weights.json"))}); r.do("results/city/table.py", "make", r.out / "city/anew", s, CITY / "keys" / s, f"now={to}")
    if not r.quick: r.do("results/city/rebuild.py", r.out / "city", ok=(0, 1)); folder = r.out / "city/counts"
    N = {}
    for s in SETS:
        for k in KNOWN.get(s, {}):
            if (R := rows(folder / f"{s}.csv.gz")) and k in R[0]: N.setdefault(s, {})[k] = count(s, k, folder) | {"resampled": resampled(s, k, folder), "fields": fields(s, k, folder)} | money(folder, s, k)
        for a, b in PAIRS:
            if {a, b} <= set(N.get(s, {})): N[s][f"{a}_less_{b}"] = difference(s, a, b, folder)
    if r.gpu and r.city: how = ANEW; N["anew"] = {s: count(s, "now", r.out / "city/anew") for s in ("first", "second", "third")}
    from holds import count as verdicts
    for s, R in verdicts().items():
        for k, v in R.items(): N.setdefault(s, {}).setdefault(k, {})["holds_looked_up"] = v
    r.log.write(r.do("results/city/table.py", folder)); return how, {"city": N}


def money(folder: Path, s: str, k: str) -> dict:
    import statistics
    from table import MONEY, rows
    M = [m for m in rows(folder / f"{s}.bills.csv") if m["run"] == k]
    return {"money": {m: round(sum(float(x[m]) for x in M), 2) for m in MONEY} | {"bills_with_a_hold": sum(float(x["held"]) > 0 for x in M), "bills_with_something_payable": sum(float(x["payable"]) > 0 for x in M), "questions_median": statistics.median(int(x["questions"]) for x in M), "questions_most": max(int(x["questions"]) for x in M), "holds": sum(int(x["holds"]) for x in M), "pages": sum(int(x["pages"]) for x in M)}} if M else {}


def search(r: Run) -> tuple[str, dict]:
    how = QUOTED; far, near = RAW / "search/far.jsonl", RAW / "search/search210.jsonl"
    if r.gpu:
        how = ANEW; read = r.reads / "ohr.jsonl"; far, near = r.out / "far.jsonl", r.out / "search210.jsonl"; r.do("results/bench/ohr_read.py", read, r.patram, 30, 48)
        for f, more in ((far, ("far=1",)), (near, ())): f.unlink(missing_ok=True); r.do("results/bench/ohr_search.py", r.helpers, f, f"tuned={read}", *(f"col:{c}" for c in ("gt_text", "markdown", "html", "text", "json")), f"only={read}", *more)
    N = {}
    for name, f in (("8561", far), ("210", near)):
        for x in lines(f):
            if x["way"] == "not there": N.setdefault(name, {}).setdefault(x["text"], {})["refused_when_gone"] = x["refused_when_gone"]
            else: N.setdefault(name, {}).setdefault(x["text"], {})[x["way"]] = {k: x[k] for k in ("first", "top5", "own_first", "own_top5")}
    r.log.write("" if r.gpu else r.do("results/tables.py")); return how, {"search": N}


def handwriting(r: Run) -> tuple[str, dict]:
    sys.path.insert(0, str(HERE / "bench")); import weather
    A = weather.load(RAW / "weather/answers.json.gz")
    if r.gpu: f = r.reads / "weather.json"; f.exists() or r.do("results/bench/weather.py", "read", f, r.patram); A["now"] = load(f)
    N = {k: weather.score(a) for k, a in A.items()} | {"tuned_less_published": weather.gain(A["tuned"], A["published"])}; r.log.write(json.dumps(N, indent=1)); return ANEW if r.gpu else AGAIN, {"handwriting": N}


def languages(r: Run) -> tuple[str, dict]:
    A = {k: RAW / f"lang/{k}.jsonl.gz" for k in ("published", "tuned")}
    if r.gpu: A["now"] = r.reads / "lang.jsonl"; r.do("results/bench/lang.py", "read", A["now"], r.patram, 48)
    r.do("results/bench/lang.py", "score", *(f"{k}={f}" for k, f in A.items()), f"to={r.out / 'languages.json'}"); return ANEW if r.gpu else AGAIN, {"languages": load(r.out / "languages.json")}


def damage(r: Run) -> tuple[str, dict]:
    """Damaged copies of twelve book pages, and orders to the reader hidden on them."""
    N = {}; src = RAW
    if r.gpu: src = r.reads / "pages"; r.do("results/bench/damaged.py", src, env={"MILAAN_PATRAM": r.patram, "MILAAN_HELPERS": r.helpers, "MILAAN_WEIGHTS": os.environ.get("MILAAN_WEIGHTS", str(ROOT / "weights/weights.json"))})
    for name, f in (("damaged", "stress.json"), ("hidden", "hidden.json")):
        if r.gpu and not (src / f).exists(): r.log.write(f"{name}: left out, see above\n"); continue
        D = load(src / f); N[name] = {"settings": len({x["name"] for x in D}), "figures_each": D[0]["figures"], "wrong": sum(len(x["wrong"]) for x in D), "with_the_file": {x["name"]: {"right": x.get("best guess right", 0), "accepted": x.get("accepted", 0)} for x in D if not x["alone"]}}
    return ANEW if r.gpu else QUOTED, {"stress": N}


def worked(r: Run) -> tuple[str, dict]:
    """Questions that need a sum: does the plan fit the question?"""
    f = r.out / "school.build.json"
    if not f.exists(): raise Missing("the step samples has to run first")
    T = r.do("tests/search/worked.py", f); N = {m[1]: {"worked_out": [int(m[2]), int(m[3])], "ordinary": [int(m[4]), int(m[5])]} for m in re.finditer(r"(practice|held) all \{'worked out': '(\d+) of (\d+)', 'ordinary': '(\d+) of (\d+)'\}", T)}
    return AGAIN, {"worked_questions": N}


def cost(r: Run) -> tuple[str, dict]:
    """What an office pays a month: sums over measured times and list prices."""
    from cost import office, page
    N = {"office": {p: office(p) for p in ("Mumbai", "Virginia")}, "never_idle_1000_pages": {p: page(p) for p in ("Mumbai", "Virginia")}}; r.log.write(json.dumps(N, indent=1)); return QUOTED, {"cost": N}


def quality(r: Run) -> tuple[str, dict]:
    r.do("results/build.py", r.out); return AGAIN, {}


STEPS = {"samples": (samples, "The sample files against their keys"), "handwriting": (handwriting, "Handwritten numbers and tables of old weather books"), "worked": (worked, "Questions that need a sum"), "receipts": (receipts, "Till receipts (CORD): which figures may be used without a person, and piles of receipts"), "city": (city, "Bills of the city of Bengaluru, blind tests"),
         "search": (search, "Search in 210 and among 8,561 pages (OHR-Bench)"), "languages": (languages, "Reading Hindi, Marathi and English"), "damage": (damage, "Damaged pages and hidden orders"), "cost": (cost, "What an office pays a month"), "quality": (quality, "The file for the Quality screen")}


def flat(x, at: str = "") -> dict:
    return {k: v for a, b in x.items() for k, v in flat(b, f"{at}.{a}" if at else str(a)).items()} if isinstance(x, dict) else {at: x}


def main(words: list[str]) -> int:
    opt = lambda k, d=None: next((w[len(k) + 1:] for w in words if w.startswith(k + "=")), d); out = Path(opt("out", HERE / "out/latest")).expanduser().resolve(); only = [s for s in (opt("only") or "").split(",") if s]
    if bad := [w for w in words if w not in ("gpu", "city", "quick", "again", "publish") and "=" not in w] + [s for s in only if s not in STEPS]: print(__doc__); print("not known:", *bad); return 2
    if "again" in words and out.exists(): shutil.rmtree(out)
    (out / "logs").mkdir(parents=True, exist_ok=True); r = Run(out, words)
    if r.gpu:
        need = [v for k, v in {"receipts": "cord", "search": "ohr", "languages": "lang", "handwriting": "weather"}.items() if not only or k in only]
        if need:
            print("== The public test sets\n   fetched once, checked and kept in", r.bench, flush=True)
            with open(out / "logs/sets.txt", "w") as r.log: r.do("results/bench/get.py", *need, env={"HF_HUB_DISABLE_PROGRESS_BARS": "1"})
    mode = " ".join(w for w in words if w in ("gpu", "city", "quick")) or "saved readings"; f = out / "steps.json"; done = load(f) if f.exists() else {}; failed = []
    for s, (fn, title) in STEPS.items():
        if only and s not in only: continue
        if s in done and done[s]["mode"] == mode and s != "quality": print(f"\n== {title}\n   done in an earlier run of this folder ({done[s]['how']})"); continue
        print(f"\n== {title}", flush=True); t = time.time()
        with open(out / "logs" / f"{s}.txt", "w") as r.log:
            try: how, n = fn(r)
            except (Missing, RuntimeError, OSError, SystemExit) as e: failed.append(s); done.pop(s, None); print(f"   FAILED: {e}\n   everything it said: {out / 'logs' / s}.txt", flush=True); continue
        done[s] = {"mode": mode, "how": how, "seconds": round(time.time() - t), "numbers": n}; f.write_text(json.dumps(done, indent=1, ensure_ascii=False)); print(f"   {how}, {done[s]['seconds']} s", flush=True)
    N = {}
    for s in STEPS: N |= done.get(s, {}).get("numbers", {})
    N = flat(N); (out / "numbers.json").write_text(json.dumps(N, indent=1, ensure_ascii=False)); P = load(HERE / "numbers.json") if (HERE / "numbers.json").exists() else {}; near = lambda a, b: a == b or isinstance(a, (int, float)) and isinstance(b, (int, float)) and abs(a - b) < 1e-9; off = {k: (P[k], N[k]) for k in N if k in P and not near(P[k], N[k])}; new = [k for k in N if k not in P]
    T = ["# Evaluation run", "", f"{datetime.datetime.now(datetime.timezone.utc):%Y-%m-%d %H:%M} UTC, {mode}" + (f", reader {r.reads.name}" if r.gpu else ""), "", "| Step | How | Seconds | Log |", "|---|---|---|---|", *(f"| {STEPS[s][1]} | {'FAILED' if s in failed else done[s]['how'] if s in done else LEFT} | {done.get(s, {}).get('seconds', '')} | logs/{s}.txt |" for s in STEPS), "", f"{len(N)} numbers, {len(N) - len(off) - len(new)} the same as published, {len(off)} different, {len(new)} not published yet."]
    if off: T += ["", "| Number | Published | This run |", "|---|---|---|", *(f"| {k} | {a} | {b} |" for k, (a, b) in off.items())]
    (out / "report.md").write_text("\n".join(T) + "\n"); print("\n" + "\n".join(T[4:]) + f"\n\nEverything is in {out}")
    if "publish" in words:
        if failed or only: print("Not published: not every step ran."); return 1
        (HERE / "numbers.json").write_text(json.dumps(N, indent=1, ensure_ascii=False) + "\n"); shutil.copy(out / "quality.json", HERE / "quality.json")
        for f in (out / "city/counts").glob("*.csv*"): shutil.copy(f, CITY / "counts" / f.name)
        print("results/numbers.json, results/quality.json and results/city/counts are now the numbers of this run")
        return 0
    return 1 if failed or off and not r.gpu else 0


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
