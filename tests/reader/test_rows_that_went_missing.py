"""A book of 173 name boards, one on every line, of which only 138 arrived. The bill was right, and it was told that the book claims too much. Every way in which a line got lost has a test here."""
from types import SimpleNamespace as N
from milaan.build import form
from milaan.build.sort import in_place, leaves
from milaan.build.view import cut_off
from milaan.reader.led import Bit, Cell, LedRow, _read_twice, body
from milaan.reader.sheet import two_in_one

OURS = ["date", "description", "number", "length", "breadth", "depth", "quantity", "reference"]; STREETS = ("Lake road", "Temple road", "Station road", "Well street", "School street")
TOP = '<tr><td rowspan="2">Date</td><td rowspan="2">Full description, etc. of work</td><td colspan="{n}">Dimensions</td><td rowspan="2">Contents</td><td rowspan="2">Reference to last Measurement</td></tr><tr><td>Number</td><td>Length</td><td>Breadth</td><td>Depth</td></tr>'
LINES = "".join(f"<tr><td></td><td>{s}</td><td>1x1</td><td></td><td></td><td></td><td>1</td><td>nos</td></tr>" for s in STREETS)


def _boards(rows): return [(r.get("description"), r.get("number"), r.get("quantity")) for r in rows]


WANT = [(s, "1x1", "1") for s in STREETS]


def test_dimensions_written_over_three_columns_instead_of_four():
    assert _boards(body(f"<table>{TOP.format(n=4)}{LINES}</table>", OURS)[0]) == WANT
    assert _boards(body(f"<table>{TOP.format(n=3)}{LINES}</table>", OURS)[0]) == WANT


def test_what_is_printed_above_the_form_was_written_into_the_table():
    above = "".join(f"<tr><td></td><td></td><td>{t}</td><td></td><td></td><td></td><td></td><td></td><td></td></tr>" for t in ("Measurement Book", "No. E", "Name of work ...", "Name of Contractor ...", "Date of commencement of work ..."))
    head = "<tr><td></td><td>Date</td><td>Full description, etc. of work</td><td>Number</td><td>Dimensions</td><td>Depth</td><td>Contents</td><td>Reference to last Measurement</td></tr><tr><td></td><td>1</td><td>2</td><td>3</td><td>Length</td><td>Breadth</td><td>6</td><td>7</td><td>8</td></tr>"
    assert _boards(body(f"<table>{above}{head}{LINES.replace('<tr><td></td>', '<tr><td></td><td></td>')}</table>", ["date", None, None, *OURS[1:-1]])[0]) == WANT


def _reads(page, c5="Depth 6 Contents 7", c6="Reference to last Measurement 8"):
    return [{"kind": "head", "table": 0, "col": c, "text": t} for c, t in enumerate(("Date 1", "Full description 2", "Number 3", "Length 4", "Breadth 5", c5, c6))] + [{"kind": "page", "text": page}]


def test_a_column_with_two_headings_holds_the_contents_when_the_page_knows_no_depth():
    page = f"<table>{TOP.format(n=4)}{LINES}</table>"; ours = OURS[:-1]; H = [""] * 7
    assert two_in_one(ours, H, _reads(page), 0) == [*OURS[:5], "quantity", "reference"]
    assert two_in_one(ours, H, _reads(page, "Depth 6", "Contents 7"), 0) == ours                                                     # each column has its own heading
    assert two_in_one(ours, H, _reads(page.replace("<td></td><td>1</td><td>nos", "<td>0.15</td><td>1</td><td>nos")), 0) == ours      # there are depths on this page


def _line(y, **cells):
    return LedRow({n: Cell([{"view": "page", "text": t, "candidates": []}], {"page_id": "p", "x0": 0., "y0": y / 20, "x1": 1., "y1": (y + 1) / 20}) for n, t in cells.items()}, (y / 20, (y + .9) / 20))


def test_a_board_without_its_quantity_stays_and_a_person_is_asked():
    R = [_line(0, description="1. Supplying and fixing of steel name boards on two posts"), *(_line(k + 1, description=s, number="1x1", **({} if k == 3 else {"quantity": "1"})) for k, s in enumerate(STREETS)), _line(7, label="Net qty", quantity="5.00")]
    (b, *_), _ = form.blocks([N(page=N(id="p"), sheets=[N(led=R, x=[0., 1.])], sheaf="p", key="")], {"1": ["Supplying and fixing of steel name boards on two posts"]}, {})
    assert [d.words for d in b.rows] == list(STREETS) and [bool(d.figs["quantity"].looks) for d in b.rows] == [True, True, True, False, True]


def test_a_line_that_both_halves_of_the_page_have_counts_once():
    at = lambda k: {"page_id": "p", "x0": .4, "x1": .45, "y0": k / 20, "y1": (k + .6) / 20}; look = {"view": "box", "text": "1x1", "candidates": []}
    rows = [_line(k, number="1x1", quantity="1") for k in (1, 2, 3, 4, 4, 5, 6)]; rows[4].only = "half"; B = [Bit(k, 2, at(k), [look], .03) for k in (1, 2, 3, 4, 5, 6)]; own = [0, 1, 2, 3, 5, 6]; found = {(i, "number"): (b, 1.) for i, b in zip(own, B)}; mid = [1.3 / 20, 2.3 / 20, 3.3 / 20, 4.3 / 20, 4.8 / 20, 5.3 / 20, 6.3 / 20]
    for b in B: b.taken = True
    assert _read_twice(rows, found, mid, {"number": B}, 0.) == {4}
    free = Bit(9, 2, {**at(4.5), "y1": 4.9 / 20}, [look], .02); assert _read_twice(rows, found, mid, {"number": [*B, free]}, 0.) == set()      # there is one more number on the paper: it may be this line's
    rows[4].only = ""; assert _read_twice(rows, found, mid, {"number": B}, 0.) == set()


def test_no_sum_moves_a_page_that_carries_its_own_number(monkeypatch):
    pages = [N(name=str(k), whole=f"No. E {461230 + k // 2}" if k % 2 == 0 else "", lines=[]) for k in range(8)]; assert in_place(pages) == {0, 2, 4, 6} and leaves(pages)[2:4] == ["461231", "461231 back"]
    for n, f in {"_heads": lambda *a: [], "_rows": lambda V: [], "_cuts": lambda R: (), "_place": lambda *a: (0., {}), "_order": lambda *a: [], "_touches": lambda a, b: True}.items(): monkeypatch.setattr(form, n, f)
    monkeypatch.setattr(form, "_closed", lambda V, known: float([v.name for v in V] != [str(k) for k in range(8)]))      # every other order "explains" one more total
    assert [v.name for v in form._in_order(pages, {}, {})] == [str(k) for k in range(8)]


def test_the_end_of_the_page_before_is_noticed():
    s = N(led=[], roles=["date", None, "description", "number"], x=[.13, .21, .33, .54, .6]); word = lambda t, a, b: {"kind": "line", "text": t, "box": {"x0": a, "x1": b, "y0": .1, "y1": .14}}
    assert cut_off(N(sheets=[s], reads=[word("Contents", .15, .2)])) and not cut_off(N(sheets=[s], reads=[word("Contents", .7, .8)])) and not cut_off(N(sheets=[s], reads=[word("Depth", .09, .12)]))
