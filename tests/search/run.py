"""How good is the search on the demo files? usage: run.py folder_of_reads [helpers=http://127.0.0.1:8101] [-v] [all]
right page = the first page shown is one that holds the answer; said = the answer itself is in the reply; refused = asked for something that is not there and told so."""
import collections, json, re, sys, time
from pathlib import Path
HERE = Path(__file__).parent; sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
from score_demo import ROOT, load
from milaan.build import assemble
from milaan.find import Search
from milaan.types import Answer

flat = lambda t: re.sub(r"[\s,]", "", t or "").lower()


def holds(a: Answer, say: str) -> bool:
    t = flat(a.text) + "|" + flat(a.found[0].quote if a.found else "")
    return any(re.search(r"(?<!\d)" + re.escape(flat(s)) + r"(?!\d)", t) or (s.endswith(".00") and re.search(r"(?<![\d.])" + re.escape(flat(s)[:-3]) + r"(?![\d.])", t)) for s in say.split("|"))


def answers(folder: str, helpers: str = ""):
    got = load(folder); back = {p.id: k for k, (p, _) in got.items()}; E = Search(helpers); Q = json.load(open(HERE / "questions.json")); D = {}
    for q in json.load(open(ROOT / "demo/perfect.json"))["projects"]:
        I = [i for p in q["papers"] for i in p["page_ids"] if i in got]; R = [got[i][1] for i in I]; D[q["id"]] = (assemble(q["id"], q["pack"], [got[i][0] for i in I], R, []), R)
    for q in Q:
        P, R = D[q["project"]]; t = time.time(); a = E.ask(P, R, q["q"]); yield q, a, back, time.time() - t


def main():
    A = [a for a in sys.argv[1:] if "=" not in a and a not in ("-v", "all")]; helpers = next((a[8:] for a in sys.argv if a.startswith("helpers=")), ""); T = collections.defaultdict(collections.Counter); S = []
    for q, a, back, s in answers(A[0], helpers):
        S.append(s); g = "held" if q["held"] else "open"
        if q["none"]:
            ok = a.not_found; T[g, "none", q["lang"]].update(n=1, right=ok); note = "" if ok else "SAID SOMETHING"
        else:
            page = bool(a.found) and any(back[a.found[0].page_id].startswith(p) for p in q["page"]); said = page and holds(a, q["say"]); T[g, "there", q["lang"]].update(n=1, right=page and not a.not_found, said=said and not a.not_found, lost=a.not_found)
            note = "" if said and not a.not_found else "LOST" if a.not_found else "wrong page" if not page else "page right, not said"
        if note and "-v" in sys.argv and ("all" in sys.argv or not q["held"]):
            print(f"{note:21s}{q['lang']:9s}{q['q'][:70]:71s}-> {a.text[:110]} | want {q['say']} {q['page']} got {[back[f.page_id] for f in a.found[:2]]}")
    s = lambda C, w: sum(c[w] for c in C)
    for g in ("open", "held"):
        n = [(k, c) for k, c in sorted(T.items()) if k[0] == g]; there = [c for k, c in n if k[1] == "there"]; none = [c for k, c in n if k[1] == "none"]
        print(f"{g}: page right {s(there, 'right')}/{s(there, 'n')}, answer said {s(there, 'said')}, told 'not found' by mistake {s(there, 'lost')}; not in the file: refused {s(none, 'right')}/{s(none, 'n')} |", "  ".join(f"{k[2]} {k[1]} {c['said'] if k[1] == 'there' else c['right']}/{c['n']}" for k, c in n))
    S.sort(); print(f"seconds per question: middle {S[len(S) // 2]:.3f}, slowest {S[-1]:.2f}")


if __name__ == "__main__":
    main()
