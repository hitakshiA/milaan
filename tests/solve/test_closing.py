"""A line of a bill whose price another paper has proved. What counts as proof, and what must stay with a person."""
from decimal import Decimal
from milaan.build.closing import closing
from milaan.build.pens import BESIDE
from milaan.build.trace import UNSEEN
from milaan.types import Candidate, Figure, Paper, PaperKind as K, Proof, ProofKind as P, Row, State


def fig(name, text, proof=None, blocker="no sum covers it", p=.98):
    f = Figure(id=f"r.{name}", field=name, text=text, value=Decimal(text), state=State.ACCEPT if proof else State.REVIEW, proofs=[Proof(kind=proof, text="x")] if proof else [], blocker=None if proof else blocker, candidates=[Candidate(text=text, p=p)]); f.read_by = "patram"; return f


def run(**F):
    r = Row(id="r", paper_id="b", page_id="p", order=0, kind="bill_line", item_no="1", description="Concrete", figures=F); b = Paper(id="b", project_id="x", kind=K.RUNNING_BILL, title="Bill", page_ids=["p"], rows=[r]); closing([b]); return {k: f.state == State.ACCEPT and bool(f.proofs) for k, f in r.figures.items()}


def test_an_agreed_rate_settles_quantity_and_amount():
    assert all(run(qty_this_bill=fig("qty_this_bill", "70.50"), rate=fig("rate", "1684.34", P.SECOND_PAPER), amount=fig("amount", "118745.97")).values())
    assert all(run(quantity=fig("quantity", "70.50"), rate=fig("rate", "1684.34", P.SECOND_PAPER), amount=fig("amount", "118746")).values())      # whole rupees


def test_without_another_paper_the_product_is_not_enough():
    for proof in (None, P.AMOUNT, P.ALIKE):
        S = run(qty_this_bill=fig("qty_this_bill", "14.00"), rate=fig("rate", "10500.00", proof), amount=fig("amount", "147000.00")); assert not S["qty_this_bill"] and not S["amount"]


def test_pen_unseen_and_wrong_products_stay_open():
    for b in (BESIDE, UNSEEN, "the sums call for a figure nobody read here"):
        assert not run(qty_this_bill=fig("qty_this_bill", "70.50", blocker=b), rate=fig("rate", "1684.34", P.SECOND_PAPER), amount=fig("amount", "118745.97"))["amount"]
    assert not run(qty_this_bill=fig("qty_this_bill", "70.50"), rate=fig("rate", "1684.34", P.SECOND_PAPER), amount=fig("amount", "118754.97"))["amount"]


def test_a_digit_the_amount_does_not_show():
    F = lambda p: dict(qty_this_bill=fig("qty_this_bill", "2726.41", p=p), rate=fig("rate", "3.40", P.SECOND_PAPER), amount=fig("amount", "9270"))
    assert run(**F(.99))["qty_this_bill"] and not run(**F(.7))["qty_this_bill"]
    assert run(**F(.7), qty_upto_date=fig("qty_upto_date", "2726.41"))["qty_this_bill"]


def test_nothing_billed_this_time():
    S = run(qty_this_bill=fig("qty_this_bill", "0.00"), rate=fig("rate", "86.20"), amount=fig("amount", "0.00"), qty_last_bill=fig("qty_last_bill", "7227.82"), qty_upto_date=fig("qty_upto_date", "7227.82")); assert S["qty_this_bill"] and S["amount"] and not S["qty_last_bill"]
    S = run(qty_this_bill=fig("qty_this_bill", "0.00"), rate=fig("rate", "86.20"), amount=fig("amount", "0.00"), qty_last_bill=fig("qty_last_bill", "7227.82"), qty_upto_date=fig("qty_upto_date", "7327.82")); assert not S["qty_this_bill"]


def test_commas_do_not_matter():
    a = fig("amount", "964009.20"); a.text = "9,64,009.20"
    assert all(run(qty_this_bill=fig("qty_this_bill", "462.00"), rate=fig("rate", "2086.60", P.SECOND_PAPER), amount=a).values())


def test_the_same_two_figures_twice_on_the_line():
    F = lambda q: dict(qty_agreement=fig("qty_agreement", "2.00", P.AMOUNT), agreed_amount=fig("agreed_amount", "26000.00", P.AMOUNT), rate=fig("rate", "13000.00", P.AMOUNT), qty_this_bill=fig("qty_this_bill", q), amount=fig("amount", str(Decimal(q) * 13000)))
    assert run(**F("2.00"))["amount"] and not run(**F("3.00"))["amount"]
