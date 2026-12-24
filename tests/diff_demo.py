"""Where our checks differ from the checks on perfect figures, after a person has answered every open figure with the truth. usage: diff_demo.py folder_of_reads project"""
import collections, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1])); sys.path.insert(0, str(Path(__file__).parent))
from score_demo import load, match, projects
from milaan import rules
from milaan.build import assemble
from milaan.engine import PersonAnswer
from milaan.types import Paper

if __name__ == "__main__":
    got = load(sys.argv[1]); q = next(x for x in projects() if x["id"] == sys.argv[2]); ids = [i for p in q["papers"] for i in p["page_ids"] if i in got]; back = {got[i][0].id: i for i in ids}; make = lambda A: assemble(q["id"], q["pack"], [got[i][0] for i in ids], [got[i][1] for i in ids], A); P = make([])
    for p in P:
        if p.kind.value == "measurement_book":
            print("book", [(back[i], n) for i, n in zip(p.page_ids, p.page_numbers)])
    A = [PersonAnswer(figure_id=f.id, text=t, who="clerk", at="1") for _, _, _, t, f in match(q, P, back) if f is not None and f.state.value != "accept"]; P = make(A); O = rules.check(q["pack"], P); T = rules.check(q["pack"], [Paper(**p) for p in q["papers"]]); M = rules.money(T)
    print({k: (str(v), "key", str(M[k])) for k, v in rules.money(O).items()}); key = lambda O, c: (c.rule, next((l.item_no for l in O.lines if l.id == c.line_id), "-"), c.result.value, str(c.rupees)); sig = lambda O: collections.Counter(key(O, c) for c in O.checks if c.result.value not in ("pass", "note")); a, b = sig(O), sig(T)
    for word, d, o in (("ours only", a - b, O), ("key only", b - a, T)):
        print(word)
        for x, n in d.items():
            c = next(c for c in o.checks if key(o, c) == x); print("  ", *x, "times", n, "|", c.title, c.steps[-3:])
