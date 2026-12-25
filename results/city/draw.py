"""Which real job files are read: drawn at random, before anything was seen of them.
The city of Bengaluru publishes the papers of its works. The Internet Archive holds a public copy: 9,119 jobs (collection bruhatbengalurumahanagara-palike).
A job counts when it has a measurement book, a bill and a rate list. Only those three kinds are taken: no photos of people, no bank papers, no notes.
usage: python results/city/draw.py            writes jobs.json: 10 jobs to practise on and 40 for the test, with every file's address and SHA-1
       python results/city/draw.py get FOLDER [practice|test]      downloads them into FOLDER/<job>/
DRAW=2 or DRAW=3 before either: the later draws for one more blind test each, 12 jobs after the first repairs (jobs2.json) and 20 jobs for the comparison of the readers (jobs3.json). Each leaves out everything drawn or looked at before"""
import hashlib, json, os, random, re, sys, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent; LIST = HERE / "jobs.json"; SEED = 20261225; WANT = {"practice": 10, "test": 40}
NTH = int(os.environ.get("DRAW") or (2 if os.environ.get("AGAIN") else 1)); BEFORE = [HERE / f for f in ("jobs.json", "jobs2.json")[:NTH - 1]]
if NTH > 1: LIST, SEED, WANT = HERE / f"jobs{NTH}.json", *{2: (20261226, {"test": 12}), 3: (20261227, {"test": 20})}[NTH]
KIND = {"book": r"WB-MB", "bill": r"WB-Bill", "rates": r"WO-4"}      # the city's own marks at the start of a file name
get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "python-urllib"}), timeout=90).read()


def everything() -> list[str]:
    ids, cur = [], ""
    while True:
        r = json.loads(get("https://archive.org/services/search/v1/scrape?" + urllib.parse.urlencode({"q": "identifier:bbmp-vsswb*", "fields": "identifier", "count": 10000, **({"cursor": cur} if cur else {})})))
        ids += [x["identifier"] for x in r["items"]]; cur = r.get("cursor")
        if not cur: return sorted(ids)


def papers(id: str) -> dict | None:
    m = json.loads(get(f"https://archive.org/metadata/{id}")); F = [f for f in m.get("files", []) if f.get("source") == "original" and re.search(r"\.(pdf|jpe?g|png)$", f["name"], re.I)]; names = {f["name"] for f in m.get("files", [])}
    L = [{"kind": k, "name": f["name"], "bytes": int(f["size"]), "sha1": f["sha1"], "url": f"https://archive.org/download/{id}/" + urllib.parse.quote(f["name"])} for k, p in KIND.items() for f in sorted(F, key=lambda f: f["name"]) if re.match(p, f["name"]) and "cheq" not in f["name"].lower()]
    for f in L:
        t = f["name"].rsplit(".", 1)[0] + "_djvu.txt"
        if t in names: f["ocr"] = f"https://archive.org/download/{id}/" + urllib.parse.quote(t)      # the text the Archive's own OCR made of this paper
    return {"job": id.removeprefix("bbmp-vsswb-"), "id": id, "files": L} if {f["kind"] for f in L} == set(KIND) else None


def draw(out: list[str]) -> None:
    ids = everything(); pool = [i for i in ids if i.removeprefix("bbmp-vsswb-") not in set(out)]; random.Random(SEED).shuffle(pool); n = sum(WANT.values()); seen, good = 0, []
    with ThreadPoolExecutor(8) as ex:
        while len(good) < n:
            L = list(ex.map(papers, pool[seen:seen + 16]))
            for x in L:
                seen += 1
                if x and len(good) < n: good.append(x)
                if len(good) == n: break
    k = WANT.get("practice", 0); LIST.write_text(json.dumps({"seed": SEED, "jobs in the archive": len(ids), "left out, seen before": sorted(out), "looked at": seen, "practice": good[:k], "test": good[k:]}, indent=1)); print(len(ids), "jobs, looked at", seen, "to find", n, "with all three papers")


def fetch(to: Path, part: str) -> int:
    J = json.loads(LIST.read_text()); bad = 0
    def one(a):
        j, f = a; t = to / j["job"] / f"{f['kind']}__{f['name']}"
        if t.exists(): return True
        for _ in range(3):
            try:
                d = get(f["url"])
                if hashlib.sha1(d).hexdigest() == f["sha1"]: t.parent.mkdir(parents=True, exist_ok=True); t.write_bytes(d); return True
            except OSError: pass
        print("not fetched", j["job"], f["name"]); return False
    with ThreadPoolExecutor(6) as ex: R = list(ex.map(one, [(j, f) for p in ([part] if part else WANT) for j in J[p] for f in j["files"]]))
    print(sum(R), "files there,", len(R) - sum(R), "missing"); return int(not all(R))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "get": sys.exit(fetch(Path(sys.argv[2]).expanduser(), sys.argv[3] if len(sys.argv) > 3 else ""))
    draw([l.strip() for l in open(HERE / "seen_before.txt") if l.strip()] + [j["job"] for f in BEFORE for p, L in json.loads(f.read_text()).items() if p in ("practice", "test") for j in L])
