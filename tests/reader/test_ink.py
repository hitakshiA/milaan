"""Two mistakes of the second blind test. In both the arithmetic was right and the paper said something else."""
from decimal import Decimal
from milaan.build.trace import TWICE, UNSEEN, UNSURE, _sums_need_ink, twice
from milaan.types import Box, Figure, Proof, ProofKind, Row, State


def fig(field, text, x, **k): return Figure(id=f"r.{field}", field=field, text=text, value=Decimal(text), box=Box(page_id="p", x0=x, y0=.40, x1=x + .06, y1=.41), **k)
def row(*F): return Row(id="r", paper_id="b", page_id="p", order=0, kind="bill_line", figures={f.field: f for f in F})


def test_a_sum_with_an_unseen_number_proves_nothing():
    """The clerk wrote "1600=00" and "263520=00". Both were read a hundred times too small, and 164.70 x 16.00 = 2635.20 still holds."""
    p = Proof(kind=ProofKind.AMOUNT, text="164.70 x 16.00 = 2635.20"); q, r, a = fig("qty_this_bill", "164.70", .38, state=State.ACCEPT, proofs=[p]), fig("rate", "16.00", .45, blocker=UNSEEN), fig("amount", "2635.20", .55, state=State.ACCEPT, proofs=[p])
    _sums_need_ink(row(q, r, a)); assert q.state == a.state == State.REVIEW and a.blocker == UNSURE and a.proofs == []


def test_another_proof_still_counts():
    p = Proof(kind=ProofKind.AMOUNT, text="164.70 x 16.00 = 2635.20"); q = fig("qty_this_bill", "164.70", .38, state=State.ACCEPT, proofs=[p, Proof(kind=ProofKind.SECOND_PAPER, text="the measurement book also says 164.70")])
    _sums_need_ink(row(q, fig("rate", "16.00", .45, blocker=UNSEEN))); assert q.state == State.ACCEPT and [x.kind for x in q.proofs] == [ProofKind.SECOND_PAPER]


def test_a_sum_whose_numbers_were_all_seen_stays():
    p = Proof(kind=ProofKind.AMOUNT, text="3.00 x 3281.76 = 9845.28"); F = [fig(n, t, x, state=State.ACCEPT, proofs=[p]) for n, t, x in (("qty_this_bill", "3.00", .6), ("rate", "3281.76", .68), ("amount", "9845.28", .77))]
    _sums_need_ink(row(*F)); assert all(f.state == State.ACCEPT for f in F)


def test_one_piece_of_ink_is_not_two_numbers():
    """The amount 29287.80 was filed as the price too, and the agreement seemed to be broken fivefold."""
    rate, amount, upto = fig("rate", "29287.80", .767), fig("amount", "29287.80", .767), fig("upto_amount", "29287.80", .93); r = row(rate, amount, upto)
    assert twice(rate, r) and twice(amount, r) and not twice(upto, r) and TWICE


def test_one_metre_costs_its_price():
    """Quantity 1: price and amount are the same number, written twice. That is no mistake."""
    r = row(fig("rate", "5857.56", .68), fig("amount", "5857.56", .77)); assert not any(twice(f, r) for f in r.figures.values())
