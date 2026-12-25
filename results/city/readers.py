"""Several readers on the same pages: every page of the 40-bill test that has a typed key, read again from nothing with today's code. Only the weights behind Patram's address change
(tuned, tuned in fewer bits, Patram 1.5 as published), so a difference is the reader's. The rest of each file is left out: a figure is accepted here on what its own page proves.
usage: readers.py gather RUN KEYS IN          copies the pages with a key, upright and flat as the product cut them
       readers.py read IN OUT                 through the whole pipeline; needs MILAAN_PATRAM, MILAAN_HELPERS, MILAAN_WEIGHTS; then: score.py pages OUT KEYS
       readers.py page IN OUT.jsonl URL       one question for the whole page and nothing else, the way a model is used without a pipeline
       readers.py pagescore OUT.jsonl KEYS    a figure counts as right when it stands anywhere in the right line of the answer"""
import base64, collections, html, json, re, shutil, sys, time, urllib.request
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[2])]
import read as whole
from score import num, upper


def keyed(keys: Path):
    """job, bill or book, file, page, rows of the key"""
    for k in sorted(keys.glob("[!.]*.txt")):
        job, kind = k.name.split(".")[:2]; L = [l.strip() for l in k.read_text().splitlines() if l.strip() and not l.startswith("#")]; file, n = (x.strip() for x in L[0].rsplit("|", 1))
        yield job, kind, file, int(n), [dict(x.split("=", 1) for x in l.split("|")[-1].split()) for l in L[1:]]


def gather(run: Path, keys: Path, to: Path) -> None:
    W = collections.defaultdict(set); n = 0
    for job, _, file, no, _ in keyed(keys): W[job].add((file, no))
    for job, want in W.items():
        (to / job / "pages").mkdir(parents=True, exist_ok=True)
        for f in sorted((run / job).glob("page.*.json")):
            x = json.loads(f.read_text()); p = x["page"]
            if (x["file"], p["number"]) not in want: continue
            for k in ("image_url", "original_url"):
                if p.get(k): shutil.copy(p[k], to / job / "pages"); p[k] = Path(p[k]).name
            (to / job / f.name).write_text(json.dumps({"page": p, "file": x["file"]})); n += 1
    print(n, "pages of", sum(map(len, W.values())), "with a key")


def load(folder: Path) -> list[tuple]:
    out = []
    for f in sorted(folder.glob("*/page.*.json")):
        x = json.loads(f.read_text()); p = x["page"]
        for k in ("image_url", "original_url"):
            if p.get(k): p[k] = str(f.parent / "pages" / p[k])
        out.append((f.parent.name, int(f.name.split(".")[1]), x["file"], p))
    return out


def read(folder: Path, out: Path) -> None:
    P = load(folder); t = time.time(); [(out / j).mkdir(parents=True, exist_ok=True) for j, *_ in P]
    with ProcessPoolExecutor(min(whole.AT_ONCE, len(P)), initializer=whole._start, initargs=(str(out / "looks"),)) as ex: S = [r for r in ex.map(whole._read, [(*x, out / x[0]) for x in P]) if r]
    s = time.time() - t; print(f"READ {len(S)} of {len(P)} pages in {s:.0f} s, {sum(r['looks'] for r in S)} looks, {sum(r['tokens'] for r in S)} tokens", flush=True); whole.rebuild(out, sorted({j for j, *_ in P}))


def page(folder: Path, out: Path, url: str) -> None:
    from milaan.reader.prompts import PAGE
    def ask(x):
        j, n, file, p = x; t = time.time(); im = base64.b64encode(Path(p["image_url"]).read_bytes()).decode()
        body = {"model": "patram", "temperature": 0, "max_tokens": 8192, "messages": [{"role": "user", "content": [{"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + im}}, {"type": "text", "text": PAGE}]}]}
        r = json.load(urllib.request.urlopen(urllib.request.Request(url + "/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=900)); c = r["choices"][0]
        return {"job": j, "file": file, "page": p["number"], "text": c["message"]["content"], "end": c["finish_reason"], "tokens": r["usage"]["completion_tokens"], "seconds": round(time.time() - t, 1)}
    with ThreadPoolExecutor(24) as ex: R = list(ex.map(ask, load(folder)))
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in R)); print(len(R), "pages,", collections.Counter(r["end"] for r in R))


def lines(text: str) -> list[set]:
    """The numbers of every line of an answer, tables included."""
    t = html.unescape(re.sub(r"</t[dh]>|<br ?/?>", " | ", re.sub(r"\s*\n\s*(?=<t[dh]|</?t[rdh])", " ", text))); t = re.sub(r"</tr>", "\n", t); t = re.sub(r"<[^>]+>", " ", t); out = []
    for l in t.split("\n"):
        N = {v for c in l.split("|") for w in [c, *c.split()] if (v := num(w)) is not None}
        if N: out.append(N)
    return out


def pagescore(out: Path, keys: Path) -> None:
    R = {(r["job"], r["file"], r["page"]): r for r in map(json.loads, out.read_text().splitlines())}; T = collections.defaultdict(collections.Counter)
    for job, kind, file, n, K in keyed(keys):
        r = R.get((job, file, n)); O = lines(r["text"]) if r else []; hit = lambda k, o: sum(x != "?" and num(x) in o for x in k.values()); N, M = len(K), len(O); S = [[(0., None)] * (M + 1) for _ in range(N + 1)]
        for i in range(1, N + 1):
            for j in range(1, M + 1): S[i][j] = max((S[i - 1][j - 1][0] + hit(K[i - 1], O[j - 1]) - .4, 0), (S[i - 1][j][0], 1), (S[i][j - 1][0], 2))
        i, j, right = N, M, 0
        while i and j:
            w = S[i][j][1]
            if w == 0: right += hit(K[i - 1], O[j - 1]); i -= 1; j -= 1
            elif w == 1: i -= 1
            else: j -= 1
        T[kind] += collections.Counter(figures=sum(x != "?" for k in K for x in k.values()), right=right, pages=1, empty=not O)
    for kind, c in [*T.items(), ("all", sum(T.values(), collections.Counter()))]:
        lo, hi = upper(c["right"], c["figures"]); print(f"{kind:5s} {c['pages']} pages, {c['figures']} figures: right {c['right']} ({100 * c['right'] / max(1, c['figures']):.1f} %, {100 * lo:.1f} to {100 * hi:.1f}), pages without a number {c['empty']}")


if __name__ == "__main__":
    a = sys.argv[1:]; p = lambda x: Path(x).expanduser(); {"gather": lambda: gather(p(a[1]), p(a[2]), p(a[3])), "read": lambda: read(p(a[1]), p(a[2])), "page": lambda: page(p(a[1]), p(a[2]), a[3]), "pagescore": lambda: pagescore(p(a[1]), p(a[2]))}[a[0]]()
