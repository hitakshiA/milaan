"""Uploads: the same thing twice costs nothing, broken things say so in plain words."""
import io, os, threading, time
from pathlib import Path
import pytest
from PIL import Image
from conftest import until
from milaan.fake_engine import demo_files
from milaan.store import sha
from milaan.store.blobs import Blobs

pick = lambda *names: [f for f in demo_files() if f[0].removesuffix(".pdf") in names]


def png(shade=200, size=(900, 1200)) -> bytes: b = io.BytesIO(); Image.new("RGB", size, (shade, shade, 200)).save(b, "PNG"); return b.getvalue()


def test_same_upload_twice_is_one_upload(server):
    c = server.as_(f"clerk@{server.customer()}"); p = c.project(); a = c.add(p, pick("agreement", "ra-3")); c.done(p); n = len(server.calls())
    b = c.add(p, pick("ra-3", "agreement")); assert a["job_id"] == b["job_id"] and a["pages"] == b["pages"] == 4 and all(f["already_here"] for f in b["files"])
    c.done(p); assert len(server.calls()) == n and len(c.get(f"/projects/{p}")["papers"]) == 2


def test_same_file_twice_in_one_upload_and_by_two_people_at_once(server):
    cu = server.customer(); a, b = server.as_(f"clerk@{cu}"), server.as_(f"clerk2@{cu}"); p = a.project(); f = pick("ra-2"); n = len(server.calls()); out = []
    t = [threading.Thread(target=lambda c=c: out.append(c.add(p, f + f))) for c in (a, b, a, b)]; [x.start() for x in t]; [x.join() for x in t]
    a.done(p); assert len({o["job_id"] for o in out}) == 1 and len(a.get(f"/projects/{p}")["papers"]) == 1 and len(server.calls()) - n == 12
    assert server.sql("select count(*) from page where project_id = %s", p) == [(2,)]


def test_page_seen_before_is_not_read_again_in_another_project(server):
    c = server.as_(f"clerk@{server.customer()}"); one = c.full(); n = len(server.calls()); two = c.full()
    assert len(server.calls()) == n and {k: v["result"] for k, v in c.lines(one).items()} == {k: v["result"] for k, v in c.lines(two).items()}
    ids = [{f["id"] for p in c.get(f"/projects/{x}")["papers"] for r in p["rows"] for f in r["figures"].values()} for x in (one, two)]; assert not ids[0] & ids[1]
    assert c.get(f"/projects/{two}/costs")["pages_reused"] == 26


@pytest.mark.parametrize("name, data, status, code", [("notes.txt", b"hello there", 415, "file_kind"), ("a.pdf", b"%PDF-1.7 not really", 422, "file_broken"), ("empty.pdf", b"", 422, "file_empty"), ("photo.heic", b"\0\0\0\x18ftypheic" + b"\0" * 40, 415, "file_kind"), ("cut.png", png()[:300], 415, "file_kind"), ("big.pdf", b"%PDF-" + b"0" * (6 << 20), 413, "file_too_large")])
def test_bad_files_are_refused_at_the_door(clerk, name, data, status, code):
    r = clerk.add(clerk.project(), [(name, data)], status=status); assert r["code"] == code and name.split(".")[0] in r["error"]


def test_a_page_that_cannot_be_read_stops_automatic_payment_and_can_be_tried_again(server):
    cu = server.customer("live", "9999999"); c = server.as_(f"clerk@{cu}"); p = c.project(); c.add(p, demo_files() + [("break-read.png", png(90)), ("break-prepare.png", png(91))])
    c.done(p); b = c.get(f"/projects/{p}/bill"); top = b["checks"][0]; assert top["rule"] == "page_not_read" and top["result"] == "cannot_check" and len(top["steps"]) == 3
    assert {x["decision"] for x in b["lines"]} == {None}, "nothing may be paid by itself while a page is unread"
    r = c.add(p, [("break-read.png", png(90))]); assert r["files"][0]["already_here"]; until(lambda: server.sql("select tries, status from page where project_id = %s and tries > 0", p) == [(1, "failed")])


def test_file_names_cannot_leave_the_folder(server, clerk):
    p = clerk.project(); r = clerk.add(p, [("../../etc/passwd<b>.png", png(33))]); assert r["files"][0]["name"] == "passwd<b>.png"; clerk.done(p)
    b = Blobs("dir", server.folder); pytest.raises(ValueError, b.path, "../../../etc/passwd")


def test_s3_keeps_the_customers_apart_and_checks_what_comes_back(tmp_path):
    class S3:
        def __init__(self): self.kept, self.calls = {}, []
        def put_object(self, **k): self.kept[k["Key"]] = k["Body"]; self.calls.append(k)
        def get_object(self, Bucket, Key): return {"Body": io.BytesIO(self.kept[Key])}
    s = S3(); b = Blobs("s3://box/pages", tmp_path / "a", "key-1", s); name = b.put("demo", b"ink", ".png"); assert name == f"demo/{sha(b'ink')}.png" and s.calls[0]["SSEKMSKeyId"] == "key-1" and list(s.kept) == ["pages/" + name]
    other = Blobs("s3://box/pages", tmp_path / "b", "key-1", s); assert other.path(name).read_bytes() == b"ink"
    s.kept["pages/" + name] = b"changed"; pytest.raises(ValueError, Blobs("s3://box/pages", tmp_path / "c", "", s).path, name)


def test_pictures_of_a_killed_step_are_removed_and_a_running_one_is_left(tmp_path):
    B = Blobs("dir", tmp_path)
    with B.work() as now:
        dead = Path(now).parent / "step-dead"; dead.mkdir(); (dead / "page.jpg").write_bytes(b"x"); os.utime(dead, (time.time() - 7 * 3600,) * 2)
        assert Path(now).is_relative_to(tmp_path) and B.sweep() == 1 and not dead.exists() and Path(now).exists()
    assert not Path(now).exists() and B.sweep() == 0
