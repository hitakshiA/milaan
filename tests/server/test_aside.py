"""A cheque in the pile: set aside before anything on it is read, its picture covered, and read only when a person says so."""
import io
from PIL import Image
from conftest import until
from milaan.fake_engine import demo_files


def cheque() -> bytes:
    im = Image.new("RGB", (1200, 900), "white"); [im.paste((0, 0, 0), (x, 0, x + 6, 900)) for x in range(0, 1200, 12)]; b = io.BytesIO(); im.save(b, "PNG"); return b.getvalue()

stripes = lambda raw: (lambda im: max(im.crop((0, 100, im.width, 101)).tobytes()) - min(im.crop((0, 100, im.width, 101)).tobytes()))(Image.open(io.BytesIO(raw)).convert("L"))


def test_a_cheque_is_set_aside_covered_and_read_only_when_asked(server):
    cu = server.customer(); c = server.as_(f"clerk@{cu}"); p = c.project(); n = len(server.calls())
    c.add(p, [("cheque.png", cheque())]); c.done(p)
    assert len(server.calls()) == n, "nothing on it went to the model"
    g, = c.get(f"/projects/{p}/pages"); assert g["state"] == "aside" and c.get(f"/pages/{g['id']}")["page"]["quality"] == "private"
    paper, = c.get(f"/projects/{p}")["papers"]; assert paper["title"] == "Set aside, not read" and paper["page_ids"] == [g["id"]] and not paper["rows"] and not paper["fields"]
    note, = [x for x in c.get(f"/projects/{p}/bill")["checks"] if x["rule"] == "set_aside"]; assert note["result"] == "note" and note["steps"][0] == "cheque.png, page 1"
    for q in ("", "?original=1", "?w=1600"): r = c.http.request("GET", f"/pages/{g['id']}/image{q}"); assert r.status_code == 200 and stripes(r.content) < 40
    assert "set_aside" in [e["what"] for e in c.get(f"/projects/{p}/record")["events"]]
    assert server.as_(f"clerk@{server.customer()}").http.request("POST", f"/pages/{g['id']}/open").status_code == 404
    assert c.http.request("POST", f"/pages/{g['id']}/open").status_code == 202
    until(lambda: [x["state"] for x in c.get(f"/projects/{p}/pages")] == ["read"]); c.done(p)
    assert len(server.calls()) == n + 1 and c.get(f"/projects/{p}")["papers"][0]["title"] == "Other paper" and c.get(f"/pages/{g['id']}")["page"]["quality"] == "ok" and stripes(c.http.request("GET", f"/pages/{g['id']}/image").content) > 200
    assert [e["who"] for e in c.get(f"/projects/{p}/record")["events"] if e["what"] == "read_anyway"] == [f"clerk@{cu}"]
    assert c.http.request("POST", f"/pages/{g['id']}/open").status_code == 409 and not [x for x in c.get(f"/projects/{p}/bill")["checks"] if x["rule"] == "set_aside"]


def test_a_cheque_between_the_papers_does_not_hold_up_the_bill(server):
    c = server.as_(f"clerk@{server.customer()}"); p, q = c.full(), c.project(); c.add(q, demo_files() + [("cheque.png", cheque())]); c.done(q)
    assert {k: v["result"] for k, v in c.lines(p).items()} == {k: v["result"] for k, v in c.lines(q).items()}
