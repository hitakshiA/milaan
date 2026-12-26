"""Papers added while the model server is still loading. A question nobody answered is not a no: the page is not upright, is no page without stamps, and is not free of bank papers because of it."""
import httpx, numpy as np, pytest
from milaan import patram_engine
from milaan.reader import finder, look
from milaan.reader.finder import Finder
from milaan.reader.leaves import leaves
from milaan.reader.look import Job, Look, Patram, wait_for
from milaan.reader.prepare import prepare
from tests.reader.test_pages_set_aside import page

IM = np.full((400, 300, 3), 255, np.uint8)


def patram(monkeypatch, answer) -> Patram:
    monkeypatch.setattr(look.time, "sleep", lambda s: None); p = Patram(["http://reader"], threads=4); p.http = httpx.Client(transport=httpx.MockTransport(answer)); return p


def gone(r): raise httpx.ConnectError("connection refused", request=r)
def loading(r): return httpx.Response(503)
def no_such_model(r): return httpx.Response(404)
def will_not_take_it(r): return httpx.Response(400)


@pytest.mark.parametrize("answer", [gone, loading, no_such_model])
def test_no_answer_is_an_error_and_no_page_comes_out(monkeypatch, tmp_path, answer):
    p = patram(monkeypatch, answer)
    with pytest.raises(ConnectionError): p.lean([IM], "?", "yes", "no")
    with pytest.raises(ConnectionError): leaves(IM, p)
    with pytest.raises(ConnectionError): prepare("p", "a.png", page(), str(tmp_path), p)
    assert not list(tmp_path.iterdir())


def test_a_picture_patram_will_not_take_is_no_missing_server(monkeypatch):
    asked = []; p = patram(monkeypatch, lambda r: asked.append(1) or will_not_take_it(r)); assert p.lean([IM], "?", "yes", "no") == [None] and p.ask(Job(IM)).text.startswith("refused") and leaves(IM, p) == [(0., 1.)] and len(asked) == 3      # and it is not asked four times


def test_a_finder_that_is_gone_is_no_page_without_stamps(monkeypatch):
    monkeypatch.setattr(finder.time, "sleep", lambda s: None); f = Finder("http://helpers")
    for answer in (gone, loading):
        f.http = httpx.Client(transport=httpx.MockTransport(answer))
        with pytest.raises(ConnectionError): f(IM)
    f.http = httpx.Client(transport=httpx.MockTransport(will_not_take_it)); assert f(IM) == []


def test_papers_wait_until_the_server_has_loaded(monkeypatch):
    said = iter([None, 503, 200]); slept = []
    def get(url, timeout):
        assert url == "http://reader/health"; s = next(said)
        if s is None: raise httpx.ConnectError("connection refused")
        return httpx.Response(s)
    monkeypatch.setattr(look.httpx, "get", get); monkeypatch.setattr(look.time, "sleep", slept.append); wait_for(["http://reader/"]); assert len(slept) == 2
    monkeypatch.setattr(look.httpx, "get", lambda url, timeout: httpx.Response(503))
    with pytest.raises(ConnectionError): wait_for(["http://reader"], most=0.)


def test_the_engine_waits_before_it_opens_a_file_and_before_it_reads_a_page(monkeypatch, tmp_path):
    monkeypatch.setenv("MILAAN_PATRAM", "http://a"); monkeypatch.setenv("MILAAN_PATRAM_2", "http://b"); monkeypatch.setenv("MILAAN_HELPERS", "http://h"); waited = []
    class Stop(Exception): pass
    def wait(urls):
        waited.append(urls)
        if urls == ["http://h"]: raise Stop
    monkeypatch.setattr(look, "wait_for", wait); e = patram_engine.PatramEngine(); import cv2; cv2.imwrite(str(tmp_path / "a.png"), IM)
    from milaan.types import Page
    with pytest.raises(Stop): e.read(Page(id="p-1", paper_id=None, file_name="a.png", number=1, image_url=str(tmp_path / "a.png"), original_url="", width=300, height=400, quality="ok", quality_reason=None, marks=[]))
    assert waited == [["http://a"], ["http://b"], ["http://h"]]
    monkeypatch.setattr(look, "wait_for", lambda urls: (_ for _ in ()).throw(Stop))
    with pytest.raises(Stop): e.prepare("p", "a.png", page(), str(tmp_path))
