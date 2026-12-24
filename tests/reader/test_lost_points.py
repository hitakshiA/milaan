"""A faint copy loses the point of 15.00 and of 2.70 in the same row. The row still multiplies out, and must not count as proved."""
from milaan.build.prove import _points, _repoint
from milaan.build.rows import Draft
from milaan.build.view import Spot
from milaan.solve.figures import Read, field_of


def _d(**t): return Draft("r", "p", "measurement", figs={k: Spot([{"view": "box", "text": v, "candidates": []}]) for k, v in t.items()})


def test_columns_with_places():
    R = [_d(number="1", length="24.00", quantity="4.80")] * 4 + [_d(number="2", length="1500", quantity="270")]
    assert _points(R) == {"length", "quantity"}


def test_both_readings_stay_and_weigh_the_same():
    f = _repoint(field_of([Read("1500", "box", [])])); by = {c.text: c.lp for c in f.cands}
    assert abs(by["1500"] - by["15.00"]) < 1e-9 and max(by, key=by.get) in ("1500", "15.00")
    g = field_of([Read("15.00", "box", [])]); assert _repoint(g) is g
