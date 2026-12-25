"""The accepted figures that no key speaks about. A page key holds the measurements and the bill lines. Milaan also accepts figures beside them (the agreed quantity, an item number, a second breadth),
figures in rows without any figure in common with the key, and figures the eye could not read. All of them are looked up on the page here, so that no accepted figure stays uncounted.
usage: outside.py list KEYS TO.json name=RUN [name=RUN ...]     every such figure once, with the runs that accepted it
       outside.py draw TO.json RUN FOLDER [RUN ...]             pictures of the places with a number only, never with what Milaan read; the pages lie in the first RUN that has them
       outside.py judge TO.json PLACES.jsonl EYE1.tsv EYE2.tsv [LAST.tsv]      EYE: number, figure or "?", and yes or no for "does it stand under this heading". LAST settles where they differ
A place marked as the number of an item is the heading of that item. What counts is whether the heading belongs to the item, also where its number stands beside the rectangle (LAST, from two readers).
PLACES.jsonl (keys/SET/beside.jsonl) then works like a further key: table.py looks up there every accepted figure that has no partner in the page keys, of any run."""
from __future__ import annotations
import collections, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parents[1])]
from readers import keyed
from score import get, num, pair, rows_of

SAYS = {"number": "number", "length": "length", "breadth": "breadth or width", "breadth_1": "breadth or width", "breadth_2": "second breadth or width", "depth": "depth, height or thickness", "quantity": "quantity or contents", "qty_this_bill": "quantity of this bill", "qty_last_bill": "quantity of the last bill",
        "qty_upto_date": "quantity up to date", "qty_agreement": "quantity in the agreement or estimate", "rate": "rate", "amount": "amount", "agreed_rate": "rate in the agreement", "agreed_amount": "amount in the agreement or estimate", "previous_amount": "amount of the last bill", "previous_rate": "rate of the last bill",
        "previous_quantity": "quantity of the last bill", "upto_amount": "amount up to date", "upto_rate": "rate up to date", "item_no": "number of the item", "total": "total of a column or of the lines above", "date": "date"}


def uncompared(K: list[dict], O: list[dict]) -> list[dict]:
    at, seen = pair(K, O), set()
    for i, row in enumerate(K):
        for name, x in row.items():
            if i in at and x != "?" and (g := get(name, O[at[i]], row)) is not None: seen.add(id(g))
    return [g for o in O for g in o.values() if g["state"] == "accept" and g.get("text") and id(g) not in seen]


def same(a: dict, b: dict) -> bool:
    w, h = min(a["x1"], b["x1"]) - max(a["x0"], b["x0"]), min(a["y1"], b["y1"]) - max(a["y0"], b["y0"]); size = lambda r: (r["x1"] - r["x0"]) * (r["y1"] - r["y0"])
    return w > 0 and h > 0 and w * h > .5 * min(size(a), size(b))


def collect(keys: Path, to: Path, runs: dict[str, Path]) -> None:
    out: list[dict] = []
    for job, kind, file, n, K in keyed(keys):
        here: list[dict] = []
        for name, r in runs.items():
            if not (f := r / job / "build.json").exists(): continue
            b = json.loads(f.read_text()); pages = [x["page"] for g in (r / job).glob("page.*.json") if (x := json.loads(g.read_text())) and x["file"] == file and x["page"]["number"] == n]
            for g in uncompared(K, rows_of(b, pages[0]["id"])) if pages else []:
                e = next((e for e in here if e["field"] == g["field"] and same(e["box"], g["box"])), None)
                if e is None: e = {"job": job, "paper": kind, "file": file, "page": n, "field": g["field"], "box": g["box"], "runs": {}, "image": Path(pages[0]["image_url"]).name}; here.append(e)
                e["runs"][name] = g["text"]
        out += sorted(here, key=lambda e: (e["box"]["y0"], e["box"]["x0"]))
    for i, e in enumerate(out): e["n"] = i + 1
    to.write_text(json.dumps(out, ensure_ascii=False, indent=0)); print(len(out), "places,", dict(collections.Counter(r for e in out for r in e["runs"])), dict(collections.Counter(e["field"] for e in out)))


def draw(what: Path, folder: Path, runs: list[Path]) -> None:
    from PIL import Image, ImageDraw, ImageFont
    folder.mkdir(parents=True, exist_ok=True); by = collections.defaultdict(list); font = ImageFont.load_default(size=26)
    for e in json.loads(what.read_text()): by[e["job"], e["paper"], e["page"], e["image"]].append(e)
    for (job, paper, page, image), L in by.items():
        im = Image.open(next(p for r in runs if (p := r / job / "pages" / image).exists())).convert("RGB"); W, H = im.size; whole = im.copy(); d = ImageDraw.Draw(whole); t = max(3, W // 500); big = ImageFont.load_default(size=max(18, W // 60))
        for e in L: b = e["box"]; d.rectangle((b["x0"] * W - t, b["y0"] * H - t, b["x1"] * W + t, b["y1"] * H + t), outline=(220, 30, 30), width=t); d.text((b["x1"] * W + 2 * t, b["y0"] * H), str(e["n"]), fill=(220, 30, 30), font=big)
        name = f"{L[0]['n']:03d}_{job}_{paper}_{page}"; whole.thumbnail((1560, 1560)); whole.save(folder / f"{name}_page.jpg", quality=86); cells = []
        for e in L:
            b = e["box"]; h, w = b["y1"] - b["y0"], b["x1"] - b["x0"]; x0, x1 = max(0, b["x0"] - max(.1, w)), min(1, b["x1"] + max(.1, w)); y0, y1 = max(0, b["y0"] - 1.2 * h), min(1, b["y1"] + 1.2 * h)
            c = im.crop((int(x0 * W), int(y0 * H), int(x1 * W), int(y1 * H))); k = min(700 / c.width, 190 / c.height); c = c.resize((max(1, int(c.width * k)), max(1, int(c.height * k))), Image.LANCZOS)
            ImageDraw.Draw(c).rectangle((((b["x0"] - x0) * W) * k - 4, ((b["y0"] - y0) * H) * k - 4, ((b["x1"] - x0) * W) * k + 4, ((b["y1"] - y0) * H) * k + 4), outline=(220, 30, 30), width=3); cells.append((e["n"], SAYS.get(e["field"], e["field"]), c))
        for s in range(0, len(cells), 12):
            part = cells[s:s + 12]; sheet = Image.new("RGB", (1480, 250 * ((len(part) + 1) // 2)), "white"); d = ImageDraw.Draw(sheet)
            for i, (n, says, c) in enumerate(part): x, y = 740 * (i % 2) + 10, 250 * (i // 2) + 6; d.text((x, y), f"{n}   {says}", fill="black", font=font); sheet.paste(c, (x, y + 40))
            sheet.save(folder / f"{name}_{s // 12 + 1}.jpg", quality=88)
    print(len(by), "pages")


def judge(what: Path, eyes: list[Path], to: Path) -> None:
    def typed(p: Path) -> dict[int, tuple[str, bool]]:
        return {int(a[0]): (a[1].strip(), a[2].strip().lower().startswith("y")) for l in p.read_text().splitlines() if l.strip() and l[0].isdigit() and len(a := l.split("\t")) > 2}
    alike = lambda a, b: a[1] == b[1] and equal(a[0], b[0]); A, B = typed(eyes[0]), typed(eyes[1]); last = typed(eyes[2]) if len(eyes) > 2 else {}; E = json.loads(what.read_text()); open_ = []
    for e in E:
        a, b = A.get(e["n"]), B.get(e["n"]); v = last.get(e["n"]) or (a if a and b and alike(a, b) else None)
        if v is None: open_.append(e["n"])
        else: e["eye"], e["here"] = v
    print(len(E), "places, the two readers differ on", sum(1 for e in E if not (A.get(e["n"]) and B.get(e["n"]) and alike(A[e["n"]], B[e["n"]]))), "; not settled:", open_)
    if not open_: to.write_text("".join(json.dumps({k: e[k] for k in ("job", "paper", "file", "page", "field", "box", "eye", "here")}, ensure_ascii=False) + "\n" for e in E)); print(to)


plain = lambda t: "".join(t.lower().split()).strip(".()")
equal = lambda a, b: num(a) == num(b) if num(a) is not None and num(b) is not None else plain(a) == plain(b)


def places(f: Path) -> dict[tuple, list[dict]]:
    """What the eye read at the places beside the keys: job, file, page -> places."""
    out = collections.defaultdict(list)
    for l in f.read_text().splitlines() if f.exists() else []: e = json.loads(l); out[e["job"], e["file"], e["page"]].append(e)
    return out


def verdict(g: dict, L: list[dict]) -> tuple[str, str]:
    """right, wrong, other heading (the figure stands there, but it is another kind of figure), unreadable (the eye can't tell either) or not looked at; and what the eye read there."""
    e = next((e for e in L if e["field"] == g["field"] and same(e["box"], g["box"])), None)
    if e is None: return "not looked at", ""
    return ("unreadable" if e["eye"] == "?" else "wrong" if not equal(e["eye"], g["text"]) else "right" if e["here"] else "other heading"), e["eye"]


if __name__ == "__main__":
    a = sys.argv[1:]; P = lambda s: Path(s).expanduser()
    if a[0] == "list": collect(P(a[1]), P(a[2]), {n: P(p) for n, _, p in (x.partition("=") for x in a[3:])})
    elif a[0] == "draw": draw(P(a[1]), P(a[3]), [P(a[2]), *map(P, a[4:])])
    else: judge(P(a[1]), [P(x) for x in a[3:]], P(a[2]))
