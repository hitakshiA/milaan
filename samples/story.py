"""Takes the example of the first page out of a running Milaan, so that nothing on that page is typed by hand.
usage: python samples/story.py http://127.0.0.1:8080 [sample id]
The sample's "story" in samples.json names one item and some questions. The figures, their places, the first looks, the proofs, the three papers and the answers all come from the server,
the pictures are its whole pages, with signatures and stamps covered. What is not proved there is not shown as proved here. Writes web/src/assets/story/. Run it again after every new reading."""
import io, json, re, sys, urllib.request
from decimal import Decimal
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from milaan.rules import RULES  # noqa: E402

HERE = Path(__file__).resolve().parent; OUT = HERE.parent / "web" / "src" / "assets" / "story"; WIDE = 1600


class Server:
    def __init__(self, url: str): self.url = url.rstrip("/") + "/api"; self.who = self.get("/people")[0]["login"]

    def raw(self, path: str, body=None) -> bytes:
        r = urllib.request.Request(self.url + path, data=None if body is None else json.dumps(body).encode(), headers={"Content-Type": "application/json", "X-Person": getattr(self, "who", "")}); return urllib.request.urlopen(r, timeout=120).read()

    def get(self, path: str, body=None): return json.loads(self.raw(path, body))


def at(b: dict, frame=(0., 0., 1., 1.)) -> list[float]:
    """A place as percent of a picture: left, top, width, height."""
    x, y, r, l = frame; w, h = r - x, l - y; return [round(100 * v, 2) for v in ((b["x0"] - x) / w, (b["y0"] - y) / h, (b["x1"] - b["x0"]) / w, (b["y1"] - b["y0"]) / h)]


def whole(s: Server, page: str, cover=()) -> dict:
    """A whole page as a picture. A signature or a stamp that still shows is painted over in the colour of the paper around it."""
    name = f"page_{page.rsplit('-', 2)[1][:4]}_{page.rsplit('-', 1)[1]}.webp"; im = Image.open(io.BytesIO(s.raw(f"/pages/{page}/image"))).convert("RGB"); w, h = im.size
    for x0, y0, x1, y1 in cover: b = tuple(round(v) for v in (x0 * w, y0 * h, x1 * w, y1 * h)); few = im.crop(b).resize((60, 40)); im.paste(tuple(sorted(c)[len(c) * 7 // 10] for c in zip(*(few.getpixel((x, y)) for x in range(60) for y in range(40)))), b)
    if im.width > WIDE: im = im.resize((WIDE, round(im.height * WIDE / im.width)), Image.LANCZOS)
    im.save(OUT / name, quality=80, method=6); return {"image": name, "w": im.width, "h": im.height}


def wall(s: Server, papers: list[dict], hide, tall: int = 200, across: int = 9) -> dict:
    """Every page of the file, whole and small, in one picture: the bill first, then the book, the agreement and the rest."""
    order = ["running_bill", "measurement_book", "agreement", "test_report"]; P = [(p["kind"], i) for p in sorted(papers, key=lambda p: order.index(p["kind"]) if p["kind"] in order else 9) for i in p["page_ids"]]; small = []
    for _, i in P:
        im = Image.open(io.BytesIO(s.raw(f"/pages/{i}/image"))).convert("RGB"); w, h = im.size
        for x0, y0, x1, y1 in hide(i): im.paste((235, 235, 235), tuple(round(v) for v in (x0 * w, y0 * h, x1 * w, y1 * h)))
        small.append(im.resize((round(w * tall / h), tall), Image.LANCZOS))
    lines = [small[k:k + across] for k in range(0, len(small), across)]; W = max(sum(i.width for i in l) for l in lines); H = tall * len(lines); all_ = Image.new("RGB", (W, H), "white"); at_ = []
    for y, l in enumerate(lines):
        x = 0
        for im in l: all_.paste(im, (x, y * tall)); at_.append([round(100 * v, 4) for v in (x / W, y * tall / H, im.width / W, tall / H)]); x += im.width
    all_.save(OUT / "wall.webp", quality=72, method=6); return {"image": "wall.webp", "w": W, "h": H, "pages": [{"kind": k, "at": a} for (k, _), a in zip(P, at_)]}


def build(url: str, sample: str) -> dict:
    meta = next(x for x in json.loads((HERE / "samples.json").read_text()) if x["id"] == sample); want = meta["story"]; s = Server(url); OUT.mkdir(parents=True, exist_ok=True); [f.unlink() for f in OUT.glob('page_*.webp')]
    cover = {tuple(k.split('/')): v for k, v in want.get("cover", {}).items()}      # "measurement_book/9": the places to cover on its ninth sheet
    pid = next(p["id"] for p in s.get("/projects") if p["name"] == meta["name"]); v = s.get(f"/projects/{pid}")
    rows = [r | {"paper": p} for p in v["papers"] for r in p["rows"]]; shut = lambda f: f["state"] != "accept" or not f["proofs"]
    out = {"file": {k: meta.get(k) for k in ("name", "about", "pages", "credit", "source")}, "names": want.get("names", {})}
    out["checks"] = [{"asks": r.asks, "stage": r.stage} for r in (RULES.values() if isinstance(RULES, dict) else RULES)]
    hide = lambda page: next((v for (kind, n), v in cover.items() if n == page.rsplit("-", 1)[1] and any(r["page_id"] == page and r["paper"]["kind"] == kind for r in rows)), ())
    out["wall"] = wall(s, v["papers"], hide); assert len(out["wall"]["pages"]) == meta["pages"], "a page of the file belongs to no paper"
    # real questions, asked now
    out["asked"], pictures = [], {}
    for q in want["asked"]:
        a = s.get(f"/projects/{pid}/ask", {"question": q["q"]}); f = None if a["not_found"] or a["worked"] or not a["found"] or not a["found"][0]["box"] else a["found"][0]; pic = None
        if f:
            pic = pictures.setdefault(f["page_id"], None) or whole(s, f["page_id"], hide(f["page_id"])); pictures[f["page_id"]] = pic; pic = pic | {"at": at(f["box"])}
        out["asked"].append({"q": q["q"], "lang": q.get("lang", "en"), "text": a["text"], "none": a["not_found"], "picture": pic})
    out["lines"] = [{k: l[k] for k in ("item_no", "description", "unit", "claimed_qty", "claimed_rate", "agreed_rate", "claimed_amount", "result", "payable_amount", "waiting_amount")} for l in s.get(f"/projects/{pid}/bill")["lines"]]
    out["money"] = {k: v[k] for k in ("claimed", "payable", "held", "waiting")}; paper = lambda r, kind: r["paper"]["kind"].endswith(kind); of = lambda item, *kinds: [r for r in rows if r["item_no"] == item and r["kind"] in kinds]
    # one item on which the papers meet, and one on which they don't: the row in the book, in the agreement and in the bill, each with the places of its figures
    def sheet(R: list[dict]) -> dict:
        P = R[0]["page_id"]; return {**whole(s, P, hide(P)), "title": R[0]["paper"]["title"], "figures": [{"key": k, "text": f["text"], "at": at(f["box"])} for r in R for k, f in r["figures"].items() if f["box"] and f["text"] and not shut(f)]}
    a, c = want["agree"], want["clash"]; every = lambda P: [{"text": f["text"], "at": at(f["box"])} for r in rows if r["page_id"] == P for f in r["figures"].values() if f["box"] and f["text"] and re.search(r"\d", f["text"]) and not shut(f)]; book = of(a["item"], "measurement", "total", "book_rate", "book_amount"); last = book[-1]["page_id"]; line = next(l for l in out["lines"] if l["item_no"] == a["item"])
    out["read"] = every(last)      # everything that was read and proved on that sheet of the book
    out["agree"] = {"line": line, "book": sheet([r for r in book if r["page_id"] == last]), "bill": sheet(of(a["item"], "bill_line")), "agreement": sheet(of(a["item"], "rate_line")), "limit": of(a["item"], "rate_line")[0]["figures"]["quantity"]["text"]}
    note = s.get(f"/projects/{pid}/note")["text"]; own = re.search(rf"(?ms)^\d+\. (Item {c['item']}, .*?): (Rs [\d,.]+) held\n\s*(.*?)\n(?:\n|$)", note); assert own, "the note does not name the held item"
    out["clash"] = {"line": next(l for l in out["lines"] if l["item_no"] == c["item"]), "held": own[2], "why": own[3], "ends": next(l for l in note.splitlines() if l.startswith("Please send"))}
    out["tries"] = [l | {"measured": next(r["figures"]["total"]["text"] for r in reversed(of(l["item_no"], "total")) if not shut(r["figures"]["total"])), "limit": of(l["item_no"], "rate_line")[0]["figures"]["quantity"]["text"]} for l in out["lines"] if l["item_no"] in want["try"]]; assert all(l["payable_amount"] == l["claimed_amount"] for l in out["tries"]), "a line to try is not clear to pay"
    # one open question, answered now: this changes the file, so it comes last
    w = want["wanted"]; Q = s.get(f"/projects/{pid}/questions"); q = next(q for q in Q if q["where"] == w["place"]); spot = next(f for r in rows for f in r["figures"].values() if f["id"] == q["figure_id"])["box"]; im = whole(s, spot["page_id"], hide(spot["page_id"])) | {"at": at(spot)}
    said = []
    for person in s.get("/people"):      # much money hangs on some figures: then a second person has to read the same
        s.who = person["login"]; done = s.get(f"/questions/{q['id']}/answer", {"text": w["said"]}); said.append(person["name"])
        if not done.get("second_person"): break
    now = s.get(f"/projects/{pid}")
    out["wanted"] = {**im, "text": q["text"], "where": q["where"], "rupees": q["rupees"], "said": w["said"], "by": said, "open": len(Q), "settled": done["settled"], "left": len(s.get(f"/projects/{pid}/questions")), "before": out["money"], "after": {k: now[k] for k in out["money"]}, "line": next(l for l in s.get(f"/projects/{pid}/bill")["lines"] if l["item_no"] == want["item"])}
    return out


if __name__ == "__main__":
    o = build(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "school"); (OUT / "story.json").write_text(json.dumps(o, ensure_ascii=False, indent=1) + "\n")
    [print(a["q"], "->", a["text"]) for a in o["asked"]]; print({k: v for k, v in o["wanted"].items() if k not in ("line",)}, o["wanted"]["line"]["result"], o["wanted"]["line"]["reason"]); print(o["clash"]["held"], o["clash"]["why"])
