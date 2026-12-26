"""What is settled once a person has answered Milaan's questions on the real school file. Nobody is asked: the answers come from the key that was typed from the pictures.
usage: python tests/with_person.py [out=FILE] [at_once=10]      no graphics card, no server
The questions are taken in the order in which the screen shows them. A figure the key does not hold is answered with "cannot say", and the question stays open. Page questions count as one."""
import collections, json, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).parents[1]; sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
from milaan import rules, samples
from milaan.engine import PersonAnswer
from milaan.saved_engine import SavedEngine
from score_real import score
from score_samples import pages

if __name__ == "__main__":
    opt = lambda k, d: next((a[len(k) + 1:] for a in sys.argv if a.startswith(k + "=")), d); step = int(opt("at_once", 10)); s = next(x for x in samples.listed() if x["id"] == "school"); E = SavedEngine(); A, done, n, no, trail = [], set(), 0, 0, []
    with tempfile.TemporaryDirectory() as d:
        P = pages(s, E, d); ids, reads = [p for _, p in P], [E.read(p) for _, p in P]
        while True:
            papers = E.assemble("school", s["pack"], ids, reads, A); O = rules.check(s["pack"], papers); K = {}; T = score([json.loads(p.model_dump_json()) for p in papers], tell=K); m = rules.money(O)
            wrong = sum(c.get("ACCEPTED WRONG", 0) for g, c in T.items() if g not in ("rows", "beside")); trail.append({"answered": n, "cannot_say": no, **{k: float(m[k]) for k in ("claimed", "payable", "held", "waiting", "waiting_paper")}, "lines": dict(collections.Counter(l.result.value for l in O.lines)), "wrong": wrong}); print(trail[-1], flush=True)
            Q = [q for q in rules.questions(papers, O) if q.figure_id not in done][:step]
            if not Q: break
            for q in Q:
                F = rules.page_question_figures(papers, q.id) if q.id.startswith("page:") else [q.figure_id]; done |= {q.figure_id, *F}; say = {f: K[f] for f in F if f in K}
                if say: n += 1; A += [PersonAnswer(figure_id=f, text=t, who="clerk", at=f"{n:04d}") for f, t in say.items()]
                else: no += 1
    if to := opt("out", None): Path(to).write_text(json.dumps(trail, indent=1))
