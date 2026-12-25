"""A paper nobody thought of: one step of the reader that fails must not cost the whole page."""
import numpy as np, pytest
from milaan.reader import sheet
from milaan.reader.look import Look
from milaan.reader.page import Reading


class Says:
    """A Patram that reads nothing."""
    def ask(self, job): return Look("", [], 0., "stop")
    def many(self, jobs): return [self.ask(j) for j in jobs]
    def lean(self, *a): return [None for _ in a[0]]


def reading(monkeypatch, error):
    r = Reading("p", np.full((400, 300, 3), 255, np.uint8), Says()); monkeypatch.setattr(r, "whole", lambda: Look("Order 17", [], 1., "stop"))
    monkeypatch.setattr(r, "units", lambda: (_ for _ in ()).throw(error)); return r


def test_a_step_that_fails_is_left_out_and_put_on_record(monkeypatch):
    R = reading(monkeypatch, IndexError("list index out of range")).run(); F = [x for x in R if x["kind"] == "fault"]
    assert [f["step"] for f in F] == ["units"] and any(x["kind"] == "page" for x in R) and R[-1]["kind"] == "time"


def test_a_server_that_is_gone_is_no_fault_of_the_page(monkeypatch):
    with pytest.raises(ConnectionError): reading(monkeypatch, ConnectionError("gone")).run()


def test_closer_looks_go_to_ruled_tables_only():
    """Ruled tables that only repeat a list are taken out, and lists come behind them: so the place in the list of tables is not the number of the ruled table."""
    box = lambda r, c: sheet.Box(r, c, None, True)
    def made(grid): s = sheet.TableSheet([0, .5, 1], [(.1, .2)], 0, ["", ""], [None, "quantity"], [[box(0, 0), box(0, 1)]], grid=grid); s.boxes[0][1].looks = [{"view": "box", "text": "12", "candidates": [], "sure": .4}]; return s
    old = sheet.sheets; sheet.sheets = lambda *a: [made(3), made(None)]
    try: assert sheet.doubtful([], []) == [(3, 0, 1)]
    finally: sheet.sheets = old
