"""Writes curves.tex for figure 2 from results/quality.json, so that no point of a curve is typed.   usage: python docs/paper/figures.py"""
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent; load = lambda f: json.loads((HERE.parents[1] / "results" / f).read_text()); t = load("quality.json")["trade"]; N = load("numbers.json"); out = []
for c in t["curves"]: out.append(f"\\def\\curve{c['id']}{{" + " ".join(f"({100 * x:.2f},{100 * y:.3f})" for x, y in c["points"]) + "}")
for n in ("proof", "chosen"): out.append(f"\\def\\at{n}{{({100 * t[n]['share']:.2f},{100 * t[n]['error']:.3f})}}")
for k, run in (("A", "first.blind"), ("B", "second.blind"), ("C", "third.both")):
    n, right, accepted, bad, unseen = (int(N[f"city.{run}.{x}"]) for x in ("figures", "right", "accepted", "wrong_in_key", "unseen")); good = accepted - bad; parts = {"good": good, "bad": bad, "asked": right - good, "miss": n - unseen - right - bad, "unseen": unseen}; assert sum(parts.values()) == n
    for name, v in parts.items(): out.append(f"\\def\\{name}{k}{{{100 * v / n:.2f}}}")
(HERE / "curves.tex").write_text("\n".join(out) + "\n"); print("curves.tex written")
