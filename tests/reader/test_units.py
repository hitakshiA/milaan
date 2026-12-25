"""Units seen by a look at one line: each goes to the line it stands on, and to none when it stands between two."""
from milaan.reader.printed import _units
from milaan.reader.units import by_line, shown

LINES = {"a": [(.6, .10), (.7, .102)], "b": [(.6, .15)], "c": [(.6, .30)]}


def test_each_unit_goes_to_its_line():
    assert by_line(LINES, [("cum", .5, .104), ("sqm", .5, .146), ("cum", .5, .318)]) == {"a": {"cum"}, "b": {"sqm"}, "c": {"cum"}}


def test_half_way_belongs_to_nobody():
    assert by_line(LINES, [("cum", .5, .125), ("sqm", .5, .22)]) == {}


def test_only_units_count():
    box = lambda y: {"x0": .5, "x1": .54, "y0": y - .005, "y1": y + .005}; look = lambda t, y, kind="line": {"kind": kind, "text": t, "box": box(y), "finish": "stop"}
    assert [u for u, _, _ in shown([look("Cum", .1), look("Sq.m", .2), look("12.50 Cum", .3), look("Cement mortar", .4), look("Cum", .5, "page")])] == ["cum", "sqm", "cum"]


def test_the_unit_column_is_where_the_units_are():
    """Seen on a real bill: the heading "Unit" came out one column to the left, over nothing, and the units under "Previous, quantity"."""
    rows = [["", "Cum", "", "23.63"], ["", "Sqm", "", "9.00"], ["", "Cum", "", "14.18"]]
    assert _units(rows, ["unit", "qty_last_bill", "previous_amount", "qty_this_bill"]) == [None, "unit", "previous_amount", "qty_this_bill"]
    assert _units(rows, [None, "unit", None, "quantity"]) == [None, "unit", None, "quantity"]
