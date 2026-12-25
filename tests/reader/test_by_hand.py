"""Measurements without an item number wait for a person, and the answer gives them to a line of the bill."""
from milaan.build.by_hand import by_hand
from milaan.build.rows import Draft, Seg
from milaan.build.view import Spot
from milaan.types import Box

B = lambda p, y: Box(page_id=p, x0=.1, y0=y, x1=.9, y1=y + .02)
def _row(i, p="p1", item=None, kind="measurement"): return Draft(f"{p}.t0r{i}", p, kind, f"row {i}", item, {"quantity": Spot([], None)}, box=B(p, i / 50))
def _head(i, p="p1", item=None): return Draft(f"{p}.t0r{i}", p, "note", "Brick work", item, {"item_no": Spot([], None)}, box=B(p, i / 50))


def test_a_block_ends_at_its_total_and_at_the_end_of_the_page():
    D = [_row(1), _row(2), _row(3, kind="total"), _row(4), _row(5), _row(1, "p2")]; by_hand(D, [], {})
    assert [d.id for d in D if "item_no" in d.figs] == ["p1.t0r1", "p1.t0r4", "p2.t0r1"] and all(d.item is None for d in D)
    b = D[0].figs["item_no"].box; assert (round(b.y0, 2), round(b.y1, 2)) == (.02, .08), "the picture shows the whole block"


def test_the_answer_holds_for_its_block_and_no_other():
    D = [_row(1), _row(2), _row(3, kind="total"), _row(4), _row(1, "p2")]; s, t = Seg("p1.s1", None, D[:2], None, D[2]), Seg("p1.s2", None, [D[3]]); by_hand(D, [s, t], {"p1.t0r1.item_no": "Item 7"})
    assert [d.item for d in D] == ["7", "7", "7", None, None] and (s.item, t.item) == ("7", None)


def test_a_heading_read_by_a_person_moves_the_rows_under_it():
    D = [_head(1, item="3"), _row(2, item="3"), _row(3, item="3", kind="total"), _head(4, item="4"), _row(5, item="4")]; by_hand(D, [], {"p1.t0r1.item_no": "8"})
    assert [d.item for d in D] == ["8", "8", "8", "4", "4"]


def test_rows_that_have_an_item_are_left_alone():
    D = [_head(1, item="3"), _row(2, item="3"), _row(3, item="3", kind="total")]; by_hand(D, [], {}); assert [d.item for d in D] == ["3"] * 3 and "item_no" not in D[1].figs


def test_nobody_could_tell():
    D = [_row(1), _row(2)]; by_hand(D, [], {"p1.t0r1.item_no": None}); assert [d.item for d in D] == [None, None]
