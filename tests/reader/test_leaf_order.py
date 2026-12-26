"""A book scanned from the back, with one leaf the wrong way round: two different swaps make one more total fit, and only one of them is right."""
from types import SimpleNamespace as N
from milaan.build import form
from milaan.build.form import Block, Draft
from milaan.build.view import Spot


def _row(q, **sizes):
    s = lambda t: Spot([{"view": "row", "text": t, "candidates": []}])
    return Draft("r", "p", "measurement", "", "1", {**{k: s(v) for k, v in sizes.items()}, "quantity": s(q)})


def _total(t):
    return Draft("t", "p", "part_total", "", "1", {"total": Spot([{"view": "row", "text": t, "candidates": []}])})


def test_a_total_that_fits_after_one_row_takes_the_product_of_its_sizes_counts_half(monkeypatch):
    rows = [_row("142.38"), _row("50.60", length="24.00", depth="2.10")]; clean = [_row("142.38"), _row("50.40")]; other = [_row("142.38"), _row("50.60")]
    for R, want in ((clean, 1.), (rows, .5), (other, 0.)):
        monkeypatch.setattr(form, "blocks", lambda *a, R=R: ([Block("1", rows=R, sums=[("gross", _total("192.78"))])], []))
        assert form._closed([], {}) == want


def test_the_leaf_that_explains_more_totals_is_turned_round(monkeypatch):
    pages = [N(name=n, whole="", lines=[]) for n in "abcdef"]; good = "abcedf"
    score = {"abcdef": 8., "abdcef": 9., "abcedf": 9.5}
    monkeypatch.setattr(form, "_heads", lambda *a: []); monkeypatch.setattr(form, "_rows", lambda V: []); monkeypatch.setattr(form, "_cuts", lambda R: ()); monkeypatch.setattr(form, "_place", lambda *a: (0., {})); monkeypatch.setattr(form, "_order", lambda *a: []); monkeypatch.setattr(form, "_touches", lambda a, b: True)
    monkeypatch.setattr(form, "_closed", lambda V, known: score.get("".join(v.name for v in V), 0.))
    assert "".join(v.name for v in form._in_order(pages, {}, {})) == good
