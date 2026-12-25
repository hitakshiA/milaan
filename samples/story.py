"""Takes the example of the first page out of a running Milaan, so that nothing on that page is typed by hand.
usage: python samples/story.py http://127.0.0.1:8080 [sample id]
The sample's "story" in samples.json names one item and some questions. The figures, their places, the first looks, the proofs, the three papers and the answers all come from the server,
the pictures are cut from its pages. What is not proved there is not shown as proved here. Writes web/src/assets/story/. Run it again after every new reading."""
import io, json, sys, urllib.request
from decimal import Decimal
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent; OUT = HERE.parent / "web" / "src" / "assets" / "story"; WIDE = 1600
SIZES = ("length", "breadth", "depth")


class Server:
    def __init__(self, url: str): self.url = url.rstrip("/") + "/api"; self.who = self.get("/people")[0]["login"]

    def raw(self, path: str, body=None) -> bytes:
        r = urllib.request.Request(self.url + path, data=None if body is None else json.dumps(body).encode(), headers={"Content-Type": "application/json", "X-Person": getattr(self, "who", "")}); return urllib.request.urlopen(r, timeout=120).read()

    def get(self, path: str, body=None): return json.loads(self.raw(path, body))


def at(b: dict, frame=(0., 0., 1., 1.)) -> list[float]:
    """A place as percent of a picture: left, top, width, height."""
    x, y, r, l = frame; w, h = r - x, l - y; return [round(100 * v, 2) for v in ((b["x0"] - x) / w, (b["y0"] - y) / h, (b["x1"] - b["x0"]) / w, (b["y1"] - b["y0"]) / h)]


def cut(s: Server, page: str, name: str, frame=(0., 0., 1., 1.), wide: int = WIDE) -> dict:
    im = Image.open(io.BytesIO(s.raw(f"/pages/{page}/image"))).convert("RGB"); w, h = im.size; im = im.crop((round(frame[0] * w), round(frame[1] * h), round(frame[2] * w), round(frame[3] * h)))
    if im.width > wide: im = im.resize((wide, round(im.height * wide / im.width)), Image.LANCZOS)
    im.save(OUT / name, quality=88); return {"image": name, "w": im.width, "h": im.height}


def build(url: str, sample: str) -> dict:
    meta = next(x for x in json.loads((HERE / "samples.json").read_text()) if x["id"] == sample); want = meta["story"]; s = Server(url); OUT.mkdir(parents=True, exist_ok=True)
    pid = next(p["id"] for p in s.get("/projects") if p["name"] == meta["name"]); v = s.get(f"/projects/{pid}"); line = next(l for l in s.get(f"/projects/{pid}/bill")["lines"] if l["item_no"] == want["item"])
    rows = [r | {"paper": p} for p in v["papers"] for r in p["rows"]]; mine = [r for r in rows if r["item_no"] == want["item"]]; shut = lambda f: f["state"] != "accept" or not f["proofs"]
    # the page of the book with most rows of this item
    M = [r for r in mine if r["kind"] == "measurement"]; per = {}
    for r in M: per.setdefault(r["page_id"], []).append(r)
    page = max(per, key=lambda k: len(per[k])); here, before = per[page], [r for k, L in per.items() if k != page for r in L]; look = s.get(f"/pages/{page}/reading"); assert not any(shut(r["figures"]["quantity"]) for r in M), "a row is not proved"
    total = next(r["figures"]["total"] for r in mine if r["page_id"] == page and "total" in r["figures"] and not shut(r["figures"]["total"])); t = look["tables"][0]
    book = [{"id": f"r{i}", "name": r["description"], "sizes": [{"text": r["figures"][k]["text"], "at": at(r["figures"][k]["box"])} for k in SIZES if k in r["figures"]], "quantity": r["figures"]["quantity"]["text"], "at": at(r["figures"]["quantity"]["box"])} for i, r in enumerate(here, 1)]
    # the first look that was most sure of itself and wrong
    slips = [(l[0]["sure"], b["id"], l[0]["text"]) for b, r in zip(book, here) if (l := look["looks"].get(r["figures"]["quantity"]["id"])) and l[0]["text"] and l[0]["text"] != b["quantity"]]
    first = max(slips, default=None); left = [{"name": r["description"], "at": at(f["box"])} for r in mine if r["page_id"] == page for k, f in r["figures"].items() if k != "item_no" and f["box"] and shut(f)]
    out = {"file": {k: meta.get(k) for k in ("name", "about", "pages", "credit", "source")}, "item": want["item"], "what": line["description"], "unit": total["unit"],
           "book": {**cut(s, page, "book.jpg"), "title": next(r["paper"]["title"] for r in here), "rows": book, "before": str(sum((Decimal(r["figures"]["quantity"]["value"]) for r in before), Decimal(0))), "total": {"text": total["text"], "at": at(total["box"])}, "open": left,
                    "grid": {"x": [round(100 * x, 2) for x in t["x"]], "y": [[round(100 * y, 2) for y in r] for r in t["rows"][:t["head"] + len(here) + 2]], "head": t["head"]}},
           "first": first and {"id": first[1], "text": first[2], "sure": first[0]}}
    # the same item in the two printed papers
    for key, kind, fields in (("agreed", "agreement", ("quantity", "rate")), ("billed", "bill", ("qty_this_bill", "rate", "amount"))):
        r = next(r for r in mine if r["paper"]["kind"].endswith(kind) and all(f in r["figures"] and not shut(r["figures"][f]) for f in fields)); F = [r["figures"][f] for f in fields]; y0, y1 = min(f["box"]["y0"] for f in F), max(f["box"]["y1"] for f in F); h = max(y1 - y0, .012); frame = (0., max(0, y0 - 2.6 * h), 1., min(1, y1 + 2.2 * h))
        out[key] = {**cut(s, r["page_id"], f"{key}.jpg", frame, 2400), "title": r["paper"]["title"], "figures": [{"text": f["text"], "at": at(f["box"], frame)} for f in F]}
    # real questions, asked now
    out["asked"], pictures = [], {}
    for q in want["asked"]:
        a = s.get(f"/projects/{pid}/ask", {"question": q["q"]}); f = None if a["not_found"] or a["worked"] or not a["found"] or not a["found"][0]["box"] else a["found"][0]; pic = None
        if f:
            b = f["box"]; h = b["y1"] - b["y0"]; frame = (max(0, b["x0"] - .12), max(0, b["y0"] - 2.4 * h), min(1, b["x1"] + .06), min(1, b["y1"] + 2.4 * h)); k = (f["page_id"], *map(str, b.values()))
            pic = pictures.setdefault(k, None) or cut(s, f["page_id"], f"answer{len(pictures)}.jpg", frame) | {"at": at(b, frame)}; pictures[k] = pic
        out["asked"].append({"q": q["q"], "lang": q.get("lang", "en"), "text": a["text"], "none": a["not_found"], "picture": pic})
    return out


if __name__ == "__main__":
    o = build(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "school"); (OUT / "story.json").write_text(json.dumps(o, ensure_ascii=False, indent=1) + "\n")
    print("item", o["item"], "rows", len(o["book"]["rows"]), "first look", o["first"], "open", [x["name"] for x in o["book"]["open"]]); [print(a["q"], "->", a["text"]) for a in o["asked"]]
