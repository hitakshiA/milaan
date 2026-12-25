"""Scores every sample file against its answer key, from the saved readings, through the whole engine. No graphics card, no server.
usage: python tests/score_samples.py [out=FOLDER] [-v]      writes real.json (the real school file), drawn.json (the invented files) and school.build.json (its papers, figure by figure)
       python tests/score_samples.py keep                   writes down how the pages of the real file stand after straightening, so that it can be scored where its papers are not at hand
The key of the real file was typed by eye from the pictures (demo/real/school.key.txt). The keys of the invented files are exact, because we drew them."""
import collections, gzip, json, sys, tempfile, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
ROOT = Path(__file__).parents[1]; sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
from milaan import samples
from milaan.rules.run import money
from milaan.saved_engine import SavedEngine
from milaan.types import Page

NAMES = ("figures", "read right", "accepted", "ACCEPTED WRONG", "wrong, but asked", "not seen")


def pages(s: dict, E: SavedEngine, d: str) -> list[tuple[str, Page]]:
    """From the papers when they are here. The papers of the real file stay with the city; without them the pages are taken as they stood after straightening. The readings are the same."""
    if got := samples.papers(s["id"]): return [(n, p) for n, data in got[1] for p in E.prepare(f"p{abs(hash(n)) % 10 ** 6}", n, data, d)]
    return [(x["file"], Page(**x["page"])) for x in json.loads(gzip.decompress(kept(s["id"]).read_bytes()))]


kept = lambda sample: ROOT / f"demo/real/{sample}.pages.json.gz"


def one(sample: str, verbose: bool, to: Path | None = None):
    s = next(x for x in samples.listed() if x["id"] == sample); E = SavedEngine(); t = time.time()
    with tempfile.TemporaryDirectory() as d:
        P = pages(s, E, d); R = [E.read(p) for _, p in P]; papers = E.assemble(sample, s["pack"], [p for _, p in P], R, []); out = E.check(s["pack"], papers)
        if s["real"]:
            from score_real import score
            L = [json.loads(p.model_dump_json()) for p in papers]; T = score(L, verbose); (to / f"{sample}.build.json").write_text(json.dumps({"papers": L}, ensure_ascii=False)) if to else None; T["everything"] = sum((c for g, c in T.items() if g not in ("rows", "beside")), collections.Counter()); b = T["beside"]; print(f"{sample}: {b['accepted']} more figures of the book and the bill are accepted and not in the key. Looked up on the paper: {b['right']} right, {b['ACCEPTED WRONG']} wrong, {b['OTHER HEADING']} right but taken for another kind of figure, not looked at {b['not looked at']}, not readable by eye {b['unreadable']}")
        else:
            from score_demo import load_manifest, match, projects, same
            M = load_manifest(); back = {p.id: M[n, p.number] for n, p in P if (n, p.number) in M}; T = {"everything": (c := collections.Counter())}
            for q in projects():
                if not any(i in back.values() for x in q["papers"] for i in x["page_ids"]):
                    continue
                for _, rid, n, t0, f in match(q, papers, back):
                    c["figures"] += 1
                    if f is None or f.text is None:
                        c["not seen"] += 1; continue
                    ok = bool(same(t0, f.text, n)); acc = f.state.value == "accept"; c["read right"] += ok; c["accepted"] += acc; c["ACCEPTED WRONG"] += acc and not ok; c["wrong, but asked"] += not acc and not ok
                    if verbose and not ok: print("   ", "ACCEPTED WRONG" if acc else "wrong, asked", rid, n, "ink", t0, "we", f.text)
    return sample, {g: dict(c) for g, c in T.items()}, {k: str(v) for k, v in money(out).items()}, len(P), round(time.time() - t, 1)


if __name__ == "__main__":
    v = "-v" in sys.argv; to = Path(next((a[4:] for a in sys.argv if a.startswith("out=")), ROOT / "results/out/latest")); L = samples.listed(); to.mkdir(parents=True, exist_ok=True)
    if "keep" in sys.argv:
        for s in (s for s in L if s["real"]):
            with tempfile.TemporaryDirectory() as d: kept(s["id"]).write_bytes(gzip.compress(json.dumps([{"file": n, "page": json.loads(p.model_copy(update={"image_url": "", "original_url": ""}).model_dump_json())} for n, p in pages(s, SavedEngine(), d)], ensure_ascii=False, separators=(",", ":")).encode(), 9, mtime=0)); print(kept(s["id"]))
        sys.exit()
    if lost := [s["id"] for s in L if not s["ready"] and not kept(s["id"]).exists()]: sys.exit(f"These papers are not on this machine, so nothing was counted: {', '.join(lost)}")
    for s in L:
        if not s["ready"]: print(f"{s['id']}: its papers are not on this machine (python samples/fetch.py {s['id']}). Its saved readings are counted all the same.")
    with ProcessPoolExecutor(len(L)) as ex: R = list(ex.map(one, [s["id"] for s in L], [v] * len(L), [to] * len(L)))
    print(f"{'file':10s}" + "".join(f"{n:>18s}" for n in NAMES) + "   pages  seconds"); drawn = {}; bad = 0
    for id, T, M, pages, sec in R:
        e = T["everything"]; bad += e.get("ACCEPTED WRONG", 0); print(f"{id:10s}" + "".join(f"{e.get(n, 0):18d}" for n in NAMES) + f"   {pages:5d}  {sec:7.1f}")
        if next(s for s in L if s["id"] == id)["real"]: (to / "real.json").write_text(json.dumps({**T, "money": M, "pages": pages}, indent=1))
        else: drawn[id] = {**e, "money": M, "pages": pages}
    (to / "drawn.json").write_text(json.dumps(drawn, indent=1)); sys.exit(1 if bad else 0)
