import random
import pytest
from hypothesis import given, settings, strategies as st
from milaan.links import _assign, alike, build_links, canon, id_set, match_items, norm_id, norm_item, norm_unit
from milaan.types import Row
from .build import every, make, row, spec, unsure


def line(id, no, desc, unit="cum", **f):
    return row(id, "x", "x1", 0, "bill_line", no, desc, unit, quantity="1", **f)


AGREED = [line("a1", "1", "Excavation in soil"), line("a2", "2", "PCC 1:4:8 below drain"), line("a3", "3", "RCC M20 in drain walls and bed"),
          line("a7", "7", "DI K9 pipe 150 mm, supply", "rmt"), line("a8", "8", "Laying and jointing DI pipe 150 mm", "rmt")]


def pairs(m):
    return {k: v.right for k, v in m.items()}


def test_number_first():
    bill = [line("b1", "1", "Earthwork"), line("b2", "02", "P.C.C."), line("b3", "Item No. 3", "")]
    m = match_items(bill, AGREED)
    assert pairs(m) == {"b1": "a1", "b2": "a2", "b3": "a3"} and all(x.certain for x in m.values())


def test_words_when_the_numbers_are_shifted():
    """Every number is one off. Pair by pair by number would match all of them wrongly."""
    bill = [line("b1", "2", "Excavation in soil"), line("b2", "3", "PCC 1:4:8 below drain"), line("b3", "7", "RCC M20 in drain walls and bed"), line("b4", "8", "DI K9 pipe 150 mm, supply", "m"), line("b5", "1", "Laying and jointing DI pipe 150 mm", "m")]
    assert pairs(match_items(bill, AGREED)) == {"b1": "a1", "b2": "a2", "b3": "a3", "b4": "a7", "b5": "a8"}


def test_missing_values_are_not_mismatches():
    bill = [line("b1", None, "RCC M20 in drain walls and bed", None), line("b2", "7", "", None)]
    m = match_items(bill, AGREED)
    assert pairs(m) == {"b1": "a3", "b2": "a7"} and m["b1"].certain and m["b2"].certain


def test_nothing_alike_stays_unmatched():
    assert match_items([line("b1", "14", "Painting of railing", "sqm")], AGREED) == {}


def test_two_equal_partners_are_never_certain():
    twins = [line("t1", None, "RCC M20 in walls"), line("t2", None, "RCC M20 in walls")]
    m = match_items([line("b1", None, "RCC M20 in walls")], twins)
    assert m and not m["b1"].certain


def test_an_open_item_number_is_never_certain():
    a = line("b1", "7", "", None, item_no="7")
    from milaan.types import State
    a.figures["item_no"].state = State.REVIEW
    m = match_items([a], AGREED)
    assert not m["b1"].certain and m["b1"].figures == ("b1.item_no",)


@given(st.lists(st.lists(st.integers(0, 50), min_size=6, max_size=6), min_size=1, max_size=6))
@settings(max_examples=60, deadline=None)
def test_the_matching_is_the_best_one(score):
    scipy = pytest.importorskip("scipy.optimize")
    mine = _assign(score)
    r, c = scipy.linear_sum_assignment(score, maximize=True)
    assert len(set(mine)) == len(mine) and sum(score[i][j] for i, j in enumerate(mine)) == sum(score[i][j] for i, j in zip(r, c))


def test_order_of_lines_does_not_matter():
    bill = [line(f"b{i}", x.item_no, x.description) for i, x in enumerate(AGREED)]
    first = pairs(match_items(bill, AGREED))
    for seed in range(5):
        r = random.Random(seed)
        a, b = bill[:], AGREED[:]
        r.shuffle(a), r.shuffle(b)
        assert pairs(match_items(a, b)) == first


def test_normal_forms():
    assert norm_id(" kp / 311 ") == "KP311" and norm_item("Item No. 03") == "3" and norm_item("3 (a)") == "3A" and norm_item("5.10") == "5.10"
    assert {norm_unit(u) for u in ("Cu.m", "cum", "m3", "m³", "per cum")} == {"cum"} and {norm_unit(u) for u in ("Rmt", "RM", "metre", "m")} == {"m"} and norm_unit(None) is None
    assert id_set("6891 to 6894, 7001") == {"6891", "6892", "6893", "6894", "7001"} and id_set("KP/311") == {"KP311"}
    assert canon("Up to date quantity") == "upto_quantity" and canon("pipe_no_12") == "pipe_no#12" and canon("b/f") == "brought_forward"
    assert alike("", "RCC") is None and alike("Excavaton in soil", "Excavation in soil") > .8


def test_links_in_the_file():
    papers = make(spec())
    links = build_links(papers)
    kinds = {l.kind for l in links}
    assert {"item", "pipe", "invoice", "batch", "carry"} - {"invoice"} <= kinds
    pipe = [l for l in links if l.kind == "pipe" and l.key == "6103"]
    assert len(pipe) == 1 and pipe[0].certain and {pipe[0].left_paper, pipe[0].right_paper} == {"mb", "inv1"}
    assert [l.key for l in links if l.kind == "batch"] == ["B77", "B78", "H12"]
    assert build_links(papers[::-1]) == links


def test_a_link_from_an_open_reading_says_so():
    papers = make(spec())
    unsure(papers, "48.7.4.pipe_no", ("6103", .7), ("6108", .3))
    hits = {l.key: l for l in build_links(papers) if l.kind == "pipe" and "48.7.4" in (l.left, l.right)}
    assert set(hits) == {"6103", "6108"} and not any(l.certain for l in hits.values()) and hits["6103"].p == .7


def test_all_figure_ids_are_unique():
    papers = make(spec())
    assert len(every(papers)) == sum(len(p.fields) + sum(len(r.figures) for r in p.rows) for p in papers)


def test_rows_keep_their_type():
    assert isinstance(AGREED[0], Row)


def test_same_number_with_other_words_is_never_certain():
    m = match_items([line("b1", "3", "Painting of railing")], AGREED)
    assert not m or not m["b1"].certain
