"""Item headings of the measurement books: what each look says, beside the words of the agreement. usage: heads_demo.py folder_of_reads project"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1])); sys.path.insert(0, str(Path(__file__).parent))
from score_demo import load, projects
from milaan.build import assemble
from milaan.build.sort import group
from milaan.build.view import View, tidy
from milaan.build import rows as B
from milaan.links import alike
from milaan.types import PaperKind as K

if __name__ == "__main__":
    got = load(sys.argv[1]); q = next(x for x in projects() if x["id"] == sys.argv[2]); ids = [i for p in q["papers"] for i in p["page_ids"] if i in got]; V = [View(got[i][0], got[i][1].reads) for i in ids]; back = {got[i][0].id: i for i in ids}; G = group(V); known = {}
    for g in G:
        if g.kind != K.MEASUREMENT_BOOK:
            for d in B.lists(g)[0]:
                if d.kind in ("rate_line", "bill_line") and d.item and d.words:
                    known.setdefault(d.item, []).append(d.words)
    for k, w in known.items():
        print(k, w)
    for g in G:
        if g.kind == K.MEASUREMENT_BOOK:
            for v in g.views:
                for ti, t in enumerate(v.sheets):
                    for r in range(t.head, len(t.rows)):
                        L = {}
                        for b, k in zip(t.boxes[r], t.roles):
                            if k in ("description", None, "item_no"):
                                for l in b.looks:
                                    L.setdefault(l["view"], []).append(tidy(l["text"]))
                        W = {k: " ".join(x) for k, x in L.items()}
                        if any(B._item(w, True) for w in W.values()):
                            print(back[v.page.id], r, W, [(k, max(round(alike(w, x) or 0, 2) for x in known[k] for w in W.values())) for k in known])
