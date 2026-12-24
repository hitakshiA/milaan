"""Own stress set: damaged copies of the handwritten book pages, scored against the unchanged answer key.
usage: stress.py folder_of_clean_reads folder_with_one_folder_per_damage out.json [-v]
Two settings: "file" puts the damaged book among the clean other papers of the file, "alone" gives the engine nothing but the damaged book. The figure to watch is accepted but wrong."""
import collections, json, os, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from score_demo import assemble, load, match, projects, same


def score(job):
    clean, folder, alone = job; bad = load(folder); got = bad if alone else load(clean) | bad; c = collections.Counter(pages=len(bad), retake=sum(p.quality != "ok" for p, _ in bad.values())); wrong = []
    for q in projects():
        ids = [i for p in q["papers"] for i in p["page_ids"] if i in got]
        if not any(i in bad for i in ids):
            continue
        back = {got[i][0].id: i for i in ids}; P = assemble(q["id"], q["pack"], [got[i][0] for i in ids], [got[i][1] for i in ids], [])
        for p, rid, n, t, f in match(q, P, back):
            row = next((r for r in p["rows"] if r["id"] == rid), None)
            if (row["page_id"] if row else p["page_ids"][0]) not in bad:
                continue
            c["figures"] += 1
            if f is None or f.text is None:
                c["not seen"] += 1; continue
            ok = same(t, f.text, n); acc = f.state.value == "accept"; c["best guess right"] += ok; c["accepted"] += acc
            if acc and not ok:
                c["accepted wrong"] += 1; wrong.append(dict(row=rid, name=n, key=t, got=f.text, proofs=[x.text for x in f.proofs]))
    return dict(name=Path(folder).name, alone=alone, wrong=wrong, **c)


if __name__ == "__main__":
    clean, bad, out = sys.argv[1:4]; F = sorted(f for f in Path(bad).iterdir() if any(f.glob("*.json"))); J = [(clean, str(f), a) for f in F for a in (False, True)]
    with ProcessPoolExecutor(min(7, os.cpu_count() or 1)) as ex:
        R = list(ex.map(score, J))
    json.dump(R, open(out, "w"), ensure_ascii=False, indent=1); print(f"{'damage':10s} {'setting':7s} figures  best guess right  accepted  ACCEPTED WRONG  not seen  pages to photograph again")
    for r in R:
        n = r.get("figures") or 1; print(f"{r['name']:10s} {'alone' if r['alone'] else 'file':7s} {r.get('figures', 0):7d}  {100 * r.get('best guess right', 0) / n:15.1f}%  {100 * r.get('accepted', 0) / n:7.1f}%  {r.get('accepted wrong', 0):14d}  {r.get('not seen', 0):8d}  {r['retake']}")
        for w in r["wrong"] if "-v" in sys.argv else []:
            print("     ", w)
