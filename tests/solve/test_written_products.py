""""1x1" in the number box and 1 in the last one: a product that somebody wrote down. A plain 1 and 1 is only the same figure twice."""
from milaan.build.prove import Solver
from milaan.build.rows import Draft, Seg
from milaan.build.view import Spot
from milaan.engine import PersonAnswer
from milaan.types import State


def spot(t, views): return Spot([{"view": v, "text": t, "candidates": []} for v in views])


def state(number, quantity, views=("box", "row", "page"), answers=None):
    d = Draft("r", "p", "measurement", "School road", "3", {"number": spot(number, views), "quantity": spot(quantity, views)}); sv = Solver(answers or {}); sv.book([Seg("s", "3", [d])])
    return [sv.figure(f"r.{n}", n, s).state for n, s in d.figs.items()]


def test_a_written_product_proves_its_line():
    assert state("1x1", "1") == [State.ACCEPT] * 2 and state("2x3", "6") == [State.ACCEPT] * 2


def test_the_same_figure_twice_is_still_no_proof():
    assert state("1", "1") == [State.REVIEW] * 2 and state("6", "6") == [State.REVIEW] * 2


def test_a_product_that_does_not_come_out_is_asked_about():
    assert state("2x3", "5") != [State.ACCEPT] * 2 and State.ACCEPT not in state("2x3", "5")


def test_where_only_the_whole_page_was_read_one_answer_settles_the_line():
    assert state("1x1", "1", ("page",)) == [State.REVIEW] * 2
    assert state("1x1", "1", ("page",), {"r.quantity": PersonAnswer(figure_id="r.quantity", text="1", who="A. Rao", at="2026-01-05T10:00:00Z")}) == [State.ACCEPT] * 2
    assert state("1x1", "1", ("page",), {"r.quantity": PersonAnswer(figure_id="r.quantity", text="2", who="A. Rao", at="2026-01-05T10:00:00Z")})[0] == State.REVIEW
