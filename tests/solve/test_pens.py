"""Figures a checker has corrected with a pen: none of them is settled, wherever on its line it stands."""
from decimal import Decimal
from milaan.build.pens import BESIDE, pens
from milaan.build.prove import Spot, written
from milaan.types import Box, Figure, Paper, PaperKind as K, Proof, ProofKind as P, Row, State


def fig(name, text, x, y, who="patram"):
    return Figure(id=f"{name}{y}", field=name, text=text, value=Decimal(text), state=State.ACCEPT, proofs=[Proof(kind=P.ROW_PRODUCT, text="x")], box=Box(page_id="p", x0=x, y0=y, x1=x + .1, y1=y + .02), read_by=who)


def run(*F, pen=(("1181823", .80, .32),)):
    r = Row(id="r", paper_id="b", page_id="p", order=0, kind="bill_line", item_no="8", description="Steel", figures={f.field: f for f in F}); b = Paper(id="b", project_id="x", kind=K.RUNNING_BILL, title="Bill", page_ids=["p"], rows=[r])
    pens([b], {"p": [{"kind": "pen", "text": t, "box": {"page_id": "p", "x0": x, "y0": y, "x1": x + .1, "y1": y + .015}} for t, x, y in pen]}); return {f.field: (f.state == State.ACCEPT, f.blocker) for f in F}


def test_a_corrected_figure_is_open_and_so_is_its_copy_on_the_same_line():
    S = run(fig("amount", "1181916.00", .54, .34), fig("upto_amount", "1181916.00", .80, .34), fig("rate", "72326.98", .40, .34)); assert S == {"amount": (False, BESIDE), "upto_amount": (False, BESIDE), "rate": (True, None)}


def test_the_same_figure_on_another_line_stays():
    S = run(fig("amount", "1181916.00", .54, .60), fig("upto_amount", "1181916.00", .80, .34)); assert S["amount"][0] and not S["upto_amount"][0]


def test_ticks_and_the_same_figure_in_pen_change_nothing():
    for t in ("1", "0", "11", "1.1", "1181916"):
        assert all(ok for ok, _ in run(fig("amount", "1181916.00", .54, .34), fig("upto_amount", "1181916.00", .80, .34), pen=((t, .80, .32),)).values()), t


def test_what_a_person_read_is_not_opened_again():
    assert run(fig("amount", "1181916.00", .54, .34, "person"), fig("upto_amount", "1181916.00", .80, .34))["amount"][0]


def test_the_figure_is_shown_without_the_unit_behind_it():
    say = lambda t, v: written(Spot([{"view": "strip", "text": t, "candidates": []}]), v)
    assert say("7.38 y 3", "7.38") == "7.38" and say("7.38 m3", "7.38") == "7.38" and say("2,66,640.00", "266640.00") == "2,66,640.00" and say("(4.5+4.80)/2", "(4.5+4.80)/2") == "(4.5+4.80)/2" and say("2 x 3", "2x3") == "2 x 3"
