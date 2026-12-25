"""Labelled details on a public test set: VRDU, ad-buy forms (Google Research, KDD 2023; public files of the US broadcasting authority, released "under a Creative Commons license"). Nothing of it was ever used for training.
641 invoices and orders of TV stations in dozens of layouts, printed or scanned. People drew a box around nine details of each: advertiser, agency, product, contract number, flight from and to, gross amount, station, its address.
Milaan is told nothing about these forms. It names the details of the first page by itself, looks at each again, and accepts, asks or says it can't read (milaan/build/facts.py).
usage: vrdu.py pick FOLDER N          first pages of N practice and N held forms as pictures, one folder for each form; then: python results/city/read.py FOLDER OUT
       vrdu.py score OUT out.json [dev|held] [-v]
Truth: the drawn boxes for the nine details; for every other detail the words Google's text recognition found at the same place. What differs is listed with -v and has to be looked up on the picture."""
import collections, gzip, json, os, random, re, sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parents[2])]
from milaan.build.facts import LINES, SURE
from milaan.build.alike import TYPED
from milaan.build.trace import _on
from milaan.reader.facts import UNCLEAR, beside, details, follows, has, lines_of, words
from milaan.types import Box
ROOT = Path(os.environ.get("MILAAN_BENCH", Path.home() / "work/public")) / "bench/vrdu/ad-buy-form/main"; NINE = "advertiser agency contract_num flight_from flight_to gross_amount product property tv_address".split()
one = lambda t: "".join(words(t))


def load() -> dict:
    return {d["filename"]: d for d in map(json.loads, gzip.open(ROOT / "dataset.jsonl.gz", "rt"))}


def pick(out: Path, n: int) -> None:
    import pypdfium2 as pdfium
    D = sorted(load()); random.Random(25).shuffle(D)
    for i, f in enumerate(D[:2 * n]):
        d = out / f"{'dev' if i < n else 'held'}-{i % n:03d}"; d.mkdir(parents=True, exist_ok=True); pdfium.PdfDocument(ROOT / "pdfs" / f)[0].render(scale=200 / 72).to_pil().convert("RGB").save(d / f"x__{Path(f).stem}.png")
    print(2 * n, "forms")


def tokens(d: dict) -> list[tuple[str, float, float, float, float]]:
    """Words of the first page with their places, from the text recognition that comes with the set."""
    T = d["ocr"]["text"]; out = []
    for t in d["ocr"]["pages"][0].get("tokens", []):
        l = t["layout"]; S = l.get("text_anchor", {}).get("text_segments", []); V = l["bounding_poly"].get("normalized_vertices") or []
        if V: out.append(("".join(T[int(s.get("start_index", 0)):int(s["end_index"])] for s in S), min(v.get("x", 0) for v in V), min(v.get("y", 0) for v in V), max(v.get("x", 0) for v in V), max(v.get("y", 0) for v in V)))
    return out


def at(T, b, grow=.004) -> str:
    return "".join(t for t, x0, y0, x1, y1 in T if b["x0"] - grow < (x0 + x1) / 2 < b["x1"] + grow and b["y0"] - grow < (y0 + y1) / 2 < b["y1"] + grow)


def signs(x: dict) -> list[dict]:
    """Every detail the form answer names, with what the other looks say about it."""
    R = x["reads"]; F = next((r for r in R if r["kind"] == "facts"), None); page = next((r["text"] for r in R if r["kind"] == "page"), ""); out = []
    for label, said in details(F["text"])[1] if F else []:
        d = dict(label=label, said=said, unclear=bool(UNCLEAR.match(said)), box=None, whole=follows(label, said, page), page=has(said, page) > .99, line=False, tied=False, hand=True, sure=0.); out.append(d)
        Q = [r for r in R if r["kind"] in LINES and r["finish"] != "error" and (r["kind"] != "fact" or r.get("said") == said)]; L = [] if d["unclear"] else lines_of(said, Q, label)
        if not L: continue
        B = [r["box"] for r in L]; lean = [r["lean"] for r in R if r["kind"] == "written" and any(_on(Box(**r["box"]), Box(**b)) > .5 for b in B)]; join = " ".join(r["text"] for r in sorted(L, key=lambda r: (r["box"]["y0"], r["box"]["x0"])))
        d |= dict(box=dict(x0=min(b["x0"] for b in B), y0=min(b["y0"] for b in B), x1=max(b["x1"] for b in B), y1=max(b["y1"] for b in B)), line=all(has(said, r["text"]) > .99 for r in L) if all(b == B[0] for b in B) else has(said, join) > .99, tied=any(beside(label, b, Q) for b in B) > 0, hand=not lean or max(lean) > TYPED, sure=min(r["candidates"][0]["p"] if r.get("candidates") else r.get("sure") or 0. for r in L))
    return out


def score(run: Path, out: str, part: str, verbose: bool) -> None:
    D = {Path(k).stem: v for k, v in load().items()}; rows, nine, forms = [], collections.defaultdict(collections.Counter), 0
    for j in sorted(run.glob(f"{part}-*")):
        f = next(iter(sorted(j.glob("page.*.json"))), None)
        if not f: continue
        x = json.loads(f.read_text()); name = Path(x["file"].split("__")[-1]).stem; d = D[name]; T = tokens(d); S = signs(x); forms += 1
        for s in S:
            s |= dict(form=j.name, ok=None if s["unclear"] else bool(s["box"]) and one(s["said"]) in one(at(T, s["box"])), there=at(T, s["box"]).strip()[:90] if s["box"] else "")
            s["accept"] = s["whole"] and s["line"] and s["tied"] and not s["hand"] and s["sure"] >= SURE; rows.append(s)
        for a in d["annotations"]:
            if a[0] not in NINE: continue
            V = {one(v[0]) for v in a[1] if v[1][0] == 0}
            if not V: continue
            c = nine[a[0]]; hit = [s for s in S if one(s["said"]) in V or any(v and v in one(s["said"]) and len(v) > 3 for v in V)]; c["forms"] += 1; c["named"] += bool(hit); c["accepted"] += any(s["accept"] for s in hit)
    N = [r for r in rows if not r["unclear"]]; A = [r for r in N if r["accept"]]; curve = []
    G = [r for r in N if r["whole"] and r["line"] and r["tied"] and not r["hand"]]
    for bar in (0, .3, .5, .6, .7, .8, .9, .95, .98):
        a = [r for r in G if r["sure"] >= bar]; curve.append((bar, len(a), sum(not r["ok"] for r in a)))
    res = dict(part=part, forms=forms, details=len(rows), unclear=sum(r["unclear"] for r in rows), right=sum(bool(r["ok"]) for r in N), accepted=len(A), differ=sum(not r["ok"] for r in A), form_alone_differ=sum(not r["ok"] for r in N), bars=curve, nine={k: dict(v) for k, v in nine.items()})
    print(json.dumps(res, indent=1)); Path(out).write_text(json.dumps(res | {"rows": rows}, ensure_ascii=False))
    if verbose:
        for r in G:
            if not r["ok"]: print(r["form"], "|", r["label"], "|", r["said"], "| there:", r["there"].replace("\n", " "), "|", round(r["sure"], 2), r["box"])


if __name__ == "__main__":
    a = sys.argv[1:]; v = "-v" in a; a = [x for x in a if x != "-v"]
    if a[0] == "pick": pick(Path(a[1]).expanduser(), int(a[2]))
    else: score(Path(a[1]).expanduser(), a[2], a[3] if len(a) > 3 else "dev", v)
