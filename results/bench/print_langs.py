"""How well are printed pages read in the languages of India? Public text: Belebele passages (Meta, CC BY-SA 4.0), set in Noto type by a browser, photographed at the size of a scanned page, read by Patram.
usage: print_langs.py folder_with_belebele OUT.json [pages per language]      needs MILAAN_PATRAM; the pictures are made by print_langs.mjs"""
import json, os, re, sys, time, unicodedata
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import cv2
from milaan.patram_engine import PatramEngine
from milaan.reader.look import PAGE, Job
D, OUT = Path(sys.argv[1]), Path(sys.argv[2]); P = PatramEngine().patram; R = {}


def norm(t): return re.sub(r"\s+", " ", unicodedata.normalize("NFC", re.sub(r"<[^>]+>|[*#`|]", " ", t)).replace("\u200c", "").replace("\u200d", "")).strip()


def far(a, b):
    """Edit distance."""
    p = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        q = [i]
        for j, y in enumerate(b, 1): q.append(min(p[j] + 1, q[-1] + 1, p[j - 1] + (x != y)))
        p = q
    return p[-1]


F = json.loads((D / "pages.json").read_text()); t = time.time(); J = [Job(cv2.imread(str(D / x["file"])), PAGE, 1500, False) for x in F]; L = P.many(J)
for x, l in zip(F, L):
    a, b = norm(x["text"]), norm(l.text); w = set(re.findall(r"\d[\d.,]*", a)); r = R.setdefault(x["lang"], {"pages": 0, "signs": 0, "wrong": 0, "figures": 0, "figures_found": 0}); r["pages"] += 1; r["signs"] += len(a); r["wrong"] += min(len(a), far(a, b)); r["figures"] += len(w); r["figures_found"] += sum(v in b for v in w)
for k, r in R.items(): r["read_right"] = round(100 * (1 - r["wrong"] / r["signs"]), 1); print(f"{k:10} {r['pages']} pages, {r['read_right']} % of the signs right, figures {r['figures_found']} of {r['figures']}")
OUT.write_text(json.dumps({"seconds": round(time.time() - t, 1), "languages": R, "sample": [{"lang": x["lang"], "text": x["text"][:160], "read": l.text[:160]} for x, l in list(zip(F, L))[::10]]}, ensure_ascii=False, indent=1))
