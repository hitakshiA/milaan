"""Pass, hold, ask, cannot check and note for every construction rule. One change to the clean project each time."""
from decimal import Decimal as D
import pytest
from milaan.rules import RULES, check, pack_rules
from milaan.types import PaperKind, Result as R, Row, State
from .build import blank, cents, every, figure, m, make, spec, unsure
from .test_questions import ask
from .test_story import book, holds, results, run


def paper(papers, id):
    return next(p for p in papers if p.id == id)


def without(papers, *ids):
    return [p for p in papers if p.id not in ids]


def of(papers, rule, line=None):
    out = check("construction", papers)
    got = [c for c in out.checks if c.rule == rule and c.line_id == line]
    assert got, f"{rule} said nothing"
    worst = [R.HOLD, R.ASK, R.CANNOT_CHECK, R.NOTE, R.PASS]
    return min(got, key=lambda c: worst.index(c.result))


def changed(fn):
    s = spec()
    fn(s)
    return make(s)


def opened(id, *c):
    p = make(spec())
    unsure(p, id, *c)
    return p


def blanked(id, state=State.BLANK):
    p = make(spec())
    blank(p, id, state)
    return p


def put(path, value):
    def fn(s):
        x = s
        for k in path[:-1]:
            x = x[k]
        x[path[-1]] = value
    return changed(fn)


# rule, line, result, papers
CASES = [
    ("rate_vs_agreement", "b.1", R.PASS, lambda: make(spec())),
    ("rate_vs_agreement", "b.1", R.HOLD, lambda: put(["rate", "1"], "420.00")),
    ("rate_vs_agreement", "b.1", R.NOTE, lambda: put(["rate", "1"], "204.00")),                     # below the agreement
    ("rate_vs_agreement", "b.1", R.NOTE, lambda: put(["rate", "1"], "240.10")),                     # Rs 10
    ("rate_vs_agreement", "b.1", R.ASK, lambda: opened("b.1.rate", ("240.00", .8), ("290.00", .19))),
    ("rate_vs_agreement", "b.1", R.CANNOT_CHECK, lambda: without(make(spec()), "agr")),
    ("rate_vs_agreement", "b.1", R.CANNOT_CHECK, lambda: blanked("agr.1.rate")),
    ("quantity_limit", "b.1", R.PASS, lambda: make(spec())),
    ("quantity_limit", "b.1", R.HOLD, lambda: put(["items", "1", 2], "190")),
    ("quantity_limit", "b.1", R.NOTE, lambda: put(["items", "1", 2], "203.47")),
    ("quantity_limit", "b.1", R.ASK, lambda: opened("agr.1.quantity", ("300", .7), ("200", .3))),
    ("quantity_limit", "b.1", R.NOTE, lambda: opened("agr.1.quantity", ("300", .7), ("800", .3))),  # 300 or 800: both are enough
    ("quantity_limit", "b.1", R.CANNOT_CHECK, lambda: blanked("agr.1.quantity")),
    ("row_product", "b.1", R.PASS, lambda: make(spec())),
    ("row_product", "b.1", R.HOLD, lambda: put(["book", 0, "rows", 2, "quantity"], "8.48")),
    ("row_product", "b.1", R.NOTE, lambda: put(["book", 0, "rows", 2, "quantity"], "6.49")),
    ("row_product", "b.1", R.NOTE, lambda: put(["book", 0, "rows", 2, "quantity"], "4.68")),        # too low
    ("row_product", "b.1", R.ASK, lambda: opened("41.1.3.quantity", ("6.48", .6), ("8.48", .4))),
    ("row_product", "b.1", R.CANNOT_CHECK, lambda: blanked("41.1.3.depth")),
    ("page_sum", "b.2", R.PASS, lambda: make(spec())),
    ("page_sum", "b.2", R.HOLD, lambda: put(["book", 2, "total"], "11.78")),
    ("page_sum", "b.2", R.NOTE, lambda: put(["book", 2, "total"], "10.79")),
    ("page_sum", "b.2", R.ASK, lambda: opened("43.2.total.total", ("10.78", .9), ("16.78", .1))),
    ("page_sum", "b.2", R.CANNOT_CHECK, lambda: blanked("43.2.total.total")),
    ("carried_vs_brought", "b.1", R.PASS, lambda: make(spec())),
    ("carried_vs_brought", "b.1", R.HOLD, lambda: put(["book", 1, "bf"], "85.08")),
    ("carried_vs_brought", "b.1", R.NOTE, lambda: put(["book", 1, "bf"], "50.58")),                 # too low
    ("carried_vs_brought", "b.1", R.NOTE, lambda: put(["book", 1, "bf"], "55.09")),
    ("carried_vs_brought", "b.1", R.ASK, lambda: opened("42.1.bf.brought_forward", ("55.08", .9), ("85.08", .1))),
    ("carried_vs_brought", "b.1", R.CANNOT_CHECK, lambda: blanked("41.1.total.total")),
    ("measured_twice", "b.7", R.PASS, lambda: make(spec())),
    ("measured_twice", "b.7", R.HOLD, lambda: put(["book", 8, "rows", 0, "pipe_no"], "6100")),
    ("measured_twice", "b.7", R.ASK, lambda: opened("49.7.1.pipe_no", ("6105", .8), ("6101", .2))),
    ("measured_twice", "b.7", R.NOTE, lambda: opened("49.7.1.pipe_no", ("6105", .8), ("6165", .2))),   # neither is on another row
    ("measured_twice", "b.7", R.ASK, lambda: opened("49.7.1.pipe_no", ("6105", 1.0))),              # the model is sure: no proof
    ("measured_twice", "b.7", R.CANNOT_CHECK, lambda: blanked("49.7.1.pipe_no")),
    ("measured_twice", "b.5", R.HOLD, lambda: put(["book", 6, "rows", 0, "place"], "Temple Street wall")),
    ("measured_twice", "b.5", R.ASK, lambda: opened("47.5.1.location", ("Market Road wall", .8), ("Temple Street wall", .2))),
    ("measured_vs_billed", "b.1", R.PASS, lambda: make(spec())),
    ("measured_vs_billed", "b.1", R.HOLD, lambda: put(["claimed", "1"], "123.48")),
    ("measured_vs_billed", "b.1", R.NOTE, lambda: put(["claimed", "1"], "103.49")),
    ("measured_vs_billed", "b.1", R.NOTE, lambda: put(["claimed", "1"], "90.00")),
    ("measured_vs_billed", "b.1", R.ASK, lambda: opened("b.1.quantity", ("103.48", .9), ("108.48", .1))),
    ("measured_vs_billed", "b.1", R.CANNOT_CHECK, lambda: without(make(spec()), "mb")),
    ("previous_vs_last_bill", "b.1", R.PASS, lambda: make(spec())),
    ("previous_vs_last_bill", "b.1", R.HOLD, lambda: put(["previous", "1"], "10.00")),
    ("previous_vs_last_bill", "b.1", R.NOTE, lambda: put(["previous", "1"], "110.00")),
    ("previous_vs_last_bill", "b.1", R.ASK, lambda: opened("l.1.upto_quantity", ("100.00", .9), ("180.00", .1))),
    ("previous_vs_last_bill", "b.1", R.CANNOT_CHECK, lambda: without(make(spec()), "last")),
    ("previous_vs_last_bill", "b.1", R.CANNOT_CHECK, lambda: blanked("b.1.previous_quantity")),
    ("upto_less_previous", "b.1", R.PASS, lambda: make(spec())),
    ("upto_less_previous", "b.1", R.HOLD, lambda: put(["upto", "1"], "193.48")),
    ("upto_less_previous", "b.1", R.NOTE, lambda: put(["upto", "1"], "203.49")),
    ("upto_less_previous", "b.1", R.ASK, lambda: opened("b.1.upto_quantity", ("203.48", .9), ("103.48", .1))),
    ("upto_less_previous", "b.1", R.CANNOT_CHECK, lambda: blanked("b.1.upto_quantity")),
    ("amount_vs_quantity_rate", "b.1", R.PASS, lambda: put(["amount", "1"], "24835")),              # rounded to the rupee
    ("amount_vs_quantity_rate", "b.1", R.HOLD, lambda: put(["amount", "1"], "28435.20")),
    ("amount_vs_quantity_rate", "b.1", R.NOTE, lambda: put(["amount", "1"], "24845.20")),
    ("amount_vs_quantity_rate", "b.1", R.ASK, lambda: opened("b.1.amount", ("24835.20", .9), ("29835.20", .1))),
    ("amount_vs_quantity_rate", "b.1", R.CANNOT_CHECK, lambda: blanked("b.1.amount")),
    ("bill_adds_up", None, R.PASS, lambda: make(spec())),
    ("bill_adds_up", None, R.HOLD, lambda: put(["total"], "464319.62")),
    ("bill_adds_up", None, R.NOTE, lambda: put(["total"], "463320")),
    ("bill_adds_up", None, R.ASK, lambda: opened("bill.total", ("463319.62", .9), ("468319.62", .1))),
    ("bill_adds_up", None, R.CANNOT_CHECK, lambda: blanked("b.3.amount")),
    ("invoice_covers_measured", "b.4", R.PASS, lambda: make(spec())),                                # 0.70 MT against 674.37 kg
    ("invoice_covers_measured", "b.4", R.HOLD, lambda: put(["invoices", 2, "qty"], "0.60")),
    ("invoice_covers_measured", "b.4", R.NOTE, lambda: put(["invoices", 2, "qty"], "0.674")),
    ("invoice_covers_measured", "b.4", R.ASK, lambda: opened("inv3.1.quantity", ("0.70", .8), ("0.10", .2))),
    ("invoice_covers_measured", "b.4", R.CANNOT_CHECK, lambda: without(make(spec()), "inv3")),
    ("invoice_covers_measured", "b.9", R.NOTE, lambda: make(spec())),
    ("pipe_on_invoice", "b.7", R.PASS, lambda: make(spec())),
    ("pipe_on_invoice", "b.7", R.HOLD, lambda: put(["book", 8, "rows", 0, "pipe_no"], "9999")),
    ("pipe_on_invoice", "b.7", R.ASK, lambda: opened("49.7.1.pipe_no", ("6105", .8), ("6705", .2))),
    ("pipe_on_invoice", "b.7", R.ASK, lambda: opened("inv1.p5.pipe_no", ("6105", .8), ("6705", .2))),
    ("pipe_on_invoice", "b.7", R.CANNOT_CHECK, lambda: blanked("49.7.1.pipe_no")),
    ("invoice_used_twice", None, R.PASS, lambda: make(spec())),
    ("invoice_used_twice", "b.7", R.HOLD, lambda: put(["last_invoices"], ["KP/311"])),
    ("invoice_used_twice", "b.7", R.ASK, lambda: opened("last.invoice_no_1", ("KP/207", .7), ("KP/311", .3))),
    ("invoice_used_twice", None, R.NOTE, lambda: put(["last_invoices"], [])),
    ("invoice_used_twice", None, R.CANNOT_CHECK, lambda: without(make(spec()), "last")),
    ("test_report_covers", "b.3", R.PASS, lambda: make(spec())),
    ("test_report_covers", "b.3", R.ASK, lambda: opened("t2.cast_date_1", ("17.11.2026", .8), ("11.11.2026", .2))),
    ("test_report_covers", "b.3", R.CANNOT_CHECK, lambda: without(make(spec()), "t1")),
    ("test_report_covers", "b.3", R.CANNOT_CHECK, lambda: blanked("44.3.1.date")),
    ("test_report_covers", "b.7", R.CANNOT_CHECK, lambda: put(["tests", 2, "batches"], ["B-77"])),
    ("test_report_covers", "b.7", R.CANNOT_CHECK, lambda: without(make(spec()), "t3")),
    ("test_report_covers", "b.7", R.ASK, lambda: opened("inv1.batch_no", ("B-77", .8), ("B-71", .2))),
    ("test_report_covers", "b.4", R.NOTE, lambda: put(["tests", 3, "batches"], [])),
]


@pytest.mark.parametrize("rule,line,result,papers", CASES, ids=[f"{c[0]}-{c[2]}-{i}" for i, c in enumerate(CASES)])
def test_case(rule, line, result, papers):
    c = of(papers(), rule, line)
    assert c.result == result, (c.title, c.steps)
    assert c.title and c.steps and c.papers
    assert c.rupees > 0 if result == R.HOLD else c.rupees == 0
    if result in (R.PASS, R.HOLD, R.ASK):
        assert c.figures
    if result == R.CANNOT_CHECK:
        assert c.steps[0].startswith("Can't check")
    if result == R.ASK:                # the screen must not show our guess
        assert any("Not proved yet" in s for s in c.steps)


def test_unit():
    p = make(spec())
    for f in ("quantity", "previous_quantity", "upto_quantity"):
        every(p)[f"b.1.{f}"].unit = "sqm"
    c = of(p, "unit_vs_agreement", "b.1")
    assert c.result == R.HOLD and c.rupees == D("24835.20")
    for f in ("quantity", "previous_quantity", "upto_quantity"):      # the unit of the bill was read once only: no sum proves a word, so no money is held on it, and none is paid
        every(p)[f"b.1.{f}"].unit_seen = None
    c = of(p, "unit_vs_agreement", "b.1"); l = next(l for l in check("construction", p).lines if l.id == "b.1")
    assert c.result == R.CANNOT_CHECK and c.rupees == 0 and not l.payable_amount and l.waits_for == "person"
    p = make(spec())
    for f in every(p).values():
        if f.id.startswith("b.1."):
            f.unit = None
    assert of(p, "unit_vs_agreement", "b.1").result == R.NOTE


def test_item_not_in_agreement():
    p = make(spec())
    a = paper(p, "agr")
    a.rows = [r for r in a.rows if r.item_no != "5"]
    out = check("construction", p)
    assert results(out)["5"] == R.CANNOT_CHECK and [c.rule for c in out.checks if c.result == R.CANNOT_CHECK] == ["item_in_agreement"]


def test_an_open_item_number_is_a_question_not_a_fact():
    p = make(spec())
    paper(p, "bill").rows[0].figures["item_no"] = figure("b.1.item_no", "1")
    unsure(p, "b.1.item_no", ("1", .99), ("7", .01))
    out = check("construction", p)
    assert results(out)["1"] == R.ASK and any("b.1.item_no" in c.figures for c in out.checks if c.result == R.ASK)


def test_an_open_heading_in_the_book_holds_up_every_item_it_could_be():
    p = make(spec()); m = paper(p, "mb"); r = next(r for r in m.rows if r.kind == "measurement" and r.item_no == "1")
    m.rows.append(r.model_copy(deep=True, update={"id": "mb.h", "kind": "note", "order": -1, "figures": {"item_no": figure("mb.h.item_no", "1")}})); assert set(results(check("construction", p)).values()) == set(results(check("construction", make(spec()))).values())
    unsure(p, "mb.h.item_no", ("1", .7), ("2", .3)); out = check("construction", p)
    assert results(out)["1"] == results(out)["2"] == R.ASK and results(out)["3"] != R.ASK
    assert any(q.figure_id == "mb.h.item_no" and "item number" in q.text for q in ask(p))


def test_a_row_without_an_item_number():
    p = make(spec())
    paper(p, "mb").rows[1].item_no = None
    out = check("construction", p)
    assert any(c.rule == "rows_without_item" and c.result == R.CANNOT_CHECK for c in out.checks) and results(out)["1"] == R.CANNOT_CHECK
    assert holds(out) == {}                       # the page doesn't add up without it, but that is not a proved difference


def test_a_deduction_is_taken_off():
    s = spec()
    book(s, "41")["rows"].append(dict(m("Ch 10", 1, "1.00", "1.00", "0.50"), desc="Deduct for manhole"))
    book(s, "41")["total"] = "54.58"
    assert results(run(s))["1"] == R.PASS


def test_a_page_with_a_page_total_and_a_carried_total():
    """Some clerks write the page total first, then page total + brought forward."""
    s = spec()
    p = make(s)
    mb = paper(p, "mb")
    foot = next(r for r in mb.rows if r.id == "42.1.total")
    foot.kind, foot.figures = "carried_forward", {"carried_forward": figure("42.1.cf.carried_forward", "103.48", "cum")}
    foot.order += 0
    page_total = foot.model_copy(deep=True, update={"id": "42.1.sub", "kind": "total", "order": foot.order - 1, "figures": {"total": figure("42.1.sub.total", "48.40", "cum")}})
    for r in mb.rows:
        if r.id == "42.1.2":
            r.order -= 1
        if r.id == "42.1.1":
            r.order -= 1
        if r.id == "42.1.bf":
            r.order -= 1
    mb.rows.append(page_total)
    out = check("construction", p)
    assert results(out)["1"] == R.PASS, [c for c in out.checks if c.line_id == "b.1" and c.result != R.PASS]


def test_one_box_blank_never_passes():
    """Blank any box of the bill lines, the agreement or the last bill: that line never passes."""
    for id in [i for i in every(make(spec())) if i.split(".")[0] in ("b", "agr", "l") and not i.endswith((".l.quantity",))]:
        parts = id.split(".")
        if parts[0] == "l" and parts[2] != "upto_quantity":
            continue                              # the last bill's other columns are not used
        out = check("construction", blanked(id))
        assert results(out)[parts[1]] != R.PASS, id


def test_failed_cube_test_holds_the_concrete_of_that_day():
    s = spec()
    s["tests"][1] |= {"strength": "15.2", "required_strength": "20"}
    out = run(s)
    assert holds(out) == {("test_report_covers", "b.3"): D("99225.00")}          # 13.50 cum of 17 Nov


def test_two_slips_the_other_way_round():
    """A page total too low by as much as a row is too high: no money is lost, so nothing is held, and both are still shown."""
    s = spec()
    book(s, "43")["rows"][0]["quantity"] = "5.20"                                  # 1.00 too much
    book(s, "43")["total"] = "10.78"                                             # and the total leaves it out
    out = run(s)
    assert results(out)["2"] == R.NOTE and out.lines[1].payable_amount == out.lines[1].claimed_amount
    assert {c.rule for c in out.checks if c.line_id == "b.2" and c.result == R.NOTE} == {"row_product", "page_sum"}


def test_one_row_is_not_charged_twice():
    """The second copy of a pipe is also multiplied wrongly: the row goes out once."""
    s = spec()
    book(s, "49")["rows"][0] |= {"pipe_no": "6100", "quantity": "8.50"}
    out = run(s)
    h = holds(out)
    assert h[("measured_twice", "b.7")] == D("18530.00") and h[("row_product", "b.7")] == 0


def test_many_small_differences_become_a_hold():
    s = spec()
    s["items"]["1"][3] = "2000.00"
    for b in s["book"][:2]:
        for r in b["rows"]:
            r["quantity"] = D(r["quantity"]) + D("0.01")
    small = run(s)
    assert results(small)["1"] == R.NOTE
    s["items"]["1"][3] = "12000.00"                                               # five times 0.01 at Rs 12,000 = Rs 600
    out = run(s)
    assert holds(out) == {("small_differences", "b.1"): D("600.00")}


def test_the_book_may_be_kept_up_to_date_from_the_first_bill():
    s = spec()
    s["claimed"]["1"], s["last"]["1"], s["upto"]["1"] = "48.40", "55.08", "103.48"
    assert results(run(s))["1"] == R.PASS


def test_advance_on_a_final_bill():
    s = spec()
    s["final"] = True
    s["agreement"]["mobilisation_advance"], s["last_fields"]["advance_recovered_upto"] = "200000", "120000"
    c = next(c for c in run(s).checks if c.rule == "advance_recovered")
    assert c.result == R.HOLD and c.rupees == 80000
    s["bill"]["advance_recovery"] = "80000"
    assert next(c for c in run(s).checks if c.rule == "advance_recovered").result == R.PASS
    assert next(c for c in check("construction", without(make(s), "last")).checks if c.rule == "advance_recovered").result == R.CANNOT_CHECK
    p = make(s)
    unsure(p, "bill.advance_recovery", ("80000", .8), ("30000", .2))
    assert next(c for c in check("construction", p).checks if c.rule == "advance_recovered").result == R.ASK


def test_advance_on_a_running_bill():
    s = spec()
    s["agreement"]["mobilisation_advance"] = "200000"
    get = lambda: next(c for c in run(s).checks if c.rule == "advance_recovered")
    assert get().result == R.NOTE and get().rupees == 0                          # still open; the agreement names no pace
    s["agreement"]["advance_recovery_percent"] = "10"
    assert get().result == R.HOLD and get().rupees == D("46331.96")
    s["bill"]["advance_recovered"] = "46331.96"
    assert get().result == R.PASS


def test_deposit():
    s = spec()
    s["agreement"]["security_deposit_percent"], s["bill"]["security_deposit"] = "2.5", "11582.99"
    get = lambda p=None: next(c for c in check("construction", p or make(s)).checks if c.rule == "deposit_deducted")
    assert get().result == R.PASS
    s["bill"]["security_deposit"] = "11583"
    assert get().result == R.NOTE
    s["bill"]["security_deposit"] = "1158.30"
    assert get().result == R.HOLD and get().rupees == D("10424.69")
    del s["bill"]["security_deposit"]
    assert get().result == R.CANNOT_CHECK


def test_bills_add_up_on_a_final_bill():
    s = spec()
    s["final"] = True
    assert next(c for c in run(s).checks if c.rule == "bills_add_up" and c.line_id == "b.1").result == R.PASS      # bill 2 says nothing was billed before it
    p = make(s)
    first = paper(p, "last").model_copy(deep=True, update={"id": "first", "number": "RA Bill 1"})
    for r in first.rows:
        r.id, r.paper_id = "f" + r.id, "first"
        r.figures = {k: figure(f"f{f.id}", "0" if k == "previous_quantity" else f.text, f.unit) for k, f in r.figures.items()}
    first.fields = {}
    for r in paper(p, "last").rows:               # bill 2 added nothing
        r.figures["previous_quantity"], r.figures["quantity"] = figure(f"{r.id}.previous_quantity", r.figures["upto_quantity"].text), figure(f"{r.id}.quantity", "0")
    out = check("construction", [*p, first])
    got = {c.line_id: c.result for c in out.checks if c.rule == "bills_add_up"}
    assert set(got.values()) == {R.PASS} and len(got) == 8
    first.rows[0].figures["quantity"] = figure("fl.1.quantity", "60.00")
    out = check("construction", [*p, first])
    c = next(c for c in out.checks if c.rule == "bills_add_up" and c.line_id == "b.1")
    assert c.result == R.HOLD and c.rupees == D("9600.00")
    assert next(c for c in check("construction", without([*p, first], "last")).checks if c.rule == "bills_add_up" and c.line_id == "b.1").result == R.CANNOT_CHECK


def test_money_already_billed():
    s = spec()
    s["last_fields"]["upto_amount"], s["bill"]["previous_amount"], s["bill"]["upto_amount"] = "900000", "500000", "963319.62"
    out = run(s)
    c = next(c for c in out.checks if c.rule == "paid_before_vs_last_bill")
    assert c.result == R.HOLD and c.rupees == 400000
    assert next(c for c in out.checks if c.rule == "total_less_previous").result == R.PASS
    s["previous"]["5"] = "50.00"                                                 # Rs 3,250 of it is already held on line 5
    assert next(c for c in run(s).checks if c.rule == "paid_before_vs_last_bill").rupees == D("396750.00")


def test_net_amount():
    s = spec()
    s["bill"] = {"total": "463319.62", "income_tax": "9266.39", "labour_cess": "4633.20", "net_payable": "449420.03"}
    get = lambda: next(c for c in run(s).checks if c.rule == "net_payable")
    assert get().result == R.PASS
    s["bill"]["net_payable"] = "494420.03"
    assert get().result == R.HOLD and get().rupees == 45000
    s["bill"]["price_variation"] = "45000"
    assert get().result == R.CANNOT_CHECK                                         # we don't know which way it goes


def test_two_copies_of_one_invoice_count_once():
    p = make(spec())
    copy = paper(p, "inv2").model_copy(deep=True, update={"id": "photo"})
    for r in copy.rows:
        r.id = "photo" + r.id
        for f in r.figures.values():
            f.id = "photo" + f.id
    for f in copy.fields.values():
        f.id = "photo" + f.id
    q = [*p, copy]
    c = next(c for c in check("construction", q).checks if c.rule == "invoice_covers_measured" and c.line_id == "b.7")
    assert "Sold: 10 pieces" in " ".join(c.steps)


def priced(limit="60.00", deductions="6.00", net="60.00", deduct=(1, "6.00", None, "1.00"), basis="limited"):
    """A book that prices each item itself, as the Bengaluru city works do: rows, total, deductions, net, "Qty Ltd to". Item 5 is measured 60 + 60."""
    p = make(spec()); b = paper(p, "mb"); at = [r for r in b.rows if r.item_no == "5"]; last = at[-1]; rows = [r for r in b.rows if r.item_no != "5"]; n = max(r.order for r in b.rows); new = []

    def add(kind, desc, basis=None, **f):
        i = len(new) + 1; new.append(Row(id=f"n{i}", paper_id="mb", page_id=last.page_id, order=n + i, kind=kind, item_no="5", description=desc, basis=basis, figures={k: figure(f"n{i}.{k}", v, "sqm" if k in ("quantity", "total") else None) for k, v in f.items() if v is not None}))
    if basis == "other_book":
        add("total", "Quantity measured on page 121661 of another book", "other_book", total=limit)
    else:
        add("measurement", "Temple Street wall", number="2", length="33.00", depth="1.00", quantity="66.00"); d = deduct; add("measurement", "Deduct: Doors", number=str(d[0]), length=d[1], depth=d[3], quantity="6.00")
        add("part_total", "Total", "gross", total="66.00"); add("part_total", "Deductions", "deductions", total=deductions); add("part_total", "Net quantity", "net", total=net); add("total", "Quantity limited to", basis, total=limit)
    b.rows = rows + new
    for i, q in (("b.5.quantity", limit), ("b.5.upto_quantity", str(D(limit) + D("60.00"))), ("b.5.amount", str(cents(D(limit) * D("325.00"))))):
        f = every(p)[i]; f.text = q; f.value = D(q)
    return p


def test_a_book_that_prices_its_items():
    assert of(priced(), "book_abstract", "b.5").result == R.PASS
    less = of(priced(limit="58.00"), "book_abstract", "b.5"); assert less.result == R.PASS and "Qty Ltd to" in " ".join(less.steps)                    # paid for less than was measured: fine
    more = of(priced(limit="64.00"), "book_abstract", "b.5"); assert more.result == R.HOLD and more.rupees == D("1300.00")                                 # 4 sqm more than the rows give
    for k in ("short_pages", "cut_pages"):                                                                                                               # the 4 sqm may stand in rows that nobody has read
        q = [x.model_copy(update={k: x.page_ids}) if x.kind == PaperKind.MEASUREMENT_BOOK else x for x in priced(limit="64.00")]; x = of(q, "book_abstract", "b.5"); assert x.result != R.HOLD and not x.rupees
    off = of(priced(limit="58.00", net="61.00"), "book_abstract", "b.5"); assert off.result == R.NOTE and not off.rupees                                   # a wrong net above the limit costs nothing
    p = priced(); unsure(p, "n2.quantity", ("6.00", .6), ("8.00", .39)); assert of(p, "book_abstract", "b.5").result == R.ASK                            # a deduction we can't read is asked, never assumed


def test_a_length_written_in_the_last_column():
    """4 points of 6.00 m: measured in metres, and the 6.00 stands under "depth" with a 1 under "length". What is written does multiply out."""
    s = spec(); b = next(b for b in s["book"] if b["item"] == "8"); b["rows"] = [m("Points", 4, "1", None, "6.00")]; assert of(make(s), "row_product", "b.8").result == R.PASS
    b["rows"] = [m("Ch 0 to 24", 1, "24.00", "0.15", None, q="24.00")]; assert of(make(s), "row_product", "b.8").result == R.PASS      # the width of the pipe is no factor of its length


def test_no_hold_while_the_sheet_after_it_is_unread():
    """Item 8 has one row at the foot of page 50 and no total. The bill claims more: the rest may stand on the next sheet."""
    s = spec(); s["claimed"]["8"] = "100.00"; p = make(s); mb = paper(p, "mb"); assert of(p, "measured_vs_billed", "b.8").result == R.HOLD                 # a total closes the item: the book is complete
    mb.rows = [r for r in mb.rows if r.id != "50.8.total"]; assert of(p, "measured_vs_billed", "b.8").result == R.HOLD                                       # page 51 was read and goes on with item 9
    mb.rows = [r for r in mb.rows if r.page_id != "mb51"]; c = of(p, "measured_vs_billed", "b.8"); assert c.result == R.CANNOT_CHECK and "could not be read" in " ".join(c.steps)
    mb.page_ids = mb.page_ids[:-1]; c = of(p, "measured_vs_billed", "b.8"); assert c.result == R.CANNOT_CHECK and "not in the file" in " ".join(c.steps)
    s["claimed"]["8"] = "55.00"; p = make(s); mb = paper(p, "mb"); mb.rows = [r for r in mb.rows if r.id != "50.8.total" and r.page_id != "mb51"]; assert of(p, "measured_vs_billed", "b.8").result == R.PASS


def test_measured_in_a_book_that_is_not_here():
    p = priced(basis="other_book"); c = of(p, "measured_elsewhere", "b.5"); assert c.result == R.CANNOT_CHECK and "page 121661" in " ".join(c.steps)
    assert results(check("construction", p))["5"] == R.CANNOT_CHECK


def test_no_bill():
    out = check("construction", without(make(spec()), "bill"))
    assert out.lines == [] and [c.result for c in out.checks] == [R.CANNOT_CHECK]
    assert check("construction", []).checks[0].result == R.CANNOT_CHECK


def test_strange_data_never_passes_quietly():
    p = make(spec())
    every(p)["b.1.quantity"].text = "one hundred"
    every(p)["b.1.quantity"].value = None
    assert results(check("construction", p))["1"] == R.ASK


def test_every_rule_says_what_it_is():
    names = [r.name for r in RULES]
    assert len(names) == len(set(names))
    for r in RULES:
        assert r.version and r.asks.endswith("?") and r.not_when and r.blind_to and r.needs
    assert {r.stage for r in pack_rules("construction")} == {"agreement", "measurement", "materials", "running_bill", "final_bill"} and {r.stage for r in pack_rules("freight")} == {"freight"}
    tested = {c[0] for c in CASES} | {"unit_vs_agreement", "item_billed_twice", "item_in_agreement", "rows_without_item", "advance_recovered", "deposit_deducted", "bills_add_up", "paid_before_vs_last_bill", "total_less_previous", "net_payable", "book_abstract", "measured_elsewhere", "every_row_read"}
    assert {r.name for r in pack_rules("construction")} <= tested


def test_kinds():
    assert PaperKind.OTHER not in {k for r in RULES for k in r.needs} and cents("1.005") == D("1.01")


# ------------------------------------------------------------------ papers that are laid out in another way

def second_line(papers, quantity):
    """Item 5 again, on a second line of the bill."""
    b = paper(papers, "bill")
    r = next(r for r in b.rows if r.item_no == "5").model_copy(deep=True, update={"id": "b.5b", "order": 99})
    r.figures = {k: figure(f"b.5b.{k}", f.text, f.unit) for k, f in r.figures.items()}
    r.figures["quantity"], r.figures["amount"] = figure("b.5b.quantity", quantity, "sqm"), figure("b.5b.amount", cents(D(quantity) * 325))
    b.rows.append(r)
    b.fields["total"] = figure("bill.total", sum(x.figures["amount"].value for x in b.rows))
    return papers


def test_one_item_on_two_lines():
    out = check("construction", second_line(make(spec()), "120.00"))
    h = [c for c in out.checks if c.line_id == "b.5b" and c.result == R.HOLD]
    assert [c.rule for c in h] == ["item_billed_twice"] and h[0].rupees == 39000 and results(out)["5"] == R.HOLD
    p = second_line(make(spec()), "20.00")
    for f, v in (("quantity", "100.00"), ("amount", "32500.00"), ("previous_quantity", "60.00"), ("upto_quantity", "160.00")):
        paper(p, "bill").rows[4].figures[f] = figure(f"b.5.{f}", v, "sqm" if f != "amount" else None)
    assert not [c for c in check("construction", p).checks if c.rule == "item_billed_twice" and c.result != R.PASS]


def test_the_street_may_stand_in_a_heading():
    from .build import row
    p = make(spec())
    mb = paper(p, "mb")
    for r in mb.rows:
        if r.id in ("46.5.1", "47.5.1"):
            del r.figures["location"]
            r.description = "Ch 0 to 30, side wall"
    out = check("construction", p)
    c = next(c for c in out.checks if c.rule == "measured_twice" and c.line_id == "b.5")
    assert c.result == R.ASK                                     # same words, not proved: never a hold
    mb.rows += [row("h46", "mb", "mb46", 0, "heading", None, "Temple Street"), row("h47", "mb", "mb47", 0, "heading", None, "Market Road")]
    assert results(check("construction", p))["5"] == R.PASS


def test_the_words_of_the_item_are_not_a_place():
    p = make(spec())
    for r in paper(p, "mb").rows:
        if r.id in ("46.5.1", "47.5.1"):
            del r.figures["location"]
            r.description = "Shuttering for RCC M20 wall"
    c = next(c for c in check("construction", p).checks if c.rule == "measured_twice" and c.line_id == "b.5")
    assert c.result == R.NOTE and "nobody can tell" in " ".join(c.steps)


@pytest.mark.parametrize("how", ["listed as invoice lines", "listed with quantity 1", "only a list"])
def test_other_ways_to_list_pipes(how):
    p = make(spec())
    for id in ("inv1", "inv2"):
        x = paper(p, id)
        for r in x.rows[1:]:
            r.kind = "invoice_line"
            if how != "listed as invoice lines":
                r.figures["quantity"] = figure(f"{r.id}.quantity", "1", "nos")
        if how == "only a list":
            x.rows = x.rows[1:]
            x.title = "Tax invoice"
            for r in x.rows:
                r.figures.pop("quantity", None)
    out = check("construction", p)
    assert results(out)["7"] == R.PASS, [c.steps for c in out.checks if c.line_id == "b.7" and c.result != R.PASS]


def test_one_date_at_the_top_of_the_page_and_a_testing_date_on_the_report():
    p = make(spec())
    for r in paper(p, "mb").rows:
        if r.id in ("44.3.3",):
            del r.figures["date"]
    paper(p, "t1").fields["date_of_testing"] = figure("t1.date_of_testing", "10.12.2026")
    assert results(check("construction", p))["3"] == R.PASS
    # the testing date must not pass for a casting date
    paper(p, "t1").fields = {"cast_date": figure("t1.cast_date", "01.11.2026"), "date": figure("t1.date", "12.11.2026")}
    assert results(check("construction", p))["3"] == R.CANNOT_CHECK


def test_rows_measured_for_two_items_at_once():
    s = spec()
    s["book"] = [b for b in s["book"] if b["page"] != "50"]
    p = make(s)
    for r in paper(p, "mb").rows:
        if r.item_no == "7":
            r.item_no = "7, 8"
    b = paper(p, "bill")
    base = next(r for r in b.rows if r.item_no == "7").model_copy(deep=True, update={"id": "b.8", "item_no": "8", "description": "Laying and jointing DI pipe 150 mm", "order": 50})
    base.figures = {k: figure(f"b.8.{k}", {"rate": "190.00", "amount": "10450.00"}.get(k, f.text), f.unit) for k, f in base.figures.items()}
    b.rows.append(base)
    b.fields["total"] = figure("bill.total", sum(x.figures["amount"].value for x in b.rows))
    out = check("construction", p)
    assert results(out)["7"] == results(out)["8"] == R.PASS


def test_a_reused_cement_invoice_has_no_line_and_no_rupees():
    s = spec()
    s["invoices"].append(dict(id="inv4", no="C-12", desc="OPC 53 cement", qty="200", unit="bags", pipes=[], batch="W40", party="Demo Cement"))
    s["last_invoices"].append("C-12")
    out = run(s)
    c = next(c for c in out.checks if c.result == R.HOLD)
    assert c.rule == "invoice_used_twice" and c.line_id is None and c.rupees == 0 and "can't be tied" in " ".join(c.steps)


def test_an_invoice_that_is_enough_for_both_bills():
    s = spec()
    s["invoices"][2]["qty"], s["last_invoices"], s["last"]["4"] = "3.00", ["SS-90"], "1000.00"
    c = next(c for c in run(s).checks if c.rule == "invoice_used_twice" and c.line_id == "b.4")
    assert c.result == R.NOTE and "enough for both" in c.title


def test_two_streets_written_only_in_words():
    p = make(spec())
    for r in paper(p, "mb").rows:
        if r.id in ("46.5.1", "47.5.1"):
            r.description = r.figures.pop("location").text       # "Temple Street wall" and "Market Road wall"
    assert results(check("construction", p))["5"] == R.PASS


@pytest.mark.parametrize("words", ["", "Pipe number", "DI K9 pipe 150 mm"])
@pytest.mark.parametrize("quantity,result", [("6", R.PASS), ("3", R.HOLD)])
def test_listed_pipes_are_not_goods_without_a_quantity(words, quantity, result):
    p = make(spec())
    for r in paper(p, "inv1").rows:
        if "pipe_no" in r.figures:
            r.kind, r.description = "invoice_line", words
    f = paper(p, "inv1").rows[0].figures["quantity"]
    f.text, f.value = quantity, D(quantity)
    c = next(c for c in check("construction", p).checks if c.rule == "invoice_covers_measured" and c.line_id == "b.7")
    assert c.result == result, c.steps
