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


def book(head_box, *more):
    from milaan.types import Box, Figure, Paper, Row
    F = lambda i, n, t, b: Figure(id=i, field=n, text=t, state="accept", box=b and Box(page_id="p", **dict(zip(("x0", "y0", "x1", "y1"), b))))
    R = [Row(id="a", paper_id="b", page_id="p", order=0, kind="measurement", description="", figures={"quantity": F("a.q", "quantity", "3.20", (.7, .30, .78, .32))}),
         Row(id="h", paper_id="b", page_id="p", order=1, kind="note", description="Providing and laying plain cement concrete", figures={"item_no": F("h.i", "item_no", "4", head_box)}),
         Row(id="c", paper_id="b", page_id="p", order=2, kind="measurement", description="", figures={"quantity": F("c.q", "quantity", "7.35", (.7, .45, .78, .47))})]
    return [Paper(id="b", project_id="x", kind="measurement_book", title="Book", page_ids=["p"], rows=[R[i] for i in (more or (0, 1, 2))])]


def heading(papers, reads):
    from milaan.build.trace import headings
    headings(papers, {"p": reads}); b = next(r for r in papers[0].rows if r.id == "h").figures["item_no"].box; return b and (b.x0, b.y0, b.x1, b.y1)


def test_an_item_number_stands_where_a_look_shows_it():
    """Worked out from the order of the rows, 14 of 24 such places were empty paper in a sample of city books."""
    guess = (.0, .78, 1., .81); line = look("line", (.1, .36, .9, .39), "4) Providing and laying in position plain cement"); other = look("line", (.1, .52, .9, .55), "14) Providing and laying in position plain cement")
    assert heading(book(guess), [other, line]) == (.1, .36, .9, .39)
    assert heading(book(guess), [other]) == (.03, .32, .97, .45)                                  # no look shows it: between the rows above and below
    assert heading(book(guess, 0, 1), [other]) is None and heading(book(guess), [look("cell", (.05, .60, .1, .62), "4")]) == (.03, .32, .97, .45)      # another 4 somewhere else is not it
    assert heading(book((.05, .37, .07, .39)), []) == (.05, .37, .07, .39)                         # so tight a place was found, not worked out


def test_the_total_at_the_head_of_a_paper_and_in_its_row_is_one_figure():
    from milaan.build.papers import once
    from milaan.types import State
    P = book(None); f = P[0].rows[2].figures["quantity"]; P[0].fields = {"total": f.model_copy(), "date": f.model_copy(update={"id": "d"})}; once(P); f.state = State.REVIEW
    assert P[0].fields["total"].state == State.REVIEW and P[0].fields["date"].state == State.ACCEPT
