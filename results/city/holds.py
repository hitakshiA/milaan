"""Every hold of every run, with a verdict from the paper. A hold says that two papers of one bill do not agree; money is held on it. One that the papers do not support is a failure of the test, however small.
usage: holds.py list TO.json name=RUN [name=RUN ...]      every hold once, with the runs that made it. RUN/<job>/build.json comes from rebuild.py with `keep`
       holds.py draw TO.json FOLDER RUN [RUN ...]             the pages a hold speaks of, with a ring around each figure, for the two readers who look it up. The pages lie in the first RUN that has them
       holds.py judge TO.json holds.tsv EYE1.tsv EYE2.tsv [LAST.tsv]      EYE: number, yes or no for "do the papers disagree as the hold says", and what the papers say. LAST settles where they differ
       holds.py count                                         prints keys/SET/holds.tsv of all sets"""
from __future__ import annotations
import csv, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; HEAD = ["n", "job", "rule", "item", "rupees", "says", "runs", "supported", "the papers say"]


def figures(b: dict) -> dict[str, tuple[dict, dict]]:
    return {f["id"]: (r, f) for p in b["papers"] for r in p["rows"] for f in (r["figures"].values() if isinstance(r["figures"], dict) else r["figures"])}


def collect(to: Path, runs: dict[str, Path]) -> None:
    out: list[dict] = []
    for name, run in runs.items():
        for f in sorted(run.glob("*/build.json")):
            b = json.loads(f.read_text()); F = figures(b); lines = {l["id"]: l for l in b["out"]["lines"]}
            for c in b["out"]["checks"]:
                if c["result"] != "hold": continue
                item = (lines.get(c["line_id"]) or {}).get("item_no") or next((r.get("item_no") for i in c["figures"] if i in F and (r := F[i][0]).get("item_no")), ""); says = c["title"] + ". " + " ".join(c["steps"])
                e = next((e for e in out if (e["job"], e["rule"], e["item"], e["says"]) == (b["job"], c["rule"], item, says)), None)
                if e is None: e = {"job": b["job"], "rule": c["rule"], "item": item, "rupees": c["rupees"], "says": says, "runs": [], "places": [{"page": F[i][0]["page_id"], "file": b["files"].get(F[i][0]["page_id"], ""), "field": F[i][1]["field"], "read": F[i][1]["text"], "box": F[i][1].get("box")} for i in c["figures"] if i in F]}; out.append(e)
                if name not in e["runs"]: e["runs"].append(name)
    out.sort(key=lambda e: (e["job"], e["item"]))
    for i, e in enumerate(out, 1): e["n"] = i
    to.write_text(json.dumps(out, ensure_ascii=False, indent=1)); print(len(out), "holds,", {n: sum(n in e["runs"] for e in out) for n in runs})


def draw(what: Path, folder: Path, runs: list[Path]) -> None:
    from PIL import Image, ImageDraw, ImageFont
    folder.mkdir(parents=True, exist_ok=True)
    for e in json.loads(what.read_text()):
        for k, page in enumerate(dict.fromkeys(p["page"] for p in e["places"]), 1):
            f = next((p for r in runs if (p := r / e["job"] / "pages" / f"{page}.jpg").exists()), None)
            if f is None: print(e["n"], page, "has no picture here"); continue
            im = Image.open(f).convert("RGB"); W, H = im.size; d = ImageDraw.Draw(im); t = max(3, W // 500); font = ImageFont.load_default(size=max(20, W // 50))
            for p in e["places"]:
                if p["page"] == page and (b := p["box"]): d.rectangle((b["x0"] * W - 2 * t, b["y0"] * H - 2 * t, b["x1"] * W + 2 * t, b["y1"] * H + 2 * t), outline=(220, 30, 30), width=t); d.text((b["x1"] * W + 3 * t, b["y0"] * H - 2 * t), p["field"], fill=(220, 30, 30), font=font)
            im.thumbnail((2200, 2200)); im.save(folder / f"{e['n']:02d}_{e['job']}_{k}.jpg", quality=88)


def judge(what: Path, to: Path, eyes: list[Path]) -> None:
    typed = lambda p: {int(a[0]): (a[1].strip().lower().startswith("y"), a[2].strip() if len(a) > 2 else "") for l in p.read_text().splitlines() if l[:1].isdigit() and len(a := l.split("\t")) > 1}
    A, B, *C = map(typed, eyes); L = C[0] if C else {}; E = json.loads(what.read_text()); open_ = [e["n"] for e in E if e["n"] not in L and (e["n"] not in A or e["n"] not in B or A[e["n"]][0] != B[e["n"]][0])]
    if open_: raise SystemExit(f"the two readers differ on {open_}; settle them in a third file")
    with to.open("w", newline="") as o:
        w = csv.writer(o, delimiter="\t", lineterminator="\n"); w.writerow(HEAD)
        for e in E: v = L.get(e["n"]) or A[e["n"]]; w.writerow([e["n"], e["job"], e["rule"], e["item"], e["rupees"], e["says"], ",".join(e["runs"]), "yes" if v[0] else "no", v[1] or B.get(e["n"], ("", ""))[1]])


def count(folder: Path = HERE / "keys") -> dict:
    """{set: {run: {holds, supported, rupees, rupees_supported}}}"""
    N: dict = {}
    for f in sorted(folder.glob("*/holds.tsv")):
        for r in csv.DictReader(f.open(), delimiter="\t"):
            for k in filter(None, r["runs"].split(",")):
                c = N.setdefault(f.parent.name, {}).setdefault(k, {"holds": 0, "supported": 0, "rupees": 0., "rupees_supported": 0.}); yes = r["supported"] == "yes"; m = float(r["rupees"] or 0); c["holds"] += 1; c["supported"] += yes; c["rupees"] = round(c["rupees"] + m, 2); c["rupees_supported"] = round(c["rupees_supported"] + m * yes, 2)
    return N


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["list"]: collect(Path(a[1]), {(p := x.split("=", 1))[0]: Path(p[1]).expanduser() for x in a[2:]})
    elif a[:1] == ["draw"]: draw(Path(a[1]), Path(a[2]), [Path(x).expanduser() for x in a[3:]])
    elif a[:1] == ["judge"]: judge(Path(a[1]), Path(a[2]), [Path(x) for x in a[3:]])
    elif a[:1] == ["count"]: print(json.dumps(count(), indent=1))
    else: raise SystemExit(__doc__)
