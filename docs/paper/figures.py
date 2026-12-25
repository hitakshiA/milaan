"""Writes curves.tex for figure 2 from results/quality.json, so that no point of a curve is typed.   usage: python docs/paper/figures.py"""
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent; q = json.loads((HERE.parents[1] / "results/quality.json").read_text()); t = q["trade"]; out = []
for c in t["curves"]: out.append(f"\\def\\curve{c['id']}{{" + " ".join(f"({100 * x:.2f},{100 * y:.3f})" for x, y in c["points"]) + "}")
for n in ("proof", "chosen"): out.append(f"\\def\\at{n}{{({100 * t[n]['share']:.2f},{100 * t[n]['error']:.3f})}}")
for i, b in enumerate(q["blind"]):
    n, k = b["figures"], "AB"[i]; good = b["accepted"] - b["wrong"]; shown = n - b["unseen"]; parts = {"good": good, "bad": b["wrong"], "asked": b["right"] - good, "miss": shown - b["right"] - b["wrong"], "unseen": b["unseen"]}; assert sum(parts.values()) == n
    for name, v in parts.items(): out.append(f"\\def\\{name}{k}{{{100 * v / n:.2f}}}")
(HERE / "curves.tex").write_text("\n".join(out) + "\n"); print("curves.tex written")
