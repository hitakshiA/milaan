from dataclasses import replace
from decimal import Decimal as D
from milaan.rules import DEFAULT, check, plan_site_checks
from .build import cents, make, spec, unsure
from .test_story import book


def plan(p, **k):
    return plan_site_checks(p, check("construction", p), **k)


def test_shares_match_a_hand_count():
    s = spec()
    p = make(s)
    x = plan(p)
    by_hand = {f"{b['page']}.{b['item']}.{i}": cents(D(r["quantity"]) * D(s["items"][b["item"]][3])) for b in s["book"] for i, r in enumerate(b["rows"], 1)}
    assert x.value == sum(by_hand.values()) and x.not_priced == []
    ae, eic = x.lists
    for l, percent in ((ae, 50), (eic, 10)):
        got = sum(by_hand[k.row_id] for k in l.picks)
        assert got == l.value_covered and got * 100 >= percent * x.value and abs(l.percent_covered - got * 100 / x.value) < D("0.01")
        assert len({k.row_id for k in l.picks}) == len(l.picks) and any(k.why == "random" for k in l.picks)


def test_riskiest_first():
    s = spec()
    book(s, "41")["rows"][2]["quantity"] = "8.48"
    book(s, "44")["rows"][2]["quantity"] = "6.50"
    picks = {k.row_id: k.why for k in plan(make(s)).lists[0].picks}
    assert "wrongly" in picks["44.3.3"]


def test_the_two_lists_do_not_depend_on_each_other():
    p = make(spec())
    small = plan(p, settings=replace(DEFAULT, assistant_engineer_percent=D(5)))
    assert plan(p).lists[1] == small.lists[1]                         # the second list doesn't notice what the first one took
    draws = {o: [tuple(k.row_id for k in plan(p, seed=str(i)).lists[o].picks if k.why == "random") for i in range(8)] for o in (0, 1)}
    assert draws[0] != draws[1] and len(set(draws[1])) > 1


def test_same_file_same_plan():
    p = make(spec())
    assert plan(p) == plan(p[::-1])


def test_open_rows_are_named_not_counted():
    p = make(spec())
    unsure(p, "44.3.2.quantity", ("9.00", .6), ("9.90", .4))
    x = plan(p)
    assert x.not_priced == ["44.3.2"] and "44.3.2" not in {k.row_id for l in x.lists for k in l.picks}
