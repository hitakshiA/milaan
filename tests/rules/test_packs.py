"""A new kind of bill, added from outside: a supplier's invoice against the agreed price list. docs/DEVELOPMENT.md shows this file as the example."""
from decimal import Decimal as D
import pytest
from milaan.rules import PACKS, Pack, check, money, pack_rules, questions
from milaan.rules.base import Papers, finding, half_up, num, rule, said
from milaan.rules.judge import Effect, Judge
from milaan.rules.packs import SUMS, add, proven
from milaan.types import Paper, PaperKind as K, Result as R
from .build import cents, figure, row, unsure


class Supply(Papers):
    BILL, LINE = K.INVOICE, "invoice_line"


@rule("price_vs_list", "1", "supply", "Is the price the one on the agreed list?", [K.AGREEMENT, K.INVOICE], not_when="Never.", blind_to="A list that is out of date.")
def price_vs_list(ctx, line):
    def total(v):
        gap = num(v["billed"]) - num(v["agreed"])
        return Effect(gap, half_up(gap * num(v["quantity"]))) if gap > 0 else Effect()

    j = Judge({"agreed": ctx.agreed(line, "rate"), "billed": ctx.claim(line, "rate"), "quantity": ctx.claim(line, "quantity")}, total, ctx.s, ctx.worth(line))
    yield finding("", j, {R.PASS: "The price is on the list", R.HOLD: "The price is higher than agreed", R.ASK: "A price is not proved yet"}, lambda v: [f"List: {said(j, 'agreed')}.", f"Invoice: {said(j, 'billed')}."], "rate")


@pytest.fixture(autouse=True)
def supply():
    add(Pack("supply", (K.INVOICE, K.AGREEMENT), Supply, ("supply",), lambda ctx, line, found: (None, proven(ctx.rates(line)["agreed_rate"], ctx.s))))
    yield
    del PACKS["supply"]


def papers(price="62.00", amount=None, total=None):
    """Forty bags of cement and six rolls of wire, against a list that says 62 and 410."""
    want = [("1", "Cement, 50 kg bag", "40", price), ("2", "Binding wire, roll", "6", "410.00")]
    rows = [row(f"i.{n}", "i", "i1", n, "invoice_line", k, words, "nos", quantity=q, rate=r, amount=(amount if n == 0 and amount else cents(D(q) * D(r)))) for n, (k, words, q, r) in enumerate(want)]
    prices = [row(f"l.{n}", "l", "l1", n, "rate_line", k, words, "nos", rate=r) for n, (k, words, r) in enumerate([("1", "Cement, 50 kg bag", "62.00"), ("2", "Binding wire, roll", "410.00")])]
    return [Paper(id="l", project_id="s", kind=K.AGREEMENT, title="Price list", page_ids=["l1"], rows=prices),
            Paper(id="i", project_id="s", kind=K.INVOICE, title="Invoice", number="INV-7", page_ids=["i1"], rows=rows, fields={"total": figure("i.total", total or sum(r.figures["amount"].value for r in rows))})]


def test_a_right_invoice_is_paid_in_full():
    out = check("supply", papers()); m = money(out)
    assert {l.result for l in out.lines} == {R.PASS} and m["payable"] == m["claimed"] == D("4940.00") and [c.kind for c in out.checklist] == [K.INVOICE, K.AGREEMENT]
    assert [l.agreed_rate for l in out.lines] == [D("62.00"), D("410.00")]


def test_a_price_above_the_list_is_held_to_the_rupee():
    out = check("supply", papers("68.00")); m = money(out)
    assert out.lines[0].result == R.HOLD and m["held"] == D("240.00") and m["payable"] == D("4940.00")


def test_the_sums_come_with_every_pack():
    assert {r.name for r in pack_rules("supply")} == {"price_vs_list", *SUMS} and all(r.needs == (K.INVOICE,) for r in pack_rules("supply") if r.name in SUMS)
    out = check("supply", papers(amount="2840.00"))      # 40 x 62.00 is 2480.00: two digits changed places
    assert out.lines[0].result == R.HOLD and money(out)["held"] == D("360.00")


def test_an_unproved_price_becomes_a_question_and_no_verdict():
    P = papers(); unsure(P, "i.0.rate", ("68.00", 0.6), ("62.00", 0.4))
    out = check("supply", P)
    assert out.lines[0].result == R.ASK and money(out)["held"] == 0 and [q.figure_id for q in questions(P, out)][:1] == ["i.0.rate"]
