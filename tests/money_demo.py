"""The whole way without the server: saved readings -> papers -> rules -> money, next to the answer key. usage: money_demo.py folder_of_reads [-v]"""
import collections, json, sys
from decimal import Decimal
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1])); sys.path.insert(0, str(Path(__file__).parent))
from score_demo import ROOT, load, match, projects, same
from milaan import rules
from milaan.build import assemble
from milaan.engine import PersonAnswer

if __name__ == "__main__":
    got = load(sys.argv[1]); v = "-v" in sys.argv; KEY = json.load(open(ROOT / "demo/key/key.json"))["totals"]; V = ROOT / "demo/key/village.json"; only = [a for a in sys.argv[2:] if a != "-v"]
    if V.exists():
        k = json.load(open(V))["money"]; KEY["village"] = {"claimed": k["claimed"], "payable": k["payable"], "held": str(sum(map(Decimal, k["held"].values()))), "waiting": k["waiting"]}
    for q in projects():
        if only and q["id"] not in only or not any(i in got for p in q["papers"] for i in p["page_ids"]):
            continue
        ids = [i for p in q["papers"] for i in p["page_ids"] if i in got]; P = assemble(q["id"], q["pack"], [got[i][0] for i in ids], [got[i][1] for i in ids], []); O = rules.check(q["pack"], P); m = rules.money(O); Q = rules.questions(P, O)
        print(q["id"], {k: (str(m[k]), "key", KEY[q["id"]][k]) for k in ("claimed", "payable", "held", "waiting")}); print("  lines", dict(collections.Counter(l.result.value for l in O.lines)), "checks", dict(collections.Counter(c.result.value for c in O.checks)), "questions", len(Q), "checklist", [(c.kind.value, c.state) for c in O.checklist if c.state != "present"])
        for l in O.lines:
            print("   ", l.item_no, l.description[:38].ljust(38), l.result.value.ljust(12), l.claimed_amount, l.payable_amount, l.waiting_amount, "|", l.reason[:150])
        if v:
            for c in O.checks:
                if c.result.value in ("ask", "cannot_check"):
                    print("      ", c.rule, c.line_id, c.result.value, c.title, c.steps[-2:])
        # a person answers, best question first, with what the ink really says
        back = {p.id: k for k, (p, _) in got.items()}; A = []; asked = collections.Counter(); n = 0; done = set()
        while n < 400:
            Q = [x for x in Q if x.figure_id not in done]
            if not Q:
                break
            x = Q[0]; F = {f.id: t for _, _, _, t, f in match(q, P, back) if f is not None}; n += 1; done.add(x.figure_id); fig = next(f for p in P for f in [*p.fields.values(), *(f for r in p.rows for f in r.figures.values())] if f.id == x.figure_id); asked[fig.field] += 1; ids_ = rules.page_question_figures(P, x.id) if x.id.startswith("page:") else [x.figure_id]
            for i in ids_:
                A.append(PersonAnswer(figure_id=i, text=F.get(i, fig.text if i == x.figure_id else None), who="clerk", at=f"{n:04d}")); done.add(i)
            if v:
                print("    ?", n, fig.field, x.figure_id, repr(F.get(x.figure_id)), x.rupees, x.settles, x.text[:80])
            P = assemble(q["id"], q["pack"], [got[i][0] for i in ids], [got[i][1] for i in ids], A); O = rules.check(q["pack"], P); Q = rules.questions(P, O)
        m = rules.money(O); print("  after", n, "questions", dict(asked), {k: (str(m[k]), "ok" if str(m[k]) == KEY[q["id"]][k] else "KEY " + KEY[q["id"]][k]) for k in m if k in KEY[q["id"]]}); print("  ", [(l.item_no, l.result.value, str(l.payable_amount), l.reason[:90]) for l in O.lines])
