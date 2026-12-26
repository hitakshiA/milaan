"""The evaluation, in one command. The test results in docs/RESULTS.md, on the Quality screen and in the README come from here.

  results/reproduce.sh              no graphics card and no download except the packages: everything is counted again from Patram's saved readings
  results/reproduce.sh quick        the same, but the city bills are counted from the figures as published and not built again (about 5 minutes instead of 15)
  results/reproduce.sh gpu          a running Patram reads the public sets anew, then everything is counted. ./milaan.sh measure does this on an installation
  results/reproduce.sh gpu city     reads the city bills anew as well, from the city's papers. Several hours

What `gpu` reads anew: the till receipts, the 210 pages of the search test in five forms, the handwritten numbers and tables, the pages in Hindi, Marathi and English, the damaged pages and the pages with hidden orders.
What it does not read anew: the city bills, and the sample files with everything that is counted from them (sums, answers of a person). They are counted from the saved readings, as without `gpu`. The costs rest on times that were measured before.
`city` reads the bills of the three draws with today's code. Its counts stand by themselves under city.anew. They do not repeat the blind tests, whose code was frozen. A figure that is accepted beside the keys and has not been looked up before counts as "unsettled".

Which reader is measured: the one that answers at PATRAM. Its numbers carry its name: published (Patram 1.5 as BharatGen published it), tuned (our copy), fp8 and 4bit (our copy in fewer bits), both, or a name of your own. The name comes from READER and from weights.json (MILAAN_WEIGHTS), and when the two disagree nothing is measured.
  both: PATRAM is the published copy, PATRAM_2 ours. Damaged pages, hidden orders and city bills are then read by both together, as the product does it. Receipts, search, handwriting and languages put their questions to one reader. They measure the published copy, which reads first.
  A number keeps its published name when the same reader made the published one. Otherwise the name of the reader stands in it: receipts.held.values is ours, receipts.published.held.values is the published copy's.

options: out=FOLDER (default results/out/latest, with gpu results/out/READER-WEIGHTS)   only=step,step   again (forget what an earlier run in that folder has done)   publish (makes the counts of this run the published ones, not with gpu)
In the folder afterwards: numbers.json (every number under its name), report.md (what each step did, who read, what differs), quality.json, logs/. A run that was broken off goes on: a step that ran to its end is not run again, as long as the mode, the weights, the code and the input files of the step are the same.
New readings are kept in MILAAN_BENCH/reads, one folder for every reader, its weights and the code that reads.

Every step says how it came to its numbers:
  read anew      the running Patram read the pages, in this run or in an earlier one with the same weights and the same reading code
  counted again  from saved readings: proofs, rules, searches and counts ran anew
  quoted         printed from the file a test wrote on the day it ran. Nothing was computed
  left out       and why
At the end the numbers are compared with results/numbers.json, and the sentences of the texts with the numbers of this run (results/claims.py). Without a graphics card every number has to be there under the same name with the same value, and the exit code is 1 if one differs, is missing or is new. One difference is allowed, and listed: on another kind of processor a count may move by a few figures (NEAR below). A new reading may differ in a few figures, too."""
from __future__ import annotations
import datetime, hashlib, json, os, re, shutil, subprocess, sys, time, traceback, urllib.request
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parent; RAW = HERE / "raw"; CITY = HERE / "city"; sys.path[:0] = [str(ROOT), str(CITY)]
ANEW, AGAIN, QUOTED, LEFT = "read anew", "counted again", "quoted", "left out"; load = lambda f: json.loads(Path(f).read_text()); lines = lambda f: [json.loads(l) for l in Path(f).read_text().split("\n") if l.strip()]
SIZES = {"full": "tuned", "build": "tuned", "fp8": "fp8", "4bit": "4bit", "published": "published", "both": "both"}      # what ./milaan.sh setup calls its readers -> the name in the numbers
SAVED = "tuned"                                                                                                            # who read the saved pages of the samples, the receipts and the damaged pages: our copy in 16 bits
FORMS = ("text", "markdown", "html", "json", "label")                                                                      # how Patram is asked to write a page for the search test. The questions are in bench/ohr_read.py
CODE = ("milaan", "results/*.py", "results/bench/*.py", "results/city/*.py", "tests/*.py", "tests/search/worked.*", "uv.lock")
ENGINE = ("milaan/reader", "milaan/solve/figures.py", "milaan/patram_engine.py", "results/city/read.py")                   # the part of it that decides what is read, and how


class Missing(Exception):
    """An input is not here. The step fails: nothing is counted on half the data."""


def mark(*what: Path | str) -> str:
    """A fingerprint over words, files and whole folders."""
    h = hashlib.sha256()
    for w in what:
        if isinstance(w, str): h.update(w.encode() + b"\0"); continue
        for f in sorted(w.rglob("*")) if w.is_dir() else [w]:
            if f.is_file() and "__pycache__" not in f.parts and f.name[0] != ".": h.update(f"{f.relative_to(ROOT)}\0".encode() + hashlib.sha256(f.read_bytes()).digest())
    return h.hexdigest()


here = lambda *names: [f for n in names for f in sorted(ROOT.glob(n))]


class Run:
    def __init__(self, words: list[str], out: Path | None = None):
        self.gpu = "gpu" in words; self.city = "city" in words; self.quick = "quick" in words; self.mode = " ".join(w for w in ("gpu", "city", "quick") if w in words) or "saved readings"; self.patram = os.environ.get("PATRAM", "http://127.0.0.1:8000").rstrip("/"); self.second = os.environ.get("PATRAM_2", "").rstrip("/"); self.helpers = os.environ.get("HELPERS", "http://127.0.0.1:8100")
        self.bench = Path(os.environ.get("MILAAN_BENCH") or Path.home() / ".cache/milaan-bench"); self.names = Path(os.environ.get("MILAAN_WEIGHTS") or ROOT / "weights/weights.json").expanduser(); self.name = self.first = self.who = ""; self.weights: dict = {}; self.made: dict[str, tuple[str, str]] = {}
        if self.gpu: self.name, self.weights = self.reader(); self.first = "published" if self.name == "both" else self.name; self.who = f"{self.name}-{mark(json.dumps(self.weights, sort_keys=True))[:8]}"
        self.out = out or HERE / "out" / (self.who or "latest"); self.code = mark(*here(*CODE)); self.product = {"MILAAN_PATRAM": self.patram, "MILAAN_PATRAM_2": self.second, "MILAAN_HELPERS": self.helpers, "MILAAN_WEIGHTS": str(self.names)}

    def reader(self) -> tuple[str, dict]:
        """Who answers, and with which weights. The server only knows the folder of its model, so the name comes from READER, from the note in weights.json, and from the server where it was started with the name of a model on Hugging Face. If two of them name different readers, nothing is measured."""
        def root(url: str) -> str:
            try: m = json.load(urllib.request.urlopen(f"{url}/v1/models", timeout=10))["data"][0]; return str(m.get("root") or m["id"]).rstrip("/").split("/")[-1]
            except Exception as e: raise SystemExit(f"Patram does not answer at {url} ({e!r:.120}). Start Milaan and run ./milaan.sh measure, or set PATRAM and HELPERS.")
        model = [root(u) for u in (self.patram, self.second) if u][0]; repos = {v.split("/")[-1]: k for k, v in load(ROOT / "deploy/weights.lock")["readers"].items()}
        if not self.names.exists(): raise SystemExit(f"{self.names} is not here. It holds the hashes of the weights, and without them the readings of two readers could be taken for one. ./milaan.sh setup writes it. By hand: python helpers/name_weights.py FOLDER, then MILAAN_WEIGHTS=FOLDER/weights.json")
        W = load(self.names); note = W.pop("note", ""); say = {k: SIZES.get(v, re.sub(r"[^\w-]+", "_", v).strip("_")) for k, v in (("READER", os.environ.get("READER", "")), (str(self.names), note if note in SIZES else ""), (self.patram, "" if self.second else repos.get(model, ""))) if v}
        if not say: raise SystemExit(f"Nobody says which reader answers at {self.patram}. Set READER to published, tuned, fp8, 4bit, both or a name of your own.")
        if len(set(say.values())) > 1: raise SystemExit("It is not certain which reader answers, so nothing is measured: " + "; ".join(f"{k} says {v}" for k, v in say.items()) + ". After a change of the reader run ./milaan.sh setup to its end.")
        name = next(iter(say.values())); two = name == "both"
        if two and not (self.second and "patram_2" in W): raise SystemExit(f"The reader is both, the published copy and ours side by side, but {'PATRAM_2 does not say where the second one answers' if not self.second else f'{self.names} names only one of them'}. Nothing is measured, because the bills would be read by one copy and the product reads them with two.")
        if self.second and not two: raise SystemExit(f"PATRAM_2 is set, but the reader is called {name}. Two copies are only measured as both: the published one at PATRAM, ours at PATRAM_2.")
        return name, W

    def mark(self, step: str) -> str:
        """What the numbers of a step rest on: the mode, the reader and its weights, the code with its prompts, and the input files. In a quick run the published counts are an input too."""
        return mark(self.mode, self.name, json.dumps(self.weights, sort_keys=True), self.code, *here(*STEPS[step][2], *(["results/city/counts"] if step == "city" and self.quick else [])))

    def kept(self, what: str, *by: str) -> Path:
        """The folder for new readings: another reader, other weights or other reading code get a folder of their own."""
        d = self.bench / "reads" / self.who / f"{what}-{mark(*here(*by))[:8]}"; d.mkdir(parents=True, exist_ok=True); return d

    def by(self, how: str, who: str, *groups: str) -> None: self.made |= {g: (how, who) for g in groups}

    def named(self, how: str, who: str, N: dict[str, dict], at: str = "") -> dict:
        """The published numbers of these groups come from our copy. Those of another reader stand beside them under its name."""
        self.by(how, who, *(at + (g if who == SAVED else f"{g}.{who}") for g in N)); return {g: v if who == SAVED else {who: v} for g, v in N.items()}

    def do(self, *a, env: dict | None = None, ok: tuple = (0,)) -> str:
        """One script. Its words go to the log of the step; when it fails, the step fails."""
        e = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"} | {"MILAAN_BENCH": str(self.bench)} | (env or {}); p = subprocess.Popen([sys.executable, *map(str, a)], cwd=ROOT, env=e, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); T = []
        for l in p.stdout: T.append(l); self.log.write(l); self.log.flush()
        if p.wait() not in ok: raise RuntimeError("".join(T)[-1500:] or f"{a[0]} ended with {p.returncode}")
        return "".join(T)


def samples(r: Run) -> dict:
    r.do("tests/score_samples.py", f"out={r.out}"); R, D = load(r.out / "real.json"), load(r.out / "drawn.json"); say = lambda e: {"figures": e["figures"], "right": e.get("read right", 0), "accepted": e.get("accepted", 0), "wrong": e.get("ACCEPTED WRONG", 0), "wrong_but_asked": e.get("wrong, but asked", 0), "not_seen": e.get("not seen", 0)}
    S, B = say(R["everything"]), {k.lower().replace(" ", "_"): v for k, v in R["beside"].items()}; r.by(AGAIN, SAVED, "school", *D)      # all_: with the accepted figures the key does not hold; a right one under another heading counts as wrong
    return {"school": S | {"beside": B, "all_accepted": S["accepted"] + B["accepted"], "all_wrong": S["wrong"] + B["accepted"] - B["right"]} | {"money": R["money"]}, **{k: say(v) for k, v in D.items()}}


def receipts(r: Run) -> dict:
    src = RAW / "cord"
    if r.gpu:
        src = r.kept("cord", "results/bench/cord.py", "results/bench/address.py", "milaan/reader/look.py")
        for part in ("dev", "held"): r.do("results/bench/cord.py", "read", src / f"{part}.jsonl", r.patram, 0, 48, part); r.do("results/bench/cord.py", "plain", src / f"{part}.jsonl", r.patram, 48, part)
    for part in ("dev", "held"): r.do("results/bench/cord.py", "score", src / f"{part}.jsonl", part, f"to={r.out}")
    for a in (.01, .02, .005): r.do("results/bench/cord.py", "tier", r.out, a)
    for part in ("dev", "held"): r.do("results/bench/piles.py", r.out / f"figures.{part}.json", r.out / f"piles.{part}.json")
    T = load(r.out / "tier.0.01.json"); piles = lambda part: {str(p["receipts"]): {k: p[k] for k in ("one_reading", "with_proof", "asked")} for p in load(r.out / f"piles.{part}.json")["piles"]}; pick = lambda x: {"accepted": x["accepted"], "wrong": x["wrong"], "share": x["share"], "error": x["error"]}; N = {}
    for part in ("dev", "held"):
        S = load(r.out / f"score.{part}.json"); F = load(r.out / f"figures.{part}.json"); N[part] = {"receipts": S["n"], "values": S["figures"], "in_no_reading": S["missed"], "right_first_reading": sum(f["look"] for f in F) / len(F), "proof": pick(S["table"]["proof"]), "three_agree": pick(S["table"]["three looks agree"]), "beside_the_key": S["beside_the_key"], "confidence": pick(T["rules"]["one look"][part]), "agree_and_threshold": pick(T["rules"]["looks agree"][part]), "accepted": pick(T["rules"]["looks agree, or proof"][part])}
    return r.named(ANEW if r.gpu else AGAIN, r.first or SAVED, {"receipts": N | {"threshold": T["rules"]["looks agree, or proof"]["bar"], "by_certainty": T["rules"]["the same number by certainty"]}, "piles": piles("dev"), "piles_held": piles("held")})


def city(r: Run) -> dict:
    from table import PAIRS, SETS, count, difference, fields, resampled, rows
    from certainty import BLIND, compare as by_certainty, whole
    from rebuild import OTHER, RUNS as KNOWN
    folder = CITY / "counts"; how = QUOTED if r.quick else AGAIN; N = {}; who = lambda s, k: "both" if len(p := KNOWN[s][k][0]) > 1 else "published" if p[0].endswith(".published") else "tuned"
    if r.gpu and r.city:
        d = r.kept("city", "results/city/draw.py", "results/city/jobs*.json", *ENGINE)
        for s, nth in (("first", "1"), ("second", "2"), ("third", "3")): papers = r.bench / "city" / s; r.do("results/city/draw.py", "get", papers, "test", env={"DRAW": nth}); r.do("results/city/read.py", papers, d / s, env=r.product); r.do("results/city/table.py", "make", r.out / "city/anew", s, CITY / "keys" / s, f"{r.name}={d / s}")
        N["anew"] = {r.name: {s: count(s, r.name, r.out / "city/anew") for s in ("first", "second", "third")}}; r.by(ANEW, r.name, f"city.anew.{r.name}")
    if not r.quick: r.do("results/city/rebuild.py", r.out / "city", ok=(0, OTHER)); folder = r.out / "city/counts"      # other counts than published are not a failure of the step: the comparison at the end lists them
    for s in SETS:
        for k in KNOWN.get(s, {}):
            if (R := rows(folder / f"{s}.csv.gz")) and k in R[0]: N.setdefault(s, {})[k] = count(s, k, folder) | {"resampled": resampled(s, k, folder), "fields": fields(s, k, folder)} | ({"by_certainty": c} if (c := by_certainty([(s, k)], folder)) else {}) | money(folder, s, k); r.by(how, who(s, k), f"city.{s}.{k}")
        for a, b in PAIRS:
            if {a, b} <= set(N.get(s, {})): N[s][f"{a}_less_{b}"] = difference(s, a, b, folder); r.by(how, f"{who(s, a)} less {who(s, b)}", f"city.{s}.{a}_less_{b}")
    if c := by_certainty(BLIND, folder): N["blind_by_certainty"] = c | whole(BLIND, folder); r.by(how, "both", "city.blind_by_certainty")
    from holds import count as verdicts
    for s, R in verdicts().items():
        for k, v in R.items(): N.setdefault(s, {}).setdefault(k, {})["holds_looked_up"] = v; r.by(QUOTED, "looked up on the pages by AI assistants", f"city.{s}.{k}.holds_looked_up")
    from lot import count as by_lot, ways
    N["lot"] = ways(); r.by(QUOTED, "looked up on the pages by AI assistants", "city.lot")
    from products import count as products
    N["keys"] = products(); r.by(AGAIN, "arithmetic on the typed keys", "city.keys")
    for s, R in by_lot().items():
        for k, v in R.items(): N.setdefault(s, {}).setdefault(k, {})["drawn_by_lot"] = v; r.by(QUOTED, "looked up on the pages by AI assistants", f"city.{s}.{k}.drawn_by_lot")
    r.do("results/city/table.py", folder); return {"city": N}


def money(folder: Path, s: str, k: str) -> dict:
    import statistics
    from table import MONEY, rows
    M = [m for m in rows(folder / f"{s}.bills.csv") if m["run"] == k]
    return {"money": {m: round(sum(float(x[m]) for x in M), 2) for m in MONEY} | {"bills_with_a_hold": sum(float(x["held"]) > 0 for x in M), "bills_with_something_payable": sum(float(x["payable"]) > 0 for x in M), "bills_only_waiting": sum(float(x["claimed"]) > 0 and not float(x["payable"]) and not float(x["held"]) for x in M), "bills_without_a_claim": sum(not float(x["claimed"]) for x in M), "bills_without_a_line": sum(not int(x["lines"]) for x in M), "questions_median": statistics.median(int(x["questions"]) for x in M), "questions_most": max(int(x["questions"]) for x in M), "holds": sum(int(x["holds"]) for x in M), "pages": sum(int(x["pages"]) for x in M)}} if M else {}


def search(r: Run) -> dict:
    """The published numbers call the forms text, markdown, html, json, label and text_label when Patram as published wrote them, and tuned when our copy wrote plain text."""
    N: dict = {}; far, near = RAW / "search/far.jsonl", RAW / "search/search210.jsonl"; its = lambda form: form if r.first == "published" else r.first if form == "text" else f"{r.first}_{form}"
    def take(far: Path, near: Path, who) -> None:
        for name, f in (("8561", far), ("210", near)):
            for x in lines(f): N.setdefault(name, {}).setdefault(x["text"], {}).update({"refused_when_gone": x["refused_when_gone"]} if x["way"] == "not there" else {x["way"]: {k: x[k] for k in ("first", "top5", "own_first", "own_top5")}}); r.by(*who(x["text"]), f"search.{name}.{x['text']}")
    take(far, near, lambda t: (QUOTED, {"tuned": "tuned", "tesseract": "Tesseract", "gt_text": "the text of the set"}.get(t, "published"))); r.do("results/tables.py")
    if r.gpu:
        d = r.kept("search", "results/bench/ohr_read.py", "results/bench/ohr_find.py", "results/bench/address.py"); far, near = r.out / "far.jsonl", r.out / "search210.jsonl"
        for form in FORMS: r.do("results/bench/ohr_read.py", d / f"{form}.jsonl", r.patram, 30, 48, form)
        L = {(x["doc"], x["page"]): x["text"] for x in lines(d / "label.jsonl")}; (d / "text_label.jsonl").write_text("".join(json.dumps(x | {"text": f"{L[x['doc'], x['page']]}\n\n{x['text']}"}, ensure_ascii=False) + "\n" for x in lines(d / "text.jsonl")))
        for f, more in ((far, ["far=1"]), (near, [])): f.unlink(missing_ok=True); r.do("results/bench/ohr_search.py", r.helpers, f, *(f"{its(form)}={d / form}.jsonl" for form in (*FORMS, "text_label")), "col:gt_text", f"only={d / 'text.jsonl'}", *more)
        take(far, near, lambda t: (AGAIN, "the text of the set") if t == "gt_text" else (ANEW, r.first))
    return {"search": N}


def handwriting(r: Run) -> dict:
    sys.path.insert(0, str(HERE / "bench")); import weather
    A = weather.load(RAW / "weather/answers.json.gz")
    if r.gpu: f = r.kept("weather", "results/bench/weather.py", "results/raw/weather/pieces.json.gz") / "weather.json"; f.exists() or r.do("results/bench/weather.py", "read", f, r.patram); A[r.first] = load(f)
    for k in A: r.by(ANEW if k == r.first else AGAIN, k, f"handwriting.{k}")
    N = {k: weather.score(a) for k, a in A.items()} | {"tuned_less_published": weather.gain(A["tuned"], A["published"])}; r.by(f"{r.first} {ANEW}, the other {AGAIN}" if r.first in ("tuned", "published") else AGAIN, "tuned less published", "handwriting.tuned_less_published"); r.log.write(json.dumps(N, indent=1)); return {"handwriting": N}


def languages(r: Run) -> dict:
    A = {k: RAW / f"lang/{k}.jsonl.gz" for k in ("published", "tuned")}
    if r.gpu:
        f = A[r.first] = r.kept("lang", "results/bench/lang.py", "results/bench/address.py") / "lang.jsonl"; r.do("results/bench/lang.py", "read", f, r.patram, 48)
        if bad := sum(x["finish"] not in ("stop", "length", "loop") for x in lines(f)): raise Missing(f"{bad} pictures could not be read, so nothing was counted. Start it again: what is done is kept.")
    r.do("results/bench/lang.py", "score", *(f"{k}={f}" for k, f in A.items()), f"to={r.out / 'languages.json'}")
    for k in A: r.by(ANEW if k == r.first else AGAIN, k, f"languages.{k}")
    return {"languages": load(r.out / "languages.json")}


def damage(r: Run) -> dict:
    """Damaged copies of twelve book pages, and orders to the reader hidden on them."""
    N = {}; how = ANEW if r.gpu else AGAIN
    if r.gpu: src = r.kept("pages", *(f"results/bench/{n}.py" for n in ("damaged", "damage", "hidden")), *ENGINE, "demo/papers"); r.do("results/bench/damaged.py", src, env=r.product)
    else:
        import tarfile
        src = r.out / "damage"; shutil.rmtree(src, ignore_errors=True)
        with tarfile.open(RAW / "damaged.tar.xz") as t: t.extractall(src, filter="data")
        for what, f in (("damaged", "stress.json"), ("hidden", "hidden.json")): r.do("tests/stress.py", src / "clean", src / what, src / f)
    r.do("results/bench/damaged_plain.py", src / "clean", src / "damaged", r.out / "damaged_plain.json"); one = r.named(how, r.first or SAVED, {"one_reading": load(r.out / "damaged_plain.json")}, "stress.")
    for name, f in (("damaged", "stress.json"), ("hidden", "hidden.json")):
        if r.gpu and not (src / f).exists(): r.log.write(f"{name}: left out, see above\n"); r.by(LEFT, r.name, f"stress.{name}"); continue
        shutil.copy(src / f, r.out / f); D = load(src / f); N[name] = {"settings": len({x["name"] for x in D}), "figures_each": D[0]["figures"], "wrong": sum(len(x["wrong"]) for x in D), "with_the_file": {x["name"]: {"right": x.get("best guess right", 0), "accepted": x.get("accepted", 0)} for x in D if not x["alone"]}}
    return {"stress": one | r.named(how, r.name or SAVED, N, "stress.")}


def worked(r: Run) -> dict:
    """Questions that need a sum: does the plan fit the question?"""
    f = r.out / "school.build.json"
    if not f.exists(): raise Missing("the step samples has to run first")
    T = r.do("tests/search/worked.py", f); r.by(AGAIN, SAVED, "worked_questions"); return {"worked_questions": {m[1]: {"worked_out": [int(m[2]), int(m[3])], "ordinary": [int(m[4]), int(m[5])]} for m in re.finditer(r"(practice|held) all \{'worked out': '(\d+) of (\d+)', 'ordinary': '(\d+) of (\d+)'\}", T)}}


def cost(r: Run) -> dict:
    """What an office pays a month: sums over measured times and list prices."""
    from cost import CARDS, office, page, took
    N = {"office": {p: office(p) for p in ("Mumbai", "Virginia")}, "never_idle_1000_pages": {p: page(p) for p in ("Mumbai", "Virginia")}, "seconds_for_43_pages": {n: c["seconds"] for n, c in CARDS.items()} | {"both copies, first run": took("rtx6000.both.1"), "both copies, second run": took("rtx6000.both.2")}}; r.log.write(json.dumps(N, indent=1)); r.by(QUOTED, "no reader: times measured before, and list prices", "cost"); return {"cost": N}


def person(r: Run) -> dict:
    """What is settled on the school file once the questions are answered from the key."""
    f = r.out / "with_person.json"; r.do("tests/with_person.py", f"out={f}"); T = load(f); r.by(AGAIN, SAVED, "with_person"); return {"with_person": {"before": T[0], "after": T[-1]}}


def quality(r: Run) -> dict:
    r.do("results/build.py", r.out); return {}


# step -> function, title, the files it counts from
STEPS = {"samples": (samples, "The sample files against their keys", ("samples", "demo")), "handwriting": (handwriting, "Handwritten numbers and tables of old weather books", ("results/raw/weather",)), "worked": (worked, "Questions that need a sum", ("samples", "demo")), "person": (person, "The school file after a person has answered", ("samples", "demo")),
         "receipts": (receipts, "Till receipts (CORD): which figures may be used without a person, and piles of receipts", ("results/raw/cord",)), "city": (city, "Bills of the city of Bengaluru, blind tests", ("results/city/saved", "results/city/keys", "results/city/code", "results/city/SHA256SUMS", "results/city/*.txt*", "results/city/jobs*.json")),
         "search": (search, "Search in 210 and among 8,561 pages (OHR-Bench)", ("results/raw/search", "results/raw/*.json", "results/raw/*.txt")), "languages": (languages, "Reading Hindi, Marathi and English", ("results/raw/lang",)), "damage": (damage, "Damaged pages and hidden orders", ("results/raw/damaged.tar.xz", "demo")), "cost": (cost, "Reading times and what an office pays a month", ("results/raw/speed",)), "quality": (quality, "The file for the Quality screen", ())}


def flat(x, at: str = "") -> dict:
    return {k: v for a, b in x.items() for k, v in flat(b, f"{at}.{a}" if at else str(a)).items()} if isinstance(x, dict) else {at: x}


def group(k: str, made: dict) -> str:
    """The group a number belongs to: the longest name in front of it."""
    return max((g for g in made if k == g or k.startswith(g + ".")), key=len, default="")


def compare(N: dict, P: dict) -> tuple[dict, list[str], list[str]]:
    """This run and the published numbers: other values, names that are missing here, names that are not published."""
    same = lambda a, b: a == b or isinstance(a, (int, float)) and isinstance(b, (int, float)) and abs(a - b) < 1e-9; return {k: (P[k], N[k]) for k in N if k in P and not same(P[k], N[k])}, [k for k in P if k not in N], [k for k in N if k not in P]


NEAR = 5, .01      # figures, and the share, by which a count may move on another kind of processor. An Apple M processor and the machines of GitHub differ by up to 4 figures


def near(a, b) -> bool:
    """Milaan weighs the readings of a page with probabilities. Processors round the last digit of a probability differently, and where two readings are practically even, that digit decides."""
    if isinstance(a, list) and isinstance(b, list): return len(a) == len(b) and all(map(near, a, b))
    return {type(a), type(b)} <= {int, float} and abs(a - b) <= NEAR[float in (type(a), type(b)) and max(abs(a), abs(b)) <= 1]


def main(words: list[str]) -> int:
    opt = lambda k, d=None: next((w[len(k) + 1:] for w in words if w.startswith(k + "=")), d); only = [s for s in (opt("only") or "").split(",") if s]
    if bad := [w for w in words if w not in ("gpu", "city", "quick", "again", "publish") and "=" not in w] + [s for s in only if s not in STEPS]: print(__doc__); print("not known:", *bad); return 2
    if "gpu" not in words and "city" in words: print("The city bills are only read anew with a running Patram: gpu city"); return 2
    r = Run(words, Path(o).expanduser().resolve() if (o := opt("out")) else None); out = r.out
    if "again" in words and out.exists(): shutil.rmtree(out)
    (out / "logs").mkdir(parents=True, exist_ok=True)
    if r.gpu:
        print(f"== The reader\n   {r.name}, weights and results under {r.who}", flush=True); need = [v for k, v in {"receipts": "cord", "search": "ohr", "languages": "lang", "handwriting": "weather"}.items() if not only or k in only]
        if need:
            print("== The public test sets\n   fetched once, checked and kept in", r.bench, flush=True)
            with open(out / "logs/sets.txt", "w") as r.log: r.do("results/bench/get.py", *need, env={"HF_HUB_DISABLE_PROGRESS_BARS": "1"})
    f = out / "steps.json"; old = load(f) if f.exists() else {}; marks = {s: r.mark(s) for s in STEPS}; done = {s: d for s, d in old.items() if s in STEPS and d.get("mark") == marks[s]}; failed = []      # what rests on another mode, reader, code or input is not taken over, not even into a run of a few steps
    for s, (fn, title, _) in STEPS.items():
        if only and s not in only: continue
        if s in done and s != "quality": print(f"\n== {title}\n   done in an earlier run of this folder ({done[s]['how']})"); continue
        print(f"\n== {title}" + ("\n   the mode, the reader, the code or the files have changed since the earlier run of this folder: run again" if s in old and s not in done else ""), flush=True); t = time.time(); r.made = {}
        with open(out / "logs" / f"{s}.txt", "w") as r.log:
            try:
                n = fn(r)
                if lost := [k for k in flat(n) if not group(k, r.made)]: raise RuntimeError(f"nobody says who read for {lost[:3]}")
            except (Exception, SystemExit) as e: failed.append(s); done.pop(s, None); traceback.print_exc(file=r.log); print(f"   FAILED: {e}\n   everything it said: {out / 'logs' / s}.txt", flush=True); continue
        done[s] = {"mode": r.mode, "mark": marks[s], "how": " and ".join(h for h in (ANEW, AGAIN, QUOTED) if any(h in x for x, _ in r.made.values())) or AGAIN, "seconds": round(time.time() - t), "made": r.made, "numbers": n}; f.write_text(json.dumps(done, indent=1, ensure_ascii=False)); print(f"   {done[s]['how']}, {done[s]['seconds']} s", flush=True)
    N: dict = {}; made: dict = {}
    for s in STEPS: d = done.get(s, {}); N |= d.get("numbers", {}); made |= d.get("made", {})
    N = flat(N); (out / "numbers.json").write_text(json.dumps(N, indent=1, ensure_ascii=False)); off, gone, new = compare(N, load(HERE / "numbers.json") if (HERE / "numbers.json").exists() else {}); far = [k for k, v in off.items() if r.gpu or made[group(k, made)][0] != AGAIN or not near(*v)]; whole = not only and not r.gpu; wrong = []; by: dict = {}; own = {}
    for k in N: g = group(k, made); own[g] = own.get(g, 0) + 1
    for s in STEPS:
        for g, (how, who) in done.get(s, {}).get("made", {}).items(): by.setdefault((s, who, how), []).append(g)
    T = [["# Evaluation run", "", f"{datetime.datetime.now(datetime.timezone.utc):%Y-%m-%d %H:%M} UTC, {r.mode}"]]
    if r.gpu: T[0] += ["", f"Reader: {r.name}. Weights: " + ", ".join(f"{k} {v['sha256'][:12]}" if isinstance(v, dict) else f"{k} {v}" for k, v in r.weights.items()) + "." + (f" Damaged pages and hidden orders{', and the city bills,' if r.city else ''} were read by both copies together; receipts, search, handwriting and languages measure the published copy." if r.name == "both" else "") + ("" if r.city else " The city bills were not read anew in this run (that is `gpu city`).")]
    T += [["", "| Step | How | Seconds | Log |", "|---|---|---|---|", *(f"| {STEPS[s][1]} | {'FAILED' if s in failed else done[s]['how'] if s in done else LEFT} | {done.get(s, {}).get('seconds', '')} | logs/{s}.txt |" for s in STEPS)],
          ["", "| Numbers | How many | Reader | How |", "|---|---|---|---|", *(f"| {', '.join(G)} | {sum(own.get(g, 0) for g in G)} | {who} | {how} |" for (_, who, how), G in by.items())],
          ["", f"{len(N)} numbers, {len(N) - len(off) - len(new)} the same as published, {len(off)} different, {len(new)} not published under this name" + (". Only some steps ran, so what is missing was not looked at." if only else f", {len(gone)} of the published ones not in this run.")]]
    if off and not r.gpu: T.append(["", f"The {len(off)} differ by no more than {NEAR[0]} figures or {NEAR[1] * 100:g} point of a share. That happens on another kind of processor: it rounds the last digit of a probability differently, and where two readings are practically even, that digit decides. The published numbers are confirmed." if not far else f"{len(far)} of the {len(off)} differ by more than another kind of processor explains ({NEAR[0]} figures, {NEAR[1] * 100:g} point of a share): {', '.join(far[:12])}{' ...' if len(far) > 12 else ''}"])
    if off: T.append(["", "| Number | Published | This run |", "|---|---|---|", *(f"| {k} | {a} | {b} |" for k, (a, b) in off.items())])
    if gone and not only: T.append(["", "Published, but not in this run:", *(f"- {k}" for k in gone)])
    if new: T.append(["", "In this run, but not published:", *(f"- {k}" for k in new)])
    if whole:
        from claims import check, patterns
        wrong = check(N=N | {k: a for k, (a, _) in off.items() if k not in far}); T.append(["", f"{len(patterns())} sentences with a result in README.md, docs/RESULTS.md, the paper and the website: " + (f"all of them say what was counted{' and published' if off else ' in this run'}." if not wrong else f"{len(wrong)} say something else, or have no number in this run. Where a text is old, `python results/claims.py write` puts the published numbers in."), *wrong])
    (out / "report.md").write_text("\n".join(l for part in T for l in part) + "\n"); print("\n" + "\n".join(l for part in T[1:] for l in (part if len(part) < 40 else [*part[:30], f"... and {len(part) - 30} more lines in report.md"])) + f"\n\nEverything is in {out}")
    if "publish" in words:
        if failed or only or r.gpu: print("Not published: " + ("the published numbers are those anybody can count again from the saved readings." if r.gpu else "not every step ran.")); return 1
        (HERE / "numbers.json").write_text(json.dumps(N, indent=1, ensure_ascii=False) + "\n"); shutil.copy(out / "quality.json", HERE / "quality.json")
        for f in (out / "city/counts").glob("*.csv*"): shutil.copy(f, CITY / "counts" / f.name)
        for f in ("stress.json", "hidden.json"): shutil.copy(out / f, RAW / f)
        print("results/numbers.json, results/quality.json and results/city/counts are now the numbers of this run")
        return 0
    return int(bool(failed or wrong or not r.gpu and far or whole and (gone or new)))


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
