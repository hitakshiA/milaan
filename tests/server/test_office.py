"""The everyday work around the bills: list and search, names, done, bin, pages put right, notes, the zip, the inbox folder."""
import io, json, time, zipfile
import httpx, pytest
from PIL import Image
from milaan.inbox import Inbox
from milaan.office import Office
from conftest import until


def names(c, **q) -> list[str]: return [x["name"] for x in c.get("/projects", params=q)]


def test_the_list_finds_a_bill_by_what_is_written_on_its_papers(server, clerk):
    a, b = clerk.full(), clerk.project(name="Lamp posts, ring road")
    item = next(x["description"] for x in clerk.get(f"/projects/{a}/bill")["lines"] if x["description"])
    word = max(item.split(), key=len).strip(",.;").lower()
    assert a in [x["id"] for x in clerk.get("/projects", params={"q": word})] and b not in [x["id"] for x in clerk.get("/projects", params={"q": word})]
    assert names(clerk, q="RING lamp") == ["Lamp posts, ring road"] and names(clerk, q="100%_nothing") == []
    x = next(x for x in clerk.get("/projects") if x["id"] == a); full = clerk.get(f"/projects/{a}")
    assert {k: x[k] for k in ("claimed", "payable", "held", "waiting")} == {k: full[k] for k in ("claimed", "payable", "held", "waiting")}
    assert x["questions"] == len(clerk.get(f"/projects/{a}/questions")) and x["pages"] and x["cover"]
    money = [float(p["claimed"]) for p in clerk.get("/projects", params={"order": "money"})]; assert money == sorted(money, reverse=True)


def test_name_done_bin_and_back(server, clerk, clerk2):
    pid = clerk.full(name="Old name"); clerk.post(f"/projects/{pid}", {"name": "  New   name "}); assert clerk.get(f"/projects/{pid}")["name"] == "New name"
    clerk.post(f"/projects/{pid}", {"name": "   "}, 422)
    clerk.post(f"/projects/{pid}", {"done": True}, 409); clerk.post(f"/projects/{pid}", {"done": True, "why": "settled on paper"}); assert "New name" not in names(clerk, q="new name") and names(clerk, show="done", q="new name") == ["New name"]
    clerk.post(f"/projects/{pid}", {"done": False}); assert names(clerk, q="new name") == ["New name"]
    assert clerk.http.delete(f"/projects/{pid}").json()["days"] == 30
    assert names(clerk, q="new name") == [] and names(clerk, show="bin", q="new name") == ["New name"] and clerk.get(f"/projects/{pid}")["gone_at"]
    line = clerk.get(f"/projects/{pid}/bill")["lines"][0]["id"]; clerk.post(f"/lines/{line}/decision", {"decision": "held", "reason": "x"}, 409); clerk.post(f"/projects/{pid}/notes", {"text": "late"}, 409)
    clerk2.post(f"/projects/{pid}/restore", {}); assert names(clerk, q="new name") == ["New name"]
    said = [(e["what"], e["who"]) for e in clerk.get(f"/projects/{pid}/record")["events"]]
    for x in (("renamed", "clerk@demo"), ("finished", "clerk@demo"), ("taken_up_again", "clerk@demo"), ("put_in_bin", "clerk@demo"), ("taken_from_bin", "clerk2@demo")): assert x in said


def test_deleted_for_good_leaves_only_the_sealed_history(server, clerk, engineer):
    pid = clerk.full(name="To go"); page = clerk.get(f"/projects/{pid}/pages")[0]["id"]; stays = clerk.full(name="Same papers")
    assert engineer.http.delete(f"/projects/{pid}?for_good=true").status_code == 409, "not in the bin yet"
    clerk.http.delete(f"/projects/{pid}"); assert clerk.http.delete(f"/projects/{pid}?for_good=true").status_code == 403
    r = engineer.http.delete(f"/projects/{pid}?for_good=true"); assert r.status_code == 200, r.text
    clerk.get(f"/pages/{page}", 404); assert "To go" not in names(clerk, show="bin")
    for t in ("page", "file", "state", "answer", "decision", "remark"): assert server.sql(f"select count(*) from milaan.{t} where project_id = %s", pid)[0][0] == 0, t
    rec = clerk.get(f"/projects/{pid}/record"); assert rec["sealed"] and rec["events"][-1]["what"] == "deleted_for_good"
    for g in clerk.get(f"/projects/{stays}/pages"): assert clerk.http.get(g["image_url"].removeprefix("/api")).status_code == 200, "the other bill has the same papers and keeps its pictures"


def test_other_offices_see_nothing(server, clerk):
    pid = clerk.full(); other = server.as_("clerk@other"); page = clerk.get(f"/projects/{pid}/pages")[0]["id"]
    for path, body in ((f"/projects/{pid}", {"name": "mine"}), (f"/projects/{pid}/restore", {}), (f"/projects/{pid}/notes", {"text": "hello"}), (f"/pages/{page}", {"turn": 90})): other.post(path, body, 404)
    assert other.http.delete(f"/projects/{pid}").status_code == 404 and other.http.get(f"/projects/{pid}/bundle.zip").status_code == 404 and pid not in [x["id"] for x in other.get("/projects")]


def test_a_page_is_turned_and_read_again(clerk):
    pid = clerk.full(); g = clerk.get(f"/projects/{pid}/pages")[0]
    x = clerk.post(f"/pages/{g['id']}", {"turn": 90}, None); assert x["read_again"]
    clerk.done(pid); h = next(p for p in clerk.get(f"/projects/{pid}/pages") if p["id"] == g["id"]); assert (h["width"], h["height"]) == (g["height"], g["width"]) and h["image_url"] != g["image_url"]
    with Image.open(io.BytesIO(clerk.http.get(h["image_url"].removeprefix("/api")).content)) as im: assert im.size == (h["width"], h["height"])
    clerk.post(f"/pages/{g['id']}", {"turn": 270}, None); clerk.done(pid); back = next(p for p in clerk.get(f"/projects/{pid}/pages") if p["id"] == g["id"]); assert (back["width"], back["height"]) == (g["width"], g["height"])
    clerk.post(f"/pages/{g['id']}", {"turn": 45}, 422)
    assert [e["after"] for e in clerk.get(f"/projects/{pid}/record")["events"] if e["what"] == "page_turned"] == ["90 degrees", "270 degrees"]


def test_a_page_that_does_not_belong_is_left_out_and_put_back(clerk):
    pid = clerk.full(); before = clerk.get(f"/projects/{pid}"); book = next(p for p in before["papers"] if p["kind"] == "measurement_book")
    paid = before["payable"]; clerk.post(f"/pages/{book['page_ids'][0]}", {"out": True, "whole_paper": True}, None)
    now = until(lambda: (p := clerk.get(f"/projects/{pid}"))["progress"]["stage"] == "done" and p); assert not any(p["kind"] == "measurement_book" for p in now["papers"]) and float(now["payable"]) < float(paid)
    assert {g["state"] for g in clerk.get(f"/projects/{pid}/pages") if g["id"] in book["page_ids"]} == {"out"}
    for g in book["page_ids"]: clerk.post(f"/pages/{g}", {"out": False}, None)
    again = clerk.done(pid); assert again["payable"] == paid


def test_a_person_says_that_a_row_is_missing(clerk):
    pid = clerk.full(); book = next(p for p in clerk.get(f"/projects/{pid}")["papers"] if p["kind"] == "measurement_book"); g = book["page_ids"][0]; before = clerk.done(pid); assert float(before["held"]) > 0
    clerk.post(f"/pages/{g}", {"rows_missing": True}, None); now = clerk.done(pid); assert next(p for p in now["papers"] if g in p["page_ids"])["short_pages"] == [g] and float(now["held"]) <= float(before["held"])
    assert next(x for x in clerk.get(f"/projects/{pid}/pages") if x["id"] == g)["rows_missing"]
    clerk.post(f"/pages/{g}", {"rows_missing": False}, None); assert clerk.done(pid)["held"] == before["held"]
    assert [e["what"] for e in clerk.get(f"/projects/{pid}/record")["events"] if e["what"].startswith("row")] == ["row_missing", "rows_complete"]


def test_a_person_says_which_paper_it_is(clerk):
    pid = clerk.full(); p = next(p for p in clerk.get(f"/projects/{pid}")["papers"] if p["kind"] == "agreement")
    clerk.post(f"/pages/{p['page_ids'][0]}", {"kind": "last_bill", "whole_paper": True}, None); now = clerk.done(pid)
    assert next(x for x in now["papers"] if p["page_ids"][0] in x["page_ids"])["kind"] == "last_bill"
    clerk.post(f"/pages/{p['page_ids'][0]}", {"kind": "", "whole_paper": True}, None); assert next(x for x in clerk.done(pid)["papers"] if p["page_ids"][0] in x["page_ids"])["kind"] == "agreement"
    clerk.post(f"/pages/{p['page_ids'][0]}", {"kind": "love_letter"}, 422)


def test_notes_and_the_zip(clerk, clerk2):
    pid = clerk.full(name="With notes"); line = clerk.get(f"/projects/{pid}/bill")["lines"][0]["id"]
    clerk.post(f"/projects/{pid}/notes", {"text": "Called the contractor, the second book comes on Monday."}, 201); clerk2.post(f"/projects/{pid}/notes", {"text": " Seen on site. ", "line_id": line}, 201)
    clerk.post(f"/projects/{pid}/notes", {"text": "  "}, 422); clerk.post(f"/projects/{pid}/notes", {"text": "x", "line_id": "line_nowhere"}, 404)
    assert [(n["who"], n["text"], n["line_id"]) for n in clerk.get(f"/projects/{pid}/notes")] == [("clerk@demo", "Called the contractor, the second book comes on Monday.", None), ("clerk2@demo", "Seen on site.", line)]
    r = clerk.http.get(f"/projects/{pid}/bundle.zip"); assert r.status_code == 200
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        have = z.namelist(); assert z.testzip() is None and {"result.xlsx", "result.json", "figures.csv", "history.json", "note to the contractor.html"} <= set(have) and len([n for n in have if n.startswith("papers/")]) == len(set(have)) - 6
        assert json.loads(z.read("history.json"))["sealed"] and "noted" in [e["what"] for e in json.loads(z.read("history.json"))["events"]]
        assert "ask" not in [row.split(",")[4] for row in z.read("figures.csv").decode("utf-8-sig").splitlines()[1:] if row.count(",") == 6 and row.split(",")[3]], "a figure nobody confirmed shows no text"


def test_the_machine_and_the_office(server, clerk, engineer):
    clerk.full(name="So that there are pages"); m = clerk.get("/system"); assert m["pages"] and m["disk_free"] and m["health"]["database"] and m["seconds_per_page"] is not None
    o = clerk.get("/office"); assert o["mode"] == "shadow" and o["counts"]["open"] >= 0
    clerk.post("/office", {"name": "x"}, 403); engineer.post("/office", {"auto_cap": 500}, 422)
    assert float(engineer.post("/office", {"auto_cap": 500, "why": "small bills"})["auto_cap"]) == 500; engineer.post("/office", {"auto_cap": 0, "why": "back"})


def test_the_inbox_folder(server, clerk, tmp_path):
    from milaan.fake_engine import demo_files
    flow = server.app.state.flow; cu = clerk.login.split("@")[1]; box = Inbox(flow, tmp_path / "in", cu); box.folder.mkdir(); (box.folder / "taken").mkdir(); (box.folder / "refused").mkdir()
    d = box.folder / "Culvert at km 4"; d.mkdir(); files = demo_files("construction")
    for n, data in files[:2]: (d / n).write_bytes(data)
    (box.folder / "letter.pdf").write_bytes(b"this is no pdf")
    assert box.look() == 0, "still being copied, as far as we know"
    for p in box.seen: box.seen[p] = (box.seen[p][0], box.seen[p][1] - 60)
    (d / files[0][0]).write_bytes(files[0][1] + b"\n"); assert box.look() == 0 and d.exists(), "one file changed: the whole folder waits"
    for p in box.seen: box.seen[p] = (box.seen[p][0], box.seen[p][1] - 60)
    assert box.look() == 2 and not d.exists() and {p.name for p in (box.folder / "taken" / "Culvert at km 4").iterdir()} == {n for n, _ in files[:2]}
    assert (box.folder / "refused" / "letter.pdf").exists() and (box.folder / "refused" / "letter.pdf.why.txt").read_text().strip()
    pid = next(x["id"] for x in clerk.get("/projects", params={"q": "culvert"})); clerk.done(pid)
    d.mkdir(); (d / files[2][0]).write_bytes(files[2][1]); box.look()
    for p in box.seen: box.seen[p] = (box.seen[p][0], box.seen[p][1] - 60)
    box.look(); assert len(clerk.get("/projects", params={"q": "culvert"})) == 1, "a paper that comes later joins the same bill"


def test_the_bin_empties_itself(server, clerk):
    pid = clerk.full(name="Forgotten"); clerk.http.delete(f"/projects/{pid}"); o = Office(server.app.state.flow); o.empty_bin(); assert "Forgotten" in names(clerk, show="bin")
    server.sql("update milaan.project set gone_at = now() - interval '31 days' where id = %s", pid); assert o.empty_bin() == 1 and "Forgotten" not in names(clerk, show="bin")
