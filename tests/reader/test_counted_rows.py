"""A book that counts: "No. 3 Supplying ...", then one street on every line with "1x1 | 1", a net quantity, and the next item on the last line of a page with its number misread as a date."""
from decimal import Decimal as D
from types import SimpleNamespace as N
from milaan.build.form import _titles, blocks
from milaan.reader.led import Cell, LedRow, _one_column_on

STEEL, SIGN = "Supplying and fixing of steel name boards of 18 gauge sheet on two posts", "Supply and fixing of reflective sign boards with a single arrow"


def row(y, **cells):
    r = LedRow(y=(y / 40, (y + .9) / 40)); r.cells = {n: Cell(looks=[{"view": "row", "text": t, "candidates": []}, {"view": "page", "text": t, "candidates": []}], at={"page_id": "p", "x0": 0., "y0": y / 40, "x1": 1., "y1": (y + 1) / 40}) for n, t in cells.items()}; return r


def book(*rows):
    return [N(page=N(id="p-1"), sheets=[N(led=list(rows), x=[0., 1.])], sheaf="p", key="")]


STREETS = ("2nd cross road, temple side", "Net bazar road, near the well", "3", "4th main road, school side")
ROWS = [row(0, description=f"No. 3 {STEEL}"), *(row(k + 1, date="4", description=w, number="1x1", quantity="1", reference="nos") for k, w in enumerate(STREETS)), row(6, label="Net qty", quantity="4.00"), row(7, rate="@ Rs 7858.50/nos", quantity="31434.00"),
        row(8, date="24.10.19", description=SIGN), row(9, description="Lake road junction", number="1x1", quantity="1", reference="nos"), row(10, description="Station road junction", number="1x1", quantity="1", reference="nos"), row(11, label="Net qty", quantity="2.00"), row(12, rate="@ Rs 14792.25/nos", quantity="29584.50")]
KNOWN, RATES = {"3": [STEEL], "4": ["Supply and fixing of retro reflective single arrow sign boards"]}, {"3": D("7858.50"), "4": D("14792.25")}


def test_a_line_that_counts_one_board_opens_no_item():
    assert [k for k, *_ in _titles([(v, 0, k, r) for v in book(*ROWS) for k, r in enumerate(ROWS)])] == [0, 7]


def test_a_number_written_as_no_3_is_the_number_of_the_item():
    (_, n, words, *_), _ = _titles([(v, 0, k, r) for v in book(*ROWS) for k, r in enumerate(ROWS)]); assert n == {"3": 1.} and words.startswith("Supplying")


def test_every_board_is_measured_under_its_own_item():
    B, _ = blocks(book(*ROWS), KNOWN, RATES); assert [(b.item, len(b.rows), [d.words for d in b.rows]) for b in B] == [("3", 4, [STREETS[0], STREETS[1], STREETS[2], STREETS[3]]), ("4", 2, ["Lake road junction", "Station road junction"])]
    assert all(d.kind == "measurement" and d.figs["quantity"].text == "1" for b in B for d in b.rows)


def _photo(k, depth, last, quantity="1", number="1x1", whole=()):
    say = lambda v, t: {"view": v, "text": t, "candidates": []}; at = lambda a, b: {"page_id": "p", "x0": a, "y0": k / 20, "x1": b, "y1": (k + 1) / 20}
    c = {"number": Cell([say("page", number), say("box", number)], at(.35, .4)), "depth": Cell([*(say("page", t) for t in whole), say("box", depth)], at(.7, .72)), "quantity": Cell([say("page", quantity), say("box", last)], at(.85, .9)), "reference": Cell([say("page", "nos")], None)}
    return LedRow(c, (k / 20, (k + 1) / 20))


def test_contents_read_under_depth_go_back_to_the_quantity():
    rows = [_photo(k, "1", "4") for k in range(5)]; del rows[4].cells["depth"]; _one_column_on(rows)
    assert all("depth" not in r.cells and "4" not in [l["text"] for l in r.cells["quantity"].looks] for r in rows) and [l["text"] for l in rows[0].cells["quantity"].looks] == ["1", "1"]
    assert [(r.cells["quantity"].at["x0"], r.cells["quantity"].at["x1"]) for r in rows] == [(.7, .72)] * 5


def test_a_real_depth_stays_where_it_is():
    for rows in ([_photo(k, "1", "1", whole=("1",)) for k in range(5)], [_photo(k, "0.15", "0.15", "0.15", "1") for k in range(5)], [_photo(k, "2", "6", "6", "1x3") for k in range(5)]):
        _one_column_on(rows); assert all("depth" in r.cells for r in rows)


def test_an_item_number_with_words_in_front_and_a_heading_with_a_misread_start():
    rows = [row(0, date="Sl. No. 1)", description=f"KSRB 2.1: {STEEL}"), *(row(k + 1, description=w, number="1x1", quantity="1") for k, w in enumerate(STREETS)), row(6, label="Net qty", quantity="4.00"), row(7, rate="@ Rs 7858.50/nos", quantity="31434.00"),
            row(8, description="24th main supply and fixing of reflective boards with a single arrow on the road"), row(9, description="Lake road junction", number="1x1", quantity="1")]
    T = _titles([(v, 0, k, r) for v in book(*rows) for k, r in enumerate(rows)]); assert [(k, n) for k, n, *_ in T] == [(0, {"1": 1.}), (7, {})]


def test_the_same_words_opened_by_no_rate_stay_part_of_the_text():
    rows = [row(0, description=f"No. 3 {STEEL}"), row(1, description="24th main supply and fixing of reflective boards with a single arrow on the road"), row(2, description="Lake road junction", number="1x1", quantity="1")]
    assert [k for k, *_ in _titles([(v, 0, k, r) for v in book(*rows) for k, r in enumerate(rows)])] == [0]
