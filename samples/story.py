"""Takes the example of the first page out of a running Milaan, so that nothing on that page is typed by hand.
usage: python samples/story.py http://127.0.0.1:8080 [sample id]
The sample's "story" in samples.json names one item and some questions. The figures, their places, the first looks, the proofs, the three papers and the answers all come from the server,
the pictures are cut from its pages. What is not proved there is not shown as proved here. Writes web/src/assets/story/. Run it again after every new reading."""
import io, json, re, sys, urllib.request
from decimal import Decimal
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent; OUT = HERE.parent / "web" / "src" / "assets" / "story"; WIDE = 1600


class Server:
    def __init__(self, url: str): self.url = url.rstrip("/") + "/api"; self.who = self.get("/people")[0]["login"]

    def raw(self, path: str, body=None) -> bytes:
        r = urllib.request.Request(self.url + path, data=None if body is None else json.dumps(body).encode(), headers={"Content-Type": "application/json", "X-Person": getattr(self, "who", "")}); return urllib.request.urlopen(r, timeout=120).read()

    def get(self, path: str, body=None): return json.loads(self.raw(path, body))


def at(b: dict, frame=(0., 0., 1., 1.)) -> list[float]:
    """A place as percent of a picture: left, top, width, height."""
    x, y, r, l = frame; w, h = r - x, l - y; return [round(100 * v, 2) for v in ((b["x0"] - x) / w, (b["y0"] - y) / h, (b["x1"] - b["x0"]) / w, (b["y1"] - b["y0"]) / h)]


def cut(s: Server, page: str, name: str, frame=(0., 0., 1., 1.), wide: int = WIDE, stamps=()) -> dict:
    """A piece of a page. A stamp or a signature is painted over in the colour of the paper around it."""
    im = Image.open(io.BytesIO(s.raw(f"/pages/{page}/image"))).convert("RGB"); w, h = im.size; im = im.crop((round(frame[0] * w), round(frame[1] * h), round(frame[2] * w), round(frame[3] * h))); w, h = im.size
    for x0, y0, x1, y1 in stamps: b = tuple(round(v) for v in (x0 * w, y0 * h, x1 * w, y1 * h)); few = im.crop(b).resize((60, 40)); im.paste(tuple(sorted(c)[len(c) * 7 // 10] for c in zip(*(few.getpixel((x, y)) for x in range(60) for y in range(40)))), b)
    if im.width > wide: im = im.resize((wide, round(im.height * wide / im.width)), Image.LANCZOS)
    im.save(OUT / name, quality=88); return {"image": name, "w": im.width, "h": im.height}


def build(url: str, sample: str) -> dict:
    meta = next(x for x in json.loads((HERE / "samples.json").read_text()) if x["id"] == sample); want = meta["story"]; s = Server(url); OUT.mkdir(parents=True, exist_ok=True)
    pid = next(p["id"] for p in s.get("/projects") if p["name"] == meta["name"]); v = s.get(f"/projects/{pid}")
    rows = [r | {"paper": p} for p in v["papers"] for r in p["rows"]]; shut = lambda f: f["state"] != "accept" or not f["proofs"]
    out = {"file": {k: meta.get(k) for k in ("name", "about", "pages", "credit", "source")}, "names": want.get("names", {})}
    # real questions, asked now
    out["asked"], pictures = [], {}
    for q in want["asked"]:
        a = s.get(f"/projects/{pid}/ask", {"question": q["q"]}); f = None if a["not_found"] or a["worked"] or not a["found"] or not a["found"][0]["box"] else a["found"][0]; pic = None
        if f:
            b = f["box"]; h = b["y1"] - b["y0"]; frame = (max(0, b["x0"] - .12), max(0, b["y0"] - 2.4 * h), min(1, b["x1"] + .06), min(1, b["y1"] + 2.4 * h)); k = (f["page_id"], *map(str, b.values()))
            pic = pictures.setdefault(k, None) or cut(s, f["page_id"], f"answer{len(pictures)}.jpg", frame) | {"at": at(b, frame)}; pictures[k] = pic
        out["asked"].append({"q": q["q"], "lang": q.get("lang", "en"), "text": a["text"], "none": a["not_found"], "picture": pic})
    out["lines"] = [{k: l[k] for k in ("item_no", "description", "unit", "claimed_qty", "claimed_rate", "agreed_rate", "claimed_amount", "result", "payable_amount", "waiting_amount")} for l in s.get(f"/projects/{pid}/bill")["lines"]]
    out["money"] = {k: v[k] for k in ("claimed", "payable", "held", "waiting")}; paper = lambda r, kind: r["paper"]["kind"].endswith(kind); of = lambda item, *kinds: [r for r in rows if r["item_no"] == item and r["kind"] in kinds]
    # one item on which the papers meet, and one on which they don't: the row in the book, in the agreement and in the bill, each with the places of its figures
    def strip(name: str, R: list[dict], left: float, up: float, down: float, stamps=()) -> dict:
        F = [(k, f) for r in R for k, f in r["figures"].items() if f["box"] and f["text"] and not shut(f)]; h = max(.012, sum(f["box"]["y1"] - f["box"]["y0"] for _, f in F) / len(F)); frame = (left, max(0, min(f["box"]["y0"] for _, f in F) - up * h), 1., min(1, max(f["box"]["y1"] for _, f in F) + down * h))
        return {**cut(s, R[0]["page_id"], name, frame, 2400, stamps), "title": R[0]["paper"]["title"], "figures": [{"key": k, "text": f["text"], "at": at(f["box"], frame)} for k, f in F]}
    a, c = want["agree"], want["clash"]; book = of(a["item"], "measurement", "total", "book_rate", "book_amount"); last = book[-1]["page_id"]; line = next(l for l in out["lines"] if l["item_no"] == a["item"])
    out["agree"] = {"line": line, "book": strip("agree_book.jpg", [r for r in book if r["page_id"] == last], .3, .35, .25, a.get("stamps", ())), "bill": strip("agree_bill.jpg", of(a["item"], "bill_line"), .5, 1.1, 1.1), "agreement": strip("agree_agreement.jpg", of(a["item"], "rate_line"), .5, .9, .9), "limit": of(a["item"], "rate_line")[0]["figures"]["quantity"]["text"]}
    note = s.get(f"/projects/{pid}/note")["text"]; own = re.search(rf"(?ms)^\d+\. (Item {c['item']}, .*?): (Rs [\d,.]+) held\n\s*(.*?)\n(?:\n|$)", note); assert own, "the note does not name the held item"
    out["clash"] = {"line": next(l for l in out["lines"] if l["item_no"] == c["item"]), "bill": strip("clash_bill.jpg", of(c["item"], "bill_line"), .5, 1.1, 1.1), "agreement": strip("clash_agreement.jpg", of(c["item"], "rate_line"), .5, .9, .9), "unit": {k: [round(100 * a, 2), 14, round(100 * (b - a), 2), 72] for k, (a, b) in c["unit"].items()}, "held": own[2], "why": own[3], "ends": next(l for l in note.splitlines() if l.startswith("Please send"))}
    out["tries"] = [l | {"measured": next(r["figures"]["total"]["text"] for r in reversed(of(l["item_no"], "total")) if not shut(r["figures"]["total"])), "limit": of(l["item_no"], "rate_line")[0]["figures"]["quantity"]["text"]} for l in out["lines"] if l["item_no"] in want["try"]]; assert all(l["payable_amount"] == l["claimed_amount"] for l in out["tries"]), "a line to try is not clear to pay"
    # one open question, answered now: this changes the file, so it comes last
    w = want["wanted"]; Q = s.get(f"/projects/{pid}/questions"); q = next(q for q in Q if q["where"] == w["place"]); im = Image.open(io.BytesIO(s.raw(q["context_url"].removeprefix("/api")))).convert("RGB"); im.thumbnail((1600, 1600)); im.save(OUT / "wanted.jpg", quality=88)
    said = []
    for person in s.get("/people"):      # much money hangs on some figures: then a second person has to read the same
        s.who = person["login"]; done = s.get(f"/questions/{q['id']}/answer", {"text": w["said"]}); said.append(person["name"])
        if not done.get("second_person"): break
    now = s.get(f"/projects/{pid}")
    out["wanted"] = {"image": "wanted.jpg", "w": im.width, "h": im.height, "text": q["text"], "where": q["where"], "rupees": q["rupees"], "said": w["said"], "by": said, "open": len(Q), "settled": done["settled"], "left": len(s.get(f"/projects/{pid}/questions")), "before": out["money"], "after": {k: now[k] for k in out["money"]}, "line": next(l for l in s.get(f"/projects/{pid}/bill")["lines"] if l["item_no"] == want["item"])}
    return out


if __name__ == "__main__":
    o = build(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "school"); (OUT / "story.json").write_text(json.dumps(o, ensure_ascii=False, indent=1) + "\n")
    [print(a["q"], "->", a["text"]) for a in o["asked"]]; print({k: v for k, v in o["wanted"].items() if k not in ("line",)}, o["wanted"]["line"]["result"], o["wanted"]["line"]["reason"]); print(o["clash"]["held"], o["clash"]["why"])
