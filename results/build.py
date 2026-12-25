"""Puts every measured number the Quality screen shows into one file, quality.json. A step of results/evaluate.py.
usage: python results/build.py RUN        RUN: the folder of an evaluation run. raw/stress.json holds the test with damaged pages, notes.json what the tests of languages, search and speed printed"""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent))
from milaan.types import Chosen, Curve, Damage, Part, Quality, RealFile, TradeOff, Unseen
sys.path.insert(0, str(HERE / "city"))
from table import COUNTS, count, rows

load = lambda f: json.loads(f.read_text())
NAMES = {"book rows": "Rows of the book", "book totals": "Totals", "book rates": "Rates", "book amounts": "Amounts", "bill": "Lines of the bill"}
DAMAGE = {"copy": "Copy of a copy", "stain": "Stains", "scrawl": "Ticks and stamps over figures", "fold": "Folded, bad light", "blur": "Blurred", "fade": "Faded ink", "small": "Small file"}
BLIND = (("First test", "first", "blind"), ("Second test, after repairs", "second", "blind"), ("Third test, two readers", "third", "both"))


def build(run: Path) -> Quality:
    t = load(run / "tier.0.01.json"); R, N = t["rules"], t["figures"]["held"]; score = load(run / "score.held.json")["table"]["proof"]; city = c if (c := run / "city/counts").exists() else COUNTS; pick = R["looks agree, or proof"]["held"]
    trade = TradeOff(papers=t["receipts"]["held"], figures=N, practice=t["receipts"]["dev"], promise=t["alpha"], curves=[Curve(id=i, name=n, points=R[k]["curve"]) for i, n, k in (("look", "One reading, by confidence", "one look"), ("agree", "All readings agree", "looks agree"), ("proof", "Proof, or all readings agree", "looks agree, or proof"))],
                     proof=Chosen(share=score["share"], error=score["error"], accepted=score["accepted"], wrong=score["wrong"]), chosen=Chosen(share=pick["share"], error=pick["error"], accepted=pick["accepted"], wrong=pick["wrong"]))
    f = load(run / "real.json"); real = [Part(name=n, figures=f[k]["figures"], right=f[k].get("read right", 0), accepted=f[k].get("accepted", 0), wrong=f[k].get("ACCEPTED WRONG", 0)) for k, n in NAMES.items()]; e = f["everything"]
    D = [r for r in load(HERE / "raw/stress.json") if not r["alone"]]; damage = [Damage(name=n, level=int(r["name"][-1]), right=r.get("best guess right", 0) / r["figures"], accepted=r.get("accepted", 0) / r["figures"], wrong=len(r["wrong"])) for k, n in DAMAGE.items() for r in D if r["name"].startswith(k)]
    school = next(s for s in json.loads((HERE.parent / "samples" / "samples.json").read_text()) if s["id"] == "school")
    return Quality(trade=trade, real=real, blind=[Unseen(name=n, **count(s, r, city)) for n, s, r in BLIND if rows(city / f"{s}.csv.gz")], real_file=RealFile(name=school["name"], about=school["about"], pages=school["pages"]), asked=e["figures"] - e.get("accepted", 0) - e.get("not seen", 0), unseen=e.get("not seen", 0), damage=damage, damage_figures=D[0]["figures"], **json.loads((HERE / "notes.json").read_text()))


if __name__ == "__main__":
    if len(sys.argv) != 2: raise SystemExit(__doc__)
    to = Path(sys.argv[1]) / "quality.json"; to.write_text(json.dumps(json.loads(build(Path(sys.argv[1])).model_dump_json()), ensure_ascii=False, indent=1)); print(to)
