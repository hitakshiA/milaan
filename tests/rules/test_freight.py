from decimal import Decimal as D
import pytest
from milaan.rules import check, money, questions
from milaan.types import PaperKind, Result as R, Row
from .build import blank, every, figure, freight, unsure

SLIPS = [("LR101", "Devgaon", "Rampur", "10.00"), ("LR102", "Devgaon", "Sitapur", "12.50"), ("LR103", "Devgaon", "Rampur", "9.25")]


def go(papers):
    out = check("freight", papers)
    assert not [c.steps for c in out.checks if c.title == "This check stopped"]
    x = money(out)
    assert x["claimed"] == x["payable"] + x["held"] + x["waiting"]
    return out


def got(out, rule, line="f.0"):
    return next(c for c in out.checks if c.rule == rule and c.line_id == line)


def bill(*first):
    return freight([first, ("LR102", "12.50", "1250.00", None), ("LR103", "9.25", "900.00", None)])


def test_clean():
    out = go(freight())
    assert {l.result for l in out.lines} == {R.PASS} and [(l.claimed_qty, l.measured_qty, l.agreed_rate) for l in out.lines][0] == (D("10.00"), D("10.00"), D("900.00"))


@pytest.mark.parametrize("line,rule,result,rupees", [
    (("LR101", "11.00", "900.00", None), "weight_vs_receipt", R.HOLD, 900), (("LR101", "10.05", "900.00", None), "weight_vs_receipt", R.NOTE, 0), (("LR101", "9.00", "900.00", None), "weight_vs_receipt", R.NOTE, 0),
    (("LR101", "10.00", "1250.00", None), "route_and_rate", R.HOLD, 3500), (("LR101", "10.00", "800.00", None), "route_and_rate", R.NOTE, 0),
    (("LR101", "10.00", "900.00", "9900.00"), "amount_vs_quantity_rate", R.HOLD, 900), (("LR999", "10.00", "900.00", None), "receipt_present", R.CANNOT_CHECK, 0)])
def test_lines(line, rule, result, rupees):
    out = go(bill(*line))
    c = got(out, rule)
    assert c.result == result and c.rupees == rupees and out.lines[1].result == out.lines[2].result == R.PASS


def test_weight_and_rate_wrong_on_one_line_are_not_counted_twice():
    out = go(bill("LR101", "12.00", "1250.00", None))
    assert out.lines[0].claimed_amount == 15000 and out.lines[0].payable_amount == 9000       # 10.00 x 900
    assert got(out, "weight_vs_receipt").rupees == 1800 and got(out, "route_and_rate").rupees == 4200


def test_same_receipt_twice_and_in_an_earlier_bill():
    out = go(freight([("LR101", "10.00", "900.00", None), ("LR 101", "10.00", "900.00", None)]))
    assert [l.result for l in out.lines] == [R.PASS, R.HOLD] and out.lines[1].payable_amount == 0
    p = freight()
    old = p[-1].model_copy(deep=True, update={"id": "old", "kind": PaperKind.LAST_BILL, "title": "Freight bill of October"})
    old.rows, old.fields = old.rows[:1], {}
    old.rows[0].id = "old.0"
    for k, f in old.rows[0].figures.items():
        f.id = f"old.0.{k}"
    assert got(go([*p, old]), "receipt_billed_twice").result == R.HOLD


def test_open_figures():
    p = freight()
    unsure(p, "s0.weight", ("10.00", .7), ("16.00", .3))
    assert got(go(p), "weight_vs_receipt").result == R.NOTE                                    # 16 would only be better for the payer
    p = freight()
    unsure(p, "s0.weight", ("10.00", .7), ("6.00", .3))
    assert got(go(p), "weight_vs_receipt").result == R.ASK and [q.figure_id for q in questions(p, go(p))] == ["s0.weight"]
    p = freight()
    unsure(p, "s0.lr_no", ("LR101", .9), ("LR107", .1))
    out = go(p)
    assert out.lines[0].result == R.ASK and "s0.lr_no" in [q.figure_id for q in questions(p, out)]
    p = freight()
    unsure(p, "s0.destination", ("Rampur", .8), ("Rampura", .2))
    assert got(go(p), "route_and_rate").result == R.ASK


def test_a_town_nobody_confirmed_is_asked_before_the_contract_is_blamed():
    p = bill("LR101", "10.00", "1250.00", None)
    unsure(p, "s0.destination", ("Ranpor", .85))
    out = go(p)
    assert got(out, "route_and_rate").result == R.ASK and out.lines[0].result == R.ASK and "s0.destination" in [q.figure_id for q in questions(p, out)]
    p = freight([("LR101", "10.00", "1250.00", None)])                                          # the person has read it: the wrong rate shows
    assert got(go(p), "route_and_rate").result == R.HOLD and got(go(p), "route_and_rate").rupees == 3500


def test_what_is_missing():
    p = freight()
    assert got(go([x for x in p if x.id != "rc"]), "route_and_rate").result == R.CANNOT_CHECK
    out = go([x for x in p if x.id != "s0"])
    assert got(out, "receipt_present").result == R.CANNOT_CHECK and out.lines[0].payable_amount is None
    blank(p, "s0.weight")
    assert got(go(p), "weight_vs_receipt").result == R.CANNOT_CHECK
    assert got(go(freight(slips=[("LR101", "Devgaon", "Otherplace", "10.00"), *SLIPS[1:]])), "route_and_rate").result == R.CANNOT_CHECK


def test_kilos_and_minimum_weight():
    p = freight()
    every(p)["s0.weight"].text, every(p)["s0.weight"].value, every(p)["s0.weight"].unit = "10,000", D(10000), "kg"
    assert got(go(p), "weight_vs_receipt").result == R.PASS
    p = bill("LR101", "12.00", "900.00", None)
    p[0].rows[0].figures["minimum_weight"] = figure("rc.0.minimum_weight", "12.00", "MT")
    assert got(go(p), "weight_vs_receipt").result == R.PASS


def test_order_does_not_matter():
    p = bill("LR101", "12.00", "1250.00", None)
    assert go(p) == go(p[::-1])


def test_removing_a_paper_never_helps():
    p = freight([("LR101", "12.00", "900.00", None), ("LR102", "12.50", "1250.00", None), ("LR999", "9.25", "900.00", None)])
    before = {l.id: l.result for l in go(p).lines}
    for x in p[:-1]:
        for l in go([y for y in p if y is not x]).lines:
            assert not (before[l.id] in (R.HOLD, R.CANNOT_CHECK) and l.result == R.PASS)


def in_words(papers, *ids):
    """Moves the route out of the figures into the row's words."""
    for p in papers:
        if p.id in ids:
            if not p.rows:
                p.rows = [Row(id=f"{p.id}.r", paper_id=p.id, page_id=p.page_ids[0], order=0, kind="note", figures=p.fields)]
                p.fields = {}
            for r in p.rows:
                r.description = f"{r.figures.pop('origin').text} - {r.figures.pop('destination').text}"
    return papers


@pytest.mark.parametrize("ids", [("s0",), ("rc",), ("s0", "rc")])
@pytest.mark.parametrize("rate", ["900.00", "1250.00"])
def test_a_route_only_in_words_is_a_question_never_a_pass_or_a_hold(ids, rate):
    out = go(in_words(bill("LR101", "10.00", rate, None), *ids))
    c = got(out, "route_and_rate")
    assert c.result == R.ASK and c.rupees == 0 and any("Devgaon to Rampur" in s for s in c.steps) and any("900.00" in s for s in c.steps)
    assert out.lines[0].result == R.ASK and out.lines[0].payable_amount is None


def test_a_missing_contract_stays_cannot_check_with_the_route_in_words():
    assert got(go([p for p in in_words(freight(), "s0") if p.id != "rc"]), "route_and_rate").result == R.CANNOT_CHECK
