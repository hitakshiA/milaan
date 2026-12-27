"""Handwritten figures one by one, and pieces of handwritten tables: what our tuning of Patram brings.
The pages are old weather books (UoS Data Rescue, Singh and Middleton 2025, CC BY 4.0). 41 of them were kept out of training: two collections whole, and every eleventh page of the others (raw/weather/split.json). From these pages 575 single numbers and 260 pieces of tables were cut before anything was read. raw/weather/pieces.json.gz holds the place, the size, the question and the label of every piece; raw/weather/answers.json.gz what each reader answered on 25 December 2026.
usage: weather.py read OUT.json http://host:port      cuts the pieces out of the pages (get.py weather) and asks a running Patram
       weather.py score OUT.json | saved NAME         counts. saved: published, tuned, fp8 or 4bit from answers.json.gz
A number is right when the whole of it is right. A comma for the decimal point counts as right. In a table the order of the figures does not matter."""
from __future__ import annotations
import base64, collections, gzip, json, os, random, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parents[1] / "raw/weather"; BENCH = Path(os.environ.get("MILAAN_BENCH") or Path.home() / ".cache/milaan-bench"); load = lambda f: json.loads(gzip.decompress(f.read_bytes()))


def picture(p: dict) -> bytes:
    import cv2
    f = BENCH / f"weather/Images/{p['page']}.jpg"; im = cv2.imread(str(f))
    if im is None: raise SystemExit(f"{f} is not here. Fetch the pages first: python results/bench/get.py weather")
    x0, y0, x1, y1 = p["box"]; q = cv2.resize(im[y0:y1, x0:x1], None, fx=p["scale"], fy=p["scale"], interpolation=cv2.INTER_AREA if p["how"] == "area" else cv2.INTER_CUBIC); return cv2.imencode(".jpg", q, [1, 92])[1].tobytes()


def read(out: Path, url: str) -> None:
    L = load(HERE / "pieces.json.gz"); P = L["pieces"]
    def ask(p: dict) -> str:
        body = {"model": "patram", "temperature": 0, "max_tokens": 24 if p["kind"] == "number" else 1600, "messages": [{"role": "user", "content": [{"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(picture(p)).decode()}}, {"type": "text", "text": L["words"][p["words"]]}]}]}
        for last in (False, True):
            try: return json.load(urllib.request.urlopen(urllib.request.Request(f"{url}/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=300))["choices"][0]["message"]["content"]
            except OSError:
                if last: raise
    with ThreadPoolExecutor(32) as ex: A = list(ex.map(ask, P))      # one piece without an answer ends the run: nothing is counted on a part
    out.parent.mkdir(parents=True, exist_ok=True); out.write_text(json.dumps(A, ensure_ascii=False))


def number(s: str) -> str: return re.sub(r"<[^>]*>|\s", "", s).rstrip(".").lstrip("+")
def right(said: str, label: str) -> bool: r = number(said); return number(label) in (r, r.replace(",", "."), r.replace(",", ""))


def slip(said: str, label: str) -> str:
    """What went wrong, every reading in one group: a digit it could not read (it says ? or UNREADABLE), the right digits with the decimal point missing or in another place, or another digit."""
    digits = lambda s: re.sub(r"\D", "", s); return "" if right(said, label) else "gave_up" if "?" in said or not digits(said) else "point_wrong" if digits(said) == digits(label) else "digit_wrong"


def figures(t: str) -> collections.Counter:
    C = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", t, re.S) or re.split(r"\n|\t|\||\s{2,}", t); out: collections.Counter = collections.Counter()
    for s in C: out.update(re.findall(r"\d+(?:\.\d+)?|\.\d+", re.sub(r"(?<=\d)\s*\.\s*(?=\d)", ".", s.replace(",", ""))))
    return out


def score(A: list[str]) -> dict:
    P = load(HERE / "pieces.json.gz")["pieces"]; N = [(p, a) for p, a in zip(P, A, strict=True) if p["kind"] == "number"]; T = [(figures(p["label"]), figures(a), a) for p, a in zip(P, A) if p["kind"] == "table"]; whole = [(p, a) for p, a in N if p["set"] in ("BUL_Ambanja", "Zanzibar_East_Africa")]
    return {"numbers": len(N), "right": sum(right(a, p["label"]) for p, a in N), "numbers_of_new_collections": len(whole), "right_of_new_collections": sum(right(a, p["label"]) for p, a in whole), "digits_right": sum(re.sub(r"\D", "", a) == re.sub(r"\D", "", p["label"]) for p, a in N), **{k: sum(slip(a, p["label"]) == k for p, a in N) for k in ("point_wrong", "gave_up", "digit_wrong")},
            "tables": len(T), "in_tables": sum(sum(t.values()) for t, *_ in T), "found": sum(sum((t & a).values()) for t, a, _ in T), "extra": sum(sum(a.values()) - sum((t & a).values()) for t, a, _ in T), "came_as_table": sum("<tr" in a for *_, a in T)}


def gain(A: list[str], B: list[str]) -> list[float]:
    """A less B on the single numbers, and where the difference lies when whole pages are drawn again."""
    by = collections.defaultdict(lambda: [0, 0]); r = random.Random(0)
    for p, a, b in zip(load(HERE / "pieces.json.gz")["pieces"], A, B, strict=True):
        if p["kind"] == "number": by[p["page"]][0] += right(a, p["label"]) - right(b, p["label"]); by[p["page"]][1] += 1
    K = list(by); D = sorted(sum(w[0] for w in W) / sum(w[1] for w in W) for W in ([by[r.choice(K)] for _ in K] for _ in range(4000))); return [round(x, 4) for x in (sum(w[0] for w in by.values()) / sum(w[1] for w in by.values()), D[100], D[3899])]


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 3 and a[0] == "read": read(Path(a[1]), a[2])
    elif len(a) == 2 and a[0] == "score": print(json.dumps(score(json.loads(Path(a[1]).read_text())), indent=1))
    elif len(a) == 2 and a[0] == "saved": print(json.dumps(score(load(HERE / "answers.json.gz")[a[1]]), indent=1))
    else: raise SystemExit(__doc__)
