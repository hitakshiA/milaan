"""Puts every measured number of a release into one file, results/quality.json, which the quality screen and the write-up both read.
usage: python results/build.py        raw/ holds what the test scripts wrote, notes.json what they printed (languages, search, speed)"""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent))
from milaan.types import Chosen, Curve, Damage, Part, Quality, RealFile, TradeOff, Unseen
sys.path.insert(0, str(HERE / "city"))
from table import count

raw = lambda n: json.loads((HERE / "raw" / n).read_text())
NAMES = {"book rows": "Rows of the book", "book totals": "Totals", "book rates": "Rates", "book amounts": "Amounts", "bill": "Lines of the bill"}
DAMAGE = {"copy": "Copy of a copy", "stain": "Stains", "scrawl": "Ticks and stamps over figures", "fold": "Folded, bad light", "blur": "Blurred", "fade": "Faded ink", "small": "Small file"}
BLIND = (("First test", "figures.csv.gz", "blind"), ("Second test, after repairs", "new.csv.gz", "blind2"))


def build() -> Quality:
    t = raw("tier.0.01.json"); R, N = t["rules"], t["figures"]["held"]; score = raw("r4held.score.held.json")["table"]["proof"]; pick = R["looks agree, or proof"]["held"]
    trade = TradeOff(papers=t["receipts"]["held"], figures=N, practice=t["receipts"]["dev"], promise=t["alpha"], curves=[Curve(id=i, name=n, points=R[k]["curve"]) for i, n, k in (("look", "One reading, by confidence", "one look"), ("agree", "All readings agree", "looks agree"), ("proof", "Proof, or all readings agree", "looks agree, or proof"))],
                     proof=Chosen(share=score["share"], error=score["error"], accepted=score["accepted"], wrong=score["wrong"]), chosen=Chosen(share=pick["share"], error=pick["error"], accepted=pick["accepted"], wrong=pick["wrong"]))
    f = raw("real.json"); real = [Part(name=n, figures=f[k]["figures"], right=f[k].get("read right", 0), accepted=f[k].get("accepted", 0), wrong=f[k].get("ACCEPTED WRONG", 0)) for k, n in NAMES.items()]; e = f["everything"]
    D = [r for r in raw("stress.json") if not r["alone"]]; damage = [Damage(name=n, level=int(r["name"][-1]), right=r.get("best guess right", 0) / r["figures"], accepted=r.get("accepted", 0) / r["figures"], wrong=r.get("accepted wrong", 0)) for k, n in DAMAGE.items() for r in D if r["name"].startswith(k)]
    school = next(s for s in json.loads((HERE.parent / "samples" / "samples.json").read_text()) if s["id"] == "school")
    return Quality(trade=trade, real=real, blind=[Unseen(name=n, **count(f, r)) for n, f, r in BLIND], real_file=RealFile(name=school["name"], about=school["about"], pages=school["pages"]), asked=e["figures"] - e.get("accepted", 0) - e.get("not seen", 0), unseen=e.get("not seen", 0), damage=damage, damage_figures=D[0]["figures"], **json.loads((HERE / "notes.json").read_text()))


if __name__ == "__main__":
    (HERE / "quality.json").write_text(json.dumps(json.loads(build().model_dump_json()), ensure_ascii=False, indent=1)); print("results/quality.json written")
