"""A figure's place on the page: the tightest look that shows it, never the whole line when one place is known."""
from milaan.build.trace import seen

box = lambda x0, y0, x1, y1: {"page_id": "p", "x0": x0, "y0": y0, "x1": x1, "y1": y1}
look = lambda kind, b, text, more=(): {"kind": kind, "box": box(*b), "text": text, "candidates": [{"text": text, "p": .9}, *({"text": t, "p": p} for t, p in more)], "finish": "stop"}
TABLE = "<table><tr><td>Sqm</td><td>15.60</td><td>103.88</td></tr><tr><td>Sqm</td><td>55.98</td><td>3110.04</td></tr></table>"
LINE = (.50, .5151, .98, .5443)


def places(reads):
    E, _ = seen(reads); return {str(v): [(s.line, s.box.x0, s.box.y0) for s in S] for v, S in E.items()}


def test_a_line_that_was_read_as_a_table_gives_way_to_the_look_at_the_figure_itself():
    alone = places([look("line", LINE, TABLE)]); assert alone["15.60"][0][0] and alone["15.60"][0][1] == .50          # nothing better is known
    both = places([look("line", LINE, TABLE), look("print", (.651, .507, .677, .518), "15.60"), look("print", (.842, .506, .869, .516), "15.60")])
    assert sorted(both["15.60"]) == [(False, .651, .507), (False, .842, .506)]                                      # the page is a little warped: the line lies just under its figures
    assert both["103.88"][0][0]                                                                                      # no look of its own: the line stays


def test_the_same_figure_one_row_further_down_does_not_take_its_place():
    p = places([look("line", LINE, TABLE), look("print", (.651, .545, .677, .556), "15.60")]); assert any(line for line, *_ in p["15.60"]) and len(p["15.60"]) == 2


def test_a_long_row_of_digits_is_no_figure():
    """Two amounts read as one number of twenty digits must not end up in a sum."""
    from milaan.solve.figures import value
    assert value("4438000044380000443800") is None and value("99999999999x99999999999") is None and value("99999999999.00") is not None
