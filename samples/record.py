"""Records a running Milaan, so that the whole product can be tried on a plain web page with no server and no graphics card behind it.
usage: MILAAN_PUBLIC_URL=https://the.website milaan demo --port 8124      a server that has no file open yet. The setting is the address of the website: the links in its Excel file lead there
       python samples/record.py http://127.0.0.1:8124 [sample id]      writes web/replay/public/replay/; then VITE_REPLAY=1 npx vite build
       python samples/record.py http://127.0.0.1:8124 freight +        puts another bill beside the one that was recorded first
Nothing is written by hand: every screen, page picture, answer to a question and step of the bill is what the server sent. For the real file, the readings a person would type come from its answer key (demo/real/school.key.txt)."""
import io, json, re, sys, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from openpyxl import load_workbook
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT), str(ROOT / "tests"), str(ROOT / "tests/search")]
import score_real as key  # noqa: E402
import tongues  # noqa: E402

OUT = ROOT / "web/replay/public/replay"; NOW = ("project", "bill", "questions", "record", "note", "site-plan", "costs")


class Server:
    def __init__(self, url: str): self.url = url.rstrip("/") + "/api"; self.people = self.get("/people")

    def raw(self, path: str, body=None, who: str = "") -> bytes:
        r = urllib.request.Request(self.url + path, data=None if body is None else json.dumps(body).encode(), headers={"Content-Type": "application/json", "X-Person": who or (self.people[0]["login"] if hasattr(self, "people") else "")}); return urllib.request.urlopen(r, timeout=180).read()

    def get(self, path: str, body=None, who: str = ""): return json.loads(self.raw(path, body, who))


def change(a, b):
    """What has to be done to `a` to get `b`: {"=": new} | {"o": {key: change}, "x": [gone]} | {"i": [ids in order], "o": {id: change}} | {"l": length, "o": {place: change}}. None when nothing changed. web/src/replay/server.ts does it."""
    if a == b: return None
    if isinstance(a, dict) and isinstance(b, dict):
        o = {k: change(a[k], v) if k in a else {"=": v} for k, v in b.items()}; return {"o": {k: v for k, v in o.items() if v}, "x": [k for k in a if k not in b]}
    if isinstance(a, list) and isinstance(b, list):
        if a and b and all(isinstance(x, dict) and "id" in x for x in a + b) and len({x["id"] for x in b}) == len(b):
            was = {x["id"]: x for x in a}; o = {x["id"]: change(was[x["id"]], x) if x["id"] in was else {"=": x} for x in b}; return {"i": [x["id"] for x in b], "o": {k: v for k, v in o.items() if v}}
        if len(b) >= len(a) > 0: o = {str(i): change(a[i], v) if i < len(a) else {"=": v} for i, v in enumerate(b)}; return {"l": len(b), "o": {k: v for k, v in o.items() if v}}
    return {"=": b}


def truth(papers: list[dict]) -> dict[str, str]:
    """What the key says for every figure of the real file, by the id of the figure."""
    rows, sums, _ = key.key(); book = next(p for p in papers if p["kind"] == "measurement_book"); T = {}
    for item in dict.fromkeys(i for _, i, *_ in rows):
        K = [r for r in rows if r[1] == item]; O = [r for r in book["rows"] if r["item_no"] == item and r["kind"] == "measurement"]
        at = key.pair([r[3] for r in K], O); ends = [(-1, -1), *sorted(at.items()), (len(K), len(O))]
        for (k0, o0), (k1, o1) in zip(ends, ends[1:]):      # rows nobody could read yet, between two that are known: they follow in the same order
            if k1 - k0 == o1 - o0: at |= {k0 + i: o0 + i for i in range(1, k1 - k0)}
        for n, m in at.items(): T |= {O[m]["figures"][k]["id"]: x for k, x in K[n][3].items() if k in O[m]["figures"]}
    for _, item, kind, x in sums:
        r = next((r for r in book["rows"] if r["item_no"] == item and (r["kind"] == f"book_{kind}" or r.get("basis") == kind and r["kind"] in ("total", "part_total"))), None)
        if r: T[next(iter(r["figures"].values()))["id"]] = x
    return T


def links(book: bytes, site: str, pid: str, pages: dict) -> int:
    """How many links the Excel file has. Each one has to open a page of this recording on the website."""
    L = [f"{c.hyperlink.target}#{c.hyperlink.location or ''}" for ws in load_workbook(io.BytesIO(book)) for row in ws for c in row if c.hyperlink]; good = {f"{site.rstrip('/')}/#/p/{pid}/page/{i}" for i in pages}
    assert set(L) <= good, sorted(set(L) - good)[:3]; return len(L)


def main(url: str, sample: str, beside: bool = False) -> None:
    pre = f"{sample}." if beside else ""; s = Server(url); OUT.mkdir(parents=True, exist_ok=True); [f.unlink() for f in OUT.rglob("*") if f.is_file() and not beside]; meta = next(x for x in s.get("/samples") if x["id"] == sample); own = json.loads((ROOT / "samples/samples.json").read_text()); own = next(x for x in own if x["id"] == sample)
    save = lambda name, x: (OUT / (pre + name)).write_text(json.dumps(x, ensure_ascii=False, separators=(",", ":")))
    # the file being read, as the screen sees it
    t0 = time.time(); pid = s.get(f"/samples/{sample}", {})["id"]; at = f"/projects/{pid}"; film, last = [], None
    while True:
        P, L = s.get(at), s.get(f"{at}/pages"); now = {"progress": P["progress"], "pages": {x["id"]: x["state"] for x in L}, "money": {k: P[k] for k in ("claimed", "payable", "held", "waiting", "waiting_paper")}, "papers": len(P["papers"])}
        if now != last: film.append({"t": round(time.time() - t0, 2), **now, "checklist": P["checklist"]}); last = now
        if P["progress"]["stage"] == "done" and L and all(x["state"] != "waiting" for x in L): break
        time.sleep(.3)
    take = lambda: {k: s.get(at + ("" if k == "project" else "/" + k)) for k in NOW}
    base = take(); pages = {x["id"]: s.get(f"/pages/{x['id']}")["page"] for x in L}; summary = next(p for p in s.get("/projects") if p["id"] == pid)
    # what the browser can put together by itself must be what the server sends
    figs = {f["id"]: f for p in base["project"]["papers"] for f in [*p["fields"].values(), *(f for r in p["rows"] for f in r["figures"].values())]}; missing = set()
    for l in base["bill"]["lines"]:
        got = s.get(f"/lines/{l['id']}"); mine = [c for c in base["bill"]["checks"] if c["line_id"] == l["id"]]; assert got["checks"] == mine and got["line"] == l; missing |= {i for i, f in got["figures"].items() if figs.get(i) != f}
    assert not missing, sorted(missing)[:5]
    with ThreadPoolExecutor(6) as ex: stories = dict(zip(pages, ex.map(lambda i: s.get(f"/pages/{i}/reading"), pages)))
    def picture(i: str) -> None:
        for name, path, wide, q in (("", "image", 1900, 76), ("s", "image", 420, 72), ("o", "image?original=1", 1300, 70)):
            im = Image.open(io.BytesIO(s.raw(f"/pages/{i}/{path}"))).convert("RGB"); w = min(wide, im.width); im.resize((w, round(im.height * w / im.width)), Image.LANCZOS).save(OUT / f"{i.split('-', 1)[1]}{name and '.' + name}.webp", quality=q, method=5)
    with ThreadPoolExecutor(6) as ex: list(ex.map(picture, pages))
    # questions about the file, asked now
    ask = [(q, lang) for lang, Q in tongues.Q.items() for q in Q if sample == "school"] + [(q, "English") for q in own.get("ask", [])] + [(q["q"], {"en": "English", "hi": "Hindi", "mr": "Marathi"}.get(q.get("lang", "en"), "")) for q in own.get("story", {}).get("asked", [])] + [(q["q"], q["lang"]) for q in own.get("asked", [])]; ask = list(dict.fromkeys(ask))
    with ThreadPoolExecutor(4) as ex: said = list(ex.map(lambda q: s.get(f"{at}/ask", {"question": q[0]}), ask))
    means = {q: tongues.Q["English"][i] for l, Q in tongues.Q.items() if l != "English" for i, q in enumerate(Q)} | {q["q"]: q["means"] for q in own.get("asked", [])}      # the same question in English, for somebody who does not read the language
    save("asks.json", [{"lang": l, "means": means.get(q), **a} for (q, l), a in zip(ask, said)])
    book = s.raw(f"{at}/export.xlsx"); (OUT / f"{pre}bill.xlsx").write_bytes(book); site = s.get("/office")["public_url"]; led = links(book, site, pid, pages); print(f"the Excel file has {led} links to {site}" if led else f"THE EXCEL FILE HAS NO LINKS: the server gives {site} as its address. Start it with MILAAN_PUBLIC_URL, see above")
    base["record"] = s.get(f"{at}/record"); save("base.json", {"people": s.people, "sample": meta, "summary": summary, "film": film, "pages": pages, "names": {x["id"]: x["name"] for x in L}, "release": s.get("/release"), "quality": s.get("/quality"), "spots": s.get("/spot-checks"), "spot": s.get("/spot-checks/status"), **base})
    save("reading.json", stories)
    # every open question answered with what stands on the paper, the most telling first, and what each answer did to the bill
    known = truth(base["project"]["papers"]) if sample == "school" else {i: x for i in {f["id"] for f in figs.values()} for k, x in own.get("typed", {}).items() if i.endswith(k)}; know = known | {f"{i}.f.{k}": x for i in pages for k, x in own.get("fields", {}).items()}; steps, was, skip = [], base, set(); clerk, *others = [p["login"] for p in s.people]
    while True:
        open_ = [q for q in was["questions"] if q["id"] not in skip]; q = next((q for q in open_ if not steps and q["figure_id"].endswith(own.get("first", "-"))), open_[0] if open_ else None)      # the first one a visitor meets: one look settles a whole line
        if q is None: break
        x = know.get(q["figure_id"])
        if x is None: skip.add(q["id"]); print("not in the key:", q["figure_id"].split("-", 1)[1], q["where"], q["text"]); continue
        for who in (clerk, *others):
            try: r = s.get(f"/questions/{urllib.parse.quote(q['id'], safe='')}/answer", {"text": x}, who)
            except urllib.error.HTTPError as e: print("refused", q["id"], e.read()[:200]); skip.add(q["id"]); break
            now = take(); steps.append({"q": q["id"], "text": x, "who": who, "settled": r["settled"], "second": r["second_person"], "lines": [l["id"] for l in r["changed_lines"]], "change": {k: d for k in NOW if (d := change(was[k], now[k]))}}); was = now
            if not r["second_person"]: break
        if q["id"] in {y["id"] for y in was["questions"]}: skip.add(q["id"])
    save("steps.json", steps); (OUT / "tapes.json").write_text(json.dumps(list(dict.fromkeys([*(json.loads((OUT / "tapes.json").read_text()) if beside and (OUT / "tapes.json").exists() else [""]), pre])))); end = was["project"]
    print(f"{len(pages)} pages, {len(film)} moments of reading, {len(ask)} questions asked ({sum(a['not_found'] for a in said)} not in the file), {len(steps)} answers typed, {len(was['questions'])} questions left; claimed {end['claimed']} payable {base['project']['payable']} -> {end['payable']}, held {base['project']['held']} -> {end['held']}, waiting {end['waiting']}; {sum(f.stat().st_size for f in OUT.rglob('*') if f.is_file()) / 1e6:.1f} MB")


if __name__ == "__main__": main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "school", "+" in sys.argv)
